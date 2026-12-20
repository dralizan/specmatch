"""Filtrado de opciones compatibles (RF-02), validacion completa, persistencia y restricciones de la base (RF-07)."""
import sqlite3
import pytest
from app.models import BuildRequest
from app.repositories import PersistenceError
from app.services.engine import ValidationError
from conftest import CLEAN_BUILD


def req(ctx, names, res="1440p", work="gaming", name="Prueba"):
    return BuildRequest(name, res, work, [{"component_id": i, "quantity": 1} for i in ctx.ids(*names)])


# ------------------------------------------------------------------ RF-02
@pytest.mark.case("CP-09", req="RF-02", title="Sin seleccion previa todas las opciones activas son compatibles")
def test_filter_empty_selection(ctx):
    r = ctx.engine.filter_compatible_options("CPU", [])
    assert len(r["compatible"]) == 5 and r["excluded"] == []


@pytest.mark.case("CP-09", req="RF-02", rule="REG-01", title="Elegir placa AM5 oculta CPUs de otro socket y explica el motivo")
def test_filter_cpu_by_motherboard(ctx):
    r = ctx.engine.filter_compatible_options("CPU", ctx.ids("B650 AORUS"))
    assert {c["model"] for c in r["compatible"]} == {"Ryzen 5 7600", "Ryzen 7 7800X3D"}
    assert len(r["excluded"]) == 3 and all("Socket incompatible" in e["reasons"][0] for e in r["excluded"])


@pytest.mark.case("CP-09", req="RF-02", rule="REG-03", title="Elegir placa DDR5 deja solo RAM DDR5")
def test_filter_ram_by_motherboard(ctx):
    r = ctx.engine.filter_compatible_options("RAM", ctx.ids("B650 AORUS"))
    assert {c["memory_type"] if "memory_type" in c else c["specs"]["memory_type"] for c in r["compatible"]} == {"DDR5"}
    assert len(r["compatible"]) == 2 and len(r["excluded"]) == 2


@pytest.mark.case("CP-09", req="RF-02", rule="REG-04B", title="Elegir gabinete pequeno excluye GPU largas y placas ATX")
def test_filter_by_case(ctx):
    gpus = ctx.engine.filter_compatible_options("GPU", ctx.ids("NR200P"))
    assert {c["model"] for c in gpus["compatible"]} == {"Dual GeForce RTX 4060 OC 8GB", "GeForce RTX 4060 Ti VENTUS 2X BLACK 8G OC", "PULSE Radeon RX 7800 XT 16GB", "TUF Gaming GeForce RTX 4070 Ti SUPER 16GB"}
    assert {e["component"]["model"] for e in gpus["excluded"]} == {"GeForce RTX 4090 GAMING OC 24GB"}
    mbs = ctx.engine.filter_compatible_options("Motherboard", ctx.ids("NR200P"))
    assert mbs["compatible"] == []         # el catalogo no tiene placas ITX: todas se excluyen por REG-04A


@pytest.mark.case("CP-09", req="RF-02", title="El filtrado no oculta por datos faltantes (solo por FAIL) y omite componentes dados de baja")
def test_filter_inactive_and_unknown_support(ctx):
    r = ctx.engine.filter_compatible_options("CPU", ctx.ids("PRO B760M-A"))
    assert {c["model"] for c in r["compatible"]} == {"Core i5-12400F", "Core i5-13600K"}   # 13600K sin dato de soporte: no se excluye
    ctx.comps.set_active(ctx.c("i5-12400F").id, False)
    r = ctx.engine.filter_compatible_options("CPU", ctx.ids("PRO B760M-A"))
    assert {c["model"] for c in r["compatible"]} == {"Core i5-13600K"}


# ------------------------------------------------------------------ validacion completa y persistencia
@pytest.mark.case("CP-10", req="RF-03", title="Configuracion de 7 componentes compatible: estado global PASS")
def test_full_clean_build(ctx):
    res = ctx.engine.validate_build(req(ctx, CLEAN_BUILD))
    assert res["overall_status"] == "PASS", [l for l in res["logs"] if l["status"] != "PASS"]
    assert res["power"]["estimated_watts"] == 638 and res["power"]["recommended_psu_watts"] == 650
    assert res["balance"]["status"] == "balanced"
    assert res["budget"]["total_mxn"] == 5600 + 6500 + 1800 + 18500 + 2200 + 1900 + 1500


@pytest.mark.case("CP-10", req="RF-03", title="Prioridad FAIL > WARN > PASS al consolidar")
def test_consolidation_priority(ctx):
    from app.models import LogEntry
    mk = lambda s: LogEntry("REG-01", s, "INFO", "x")
    cs = ctx.engine.consolidate_status
    assert cs([mk("PASS"), mk("PASS")]) == "PASS"
    assert cs([mk("PASS"), mk("WARN")]) == "WARN"
    assert cs([mk("WARN"), mk("FAIL"), mk("PASS")]) == "FAIL"


@pytest.mark.case("CP-10", req="RF-03", title="Configuracion con multiples incompatibilidades se reportan todas")
def test_multiple_failures(ctx):
    res = ctx.engine.validate_build(req(ctx, ["Ryzen 7 7800X3D", "TUF Gaming B550-PLUS", "Fury Beast 32GB (2x16GB) DDR5", "RTX 4090", "CX550", "NR200P"]))
    failed = {(l["rule_code"], l["check"] if "check" in l else None) for l in res["logs"] if l["status"] == "FAIL"}
    codes = {c for c, _ in failed}
    assert res["overall_status"] == "FAIL" and {"REG-01", "REG-03", "REG-04A", "REG-04B"} <= codes
    assert any(l["rule_code"] == "REG-05" and l["status"] == "WARN" for l in res["logs"])


@pytest.mark.case("CP-10", req="RF-03", title="Configuracion incompleta: reglas no evaluables como WARN/INFO, sin FAIL falsos")
def test_incomplete_build(ctx):
    res = ctx.engine.validate_build(req(ctx, ["Ryzen 5 7600"]))
    assert res["overall_status"] == "WARN" and not any(l["status"] == "FAIL" for l in res["logs"])
    assert res["power"]["estimated_watts"] is None


@pytest.mark.case("CP-11", req="RF-07", title="La validacion persiste configuracion, ejecucion y registros por regla")
def test_persistence_of_run(ctx):
    res = ctx.engine.validate_build(req(ctx, CLEAN_BUILD, name="Persistida"))
    data = ctx.builds.get_run(res["run_id"])
    assert data["run"]["build_name"] == "Persistida" and data["run"]["overall_status"] == "PASS"
    assert data["run"]["estimated_watts"] == 638 and data["run"]["recommended_psu_watts"] == 650
    assert len(data["items"]) == 7 and len(data["logs"]) == len(res["logs"])
    assert data["run"]["balance_summary"]


@pytest.mark.case("CP-11", req="RF-07", title="Fallo al guardar la configuracion: ROLLBACK, sin filas huerfanas")
def test_rollback_on_failure(ctx):
    bad = [{"component_id": ctx.c("Ryzen 5 7600").id, "category": "CPU", "quantity": 1},
           {"component_id": ctx.c("RTX 4090").id, "category": "CPU", "quantity": 1}]    # categoria no coincide: FK compuesta
    with pytest.raises(PersistenceError):
        ctx.builds.save_build_with_items("Rota", "1080p", "gaming", bad)
    assert ctx.conn.execute("SELECT COUNT(*) FROM builds").fetchone()[0] == 0
    assert ctx.conn.execute("SELECT COUNT(*) FROM build_items").fetchone()[0] == 0


@pytest.mark.case("CP-12", req="RF-02", title="Entradas invalidas se rechazan antes de persistir")
@pytest.mark.parametrize("mutate,msg", [
    (lambda r, ctx: setattr(r, "target_resolution", "8K"), "Resolucion"),
    (lambda r, ctx: setattr(r, "workload_type", "minado"), "uso"),
    (lambda r, ctx: setattr(r, "name", "   "), "nombre"),
    (lambda r, ctx: setattr(r, "items", []), "al menos"),
    (lambda r, ctx: r.items.append({"component_id": ctx.c("Ryzen 5 5600").id}), "Solo se permite un componente"),
    (lambda r, ctx: r.items.append({"component_id": 99999}), "no existe"),
    (lambda r, ctx: r.items.append({"component_id": "abc"}), "invalido"),
    (lambda r, ctx: r.items[0].update(quantity=2), "Cantidad invalida"),
    (lambda r, ctx: r.items.append(dict(r.items[0])), "repetido")])
def test_request_validation(ctx, mutate, msg):
    r = req(ctx, ["Ryzen 5 7600", "B650 AORUS"])
    mutate(r, ctx)
    with pytest.raises(ValidationError) as exc:
        ctx.engine.validate_build(r)
    assert msg.lower() in str(exc.value).lower()
    assert ctx.conn.execute("SELECT COUNT(*) FROM builds").fetchone()[0] == 0


# ------------------------------------------------------------------ restricciones del modelo de datos
@pytest.mark.case("CP-13", req="RF-01", title="Restricciones SQLite: una unidad por categoria, FK compuesta, CHECK y cascadas")
def test_db_constraints(ctx):
    conn = ctx.conn
    bid = ctx.builds.save_build_with_items("c", "1080p", "gaming", [{"component_id": ctx.c("Ryzen 5 7600").id, "category": "CPU", "quantity": 1}])
    ins = lambda cid, cat, q: conn.execute("INSERT INTO build_items (build_id, component_id, category, quantity) VALUES (?,?,?,?)", (bid, cid, cat, q))
    with pytest.raises(sqlite3.IntegrityError):
        ins(ctx.c("Ryzen 5 5600").id, "CPU", 1)               # segundo CPU: indice unico parcial
    with pytest.raises(sqlite3.IntegrityError):
        ins(ctx.c("RTX 4090").id, "GPU", 2)                   # GPU con cantidad 2
    with pytest.raises(sqlite3.IntegrityError):
        ins(ctx.c("RTX 4090").id, "CPU", 1)                   # categoria distinta a la del componente
    ins(ctx.c("Fury Beast 16GB").id, "RAM", 2)                # RAM admite varios kits
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO users (email, password_hash, role) VALUES ('a@b.co','x','user')")   # solo admin
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE cpu_specs SET performance_tier = 6 WHERE component_id = ?", (ctx.c("Ryzen 5 7600").id,))
    run = ctx.builds.create_run(bid)
    conn.commit()
    conn.execute("DELETE FROM builds WHERE id = ?", (bid,))   # ON DELETE CASCADE
    assert conn.execute("SELECT COUNT(*) FROM validation_runs WHERE id = ?", (run,)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM build_items WHERE build_id = ?", (bid,)).fetchone()[0] == 0


@pytest.mark.case("CP-13", req="RF-01", title="El catalogo semilla tiene 30 componentes con fuente y 21 tablas")
def test_seed_integrity(ctx):
    q = lambda sql: ctx.conn.execute(sql).fetchone()[0]
    assert q("SELECT COUNT(*) FROM components") == 30
    assert q("SELECT COUNT(*) FROM components c WHERE NOT EXISTS (SELECT 1 FROM component_spec_sources s WHERE s.component_id = c.id)") == 0
    assert q("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'") == 21
    assert q("SELECT COUNT(*) FROM balance_profiles") == 9 and q("SELECT COUNT(*) FROM compatibility_rules") == 6

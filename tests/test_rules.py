"""Pruebas unitarias de las reglas de compatibilidad REG-01 a REG-04B (RF-03, RF-04)."""
import pytest
from app.services.engine import version_key


def one(logs):
    return logs if not isinstance(logs, list) else logs[0]


# ---------------------------------------------------------------- REG-01 (CP-01)
@pytest.mark.case("CP-01", req="RF-03", rule="REG-01", title="Socket CPU-placa coincide / no coincide")
@pytest.mark.parametrize("cpu,mb,status", [
    ("Ryzen 5 5600", "TUF Gaming B550-PLUS", "PASS"), ("Ryzen 5 7600", "B650 AORUS", "PASS"),
    ("i5-12400F", "PRO B760M-A", "PASS"), ("Ryzen 5 7600", "TUF Gaming B550-PLUS", "FAIL"),
    ("i5-13600K", "B650 AORUS", "FAIL"), ("Ryzen 5 5600", "Z790 TOMAHAWK", "FAIL")])
def test_reg01_socket(ctx, cpu, mb, status):
    log = ctx.engine.check_socket(ctx.c(cpu), ctx.c(mb))
    assert log.rule_code == "REG-01" and log.status == status
    if status == "FAIL":
        assert log.severity == "CRITICAL" and "Socket incompatible" in log.message


@pytest.mark.case("CP-01", req="RF-03", rule="REG-01", title="Regla no evaluable si falta un componente")
def test_reg01_missing_component(ctx):
    log = ctx.engine.check_socket(None, ctx.c("B650 AORUS"))
    assert (log.status, log.severity) == ("WARN", "INFO") and "falta CPU" in log.message


# ---------------------------------------------------------------- REG-02 (CP-05A/B/C)
@pytest.mark.case("CP-05A", req="RF-03", rule="REG-02", title="CPU documentado como no soportado -> FAIL/CRITICAL")
def test_reg02_not_supported(ctx):
    mb, cpu = ctx.c("TUF Gaming B550-PLUS"), ctx.c("Ryzen 5 5600")
    ctx.comps.save_cpu_support(mb.id, cpu.id, False, None, None)
    log = ctx.engine.check_cpu_support(cpu, mb)
    assert (log.status, log.severity) == ("FAIL", "CRITICAL") and "no soportado" in log.message.lower()


@pytest.mark.case("CP-05B", req="RF-03", rule="REG-02", title="BIOS minima requerida -> WARN/WARNING informativo")
def test_reg02_bios_warning(ctx):
    log = ctx.engine.check_cpu_support(ctx.c("Ryzen 5 5600"), ctx.c("B550M DS3H"))
    assert (log.status, log.severity) == ("WARN", "WARNING") and "F14" in log.message


@pytest.mark.case("CP-05C", req="RF-03", rule="REG-02", title="Sin informacion de soporte -> WARN/INFO, no se infiere incompatibilidad")
def test_reg02_no_information(ctx):
    log = ctx.engine.check_cpu_support(ctx.c("i5-13600K"), ctx.c("PRO B760M-A"))
    assert (log.status, log.severity) == ("WARN", "INFO") and "no verificada" in log.message


@pytest.mark.case("CP-05D", req="RF-03", rule="REG-02", title="Soporte documentado sin BIOS minima -> PASS")
def test_reg02_supported(ctx):
    assert ctx.engine.check_cpu_support(ctx.c("Ryzen 5 5600"), ctx.c("TUF Gaming B550-PLUS")).status == "PASS"


@pytest.mark.case("CP-05E", req="RF-03", rule="REG-02", title="Comparacion de BIOS semantica, no lexicografica")
def test_bios_version_compare():
    assert version_key("1.10") > version_key("1.9")
    assert version_key("F13") > version_key("F2")          # lexicograficamente 'F13' < 'F2'
    assert sorted(["F9", "F13", "F2"], key=version_key) == ["F2", "F9", "F13"]


# ---------------------------------------------------------------- REG-03 (CP-02, CP-07)
@pytest.mark.case("CP-02", req="RF-03", rule="REG-03", title="Tipo de memoria DDR4/DDR5 coherente entre RAM, placa y CPU")
@pytest.mark.parametrize("ram,mb,cpu,status", [
    ("Fury Beast 16GB", "PRO B760M-A", "i5-12400F", "PASS"),        # DDR4 / DDR4 / CPU DDR4+DDR5
    ("Fury Beast 32GB (2x16GB) DDR5", "Z790 TOMAHAWK", "i5-12400F", "PASS"),
    ("Fury Beast 16GB", "B650 AORUS", "Ryzen 5 7600", "FAIL"),      # DDR4 en placa DDR5
    ("Fury Beast 32GB (2x16GB) DDR5", "TUF Gaming B550-PLUS", "Ryzen 5 5600", "FAIL"),
    ("Fury Beast 16GB", "PRO B760M-A", "Ryzen 5 7600", "FAIL")])    # CPU solo DDR5
def test_reg03_memory_type(ctx, ram, mb, cpu, status):
    logs = ctx.engine.check_memory(ctx.c(ram), ctx.c(mb), ctx.c(cpu))
    type_log = next(l for l in logs if l.check == "tipo")
    assert type_log.status == status
    if status == "FAIL":
        assert type_log.severity == "CRITICAL"


def _check(logs, name):
    return next(l for l in logs if l.check == name)


@pytest.mark.case("CP-07", req="RF-03", rule="REG-03", title="Frecuencia superior a la soportada -> WARN/INFO")
def test_reg03_frequency(ctx):
    over = ctx.engine.check_memory(ctx.c("Trident Z5"), ctx.c("B650 AORUS"), ctx.c("Ryzen 5 7600"))   # 6000 > 5200 (CPU)
    assert (_check(over, "frecuencia").status, _check(over, "frecuencia").severity) == ("WARN", "INFO")
    ok = ctx.engine.check_memory(ctx.c("Fury Beast 32GB (2x16GB) DDR5"), ctx.c("Z790 TOMAHAWK"), ctx.c("i5-13600K"))  # 5600 <= 5600
    assert _check(ok, "frecuencia").status == "PASS"


@pytest.mark.case("CP-07", req="RF-03", rule="REG-03", title="Capacidad total: valores limite (kits instalados)")
@pytest.mark.parametrize("qty,status", [(1, "PASS"), (3, "PASS"), (4, "PASS"), (5, "FAIL")])
def test_reg03_capacity_boundary(ctx, qty, status):
    # Z790: maximo 256 GB. Kit de 64 GB: 4 kits = 256 GB (limite exacto), 5 kits = 320 GB
    log = _check(ctx.engine.check_memory(ctx.c("Trident Z5"), ctx.c("Z790 TOMAHAWK"), None, qty), "capacidad")
    assert log.status == status


@pytest.mark.case("CP-07", req="RF-03", rule="REG-03", title="Ranuras: modulos del kit x cantidad vs ranuras de la placa")
@pytest.mark.parametrize("qty,status", [(1, "PASS"), (2, "PASS"), (3, "FAIL")])
def test_reg03_slots_boundary(ctx, qty, status):
    # kit de 2 modulos; placa de 4 ranuras: 2 kits = 4 modulos (limite), 3 kits = 6
    log = _check(ctx.engine.check_memory(ctx.c("Fury Beast 16GB"), ctx.c("PRO B760M-A"), None, qty), "modulos")
    assert log.status == status
    if status == "FAIL":
        assert log.severity == "CRITICAL"


@pytest.mark.case("CP-07", req="RF-03", rule="REG-03", title="Datos faltantes -> WARN/INFO sin inferir incompatibilidad; SO-DIMM -> WARN/WARNING")
def test_reg03_missing_data_and_format(ctx):
    mb_id = ctx.catalog.create_component("Motherboard", {"brand": "Test", "model": "SinDatos", "specs": {
        "socket": "AM5", "chipset": "X", "form_factor": "ATX", "memory_type": "DDR5"}})
    ram_id = ctx.catalog.create_component("RAM", {"brand": "Test", "model": "SODIMM", "specs": {
        "memory_type": "DDR5", "capacity_gb": 16, "modules_per_kit": 1, "frequency_mhz": 4800, "module_type": "SO-DIMM"}})
    logs = ctx.engine.check_memory(ctx.comps.find_by_id(ram_id), ctx.comps.find_by_id(mb_id), None)
    for name in ("frecuencia", "capacidad", "modulos"):
        assert (_check(logs, name).status, _check(logs, name).severity) == ("WARN", "INFO")
    assert not any(l.status == "FAIL" for l in logs)
    fmt = _check(logs, "formato")
    assert (fmt.status, fmt.severity) == ("WARN", "WARNING")


# ---------------------------------------------------------------- REG-04A (CP-03)
@pytest.mark.case("CP-03", req="RF-04", rule="REG-04A", title="Factor de forma de la placa soportado por el gabinete")
@pytest.mark.parametrize("mb,case,status", [
    ("B650 AORUS", "4000D", "PASS"), ("B550M DS3H", "Q300L", "PASS"), ("B550M DS3H", "NR200P", "FAIL"),
    ("B650 AORUS", "NR200P", "FAIL"), ("B650 AORUS", "Q300L", "FAIL"), ("PRO B760M-A", "H510", "PASS")])
def test_reg04a_form_factor(ctx, mb, case, status):
    log = ctx.engine.check_case_form_factor(ctx.c(mb), ctx.c(case))
    assert log.status == status
    if status == "FAIL":
        assert log.severity == "CRITICAL"


# ---------------------------------------------------------------- REG-04B (CP-04)
def _gpu(ctx, length):
    gid = ctx.catalog.create_component("GPU", {"brand": "Test", "model": f"GPU{length}", "specs": {"length_mm": length, "tdp_watts": 200}})
    return ctx.comps.find_by_id(gid)


@pytest.mark.case("CP-04", req="RF-04", rule="REG-04B", title="Longitud de GPU: valores limite del gabinete (330 mm)")
@pytest.mark.parametrize("length,status", [(329, "PASS"), (330, "PASS"), (331, "FAIL")])
def test_reg04b_boundary(ctx, length, status):
    assert ctx.engine.check_gpu_length(_gpu(ctx, length), ctx.c("NR200P")).status == status


@pytest.mark.case("CP-04", req="RF-04", rule="REG-04B", title="GPU reales del catalogo contra gabinetes")
@pytest.mark.parametrize("gpu,case,status", [("RTX 4090", "NR200P", "FAIL"), ("RTX 4070 Ti SUPER", "Q300L", "PASS"),
                                             ("RTX 4070 Ti SUPER", "NR200P", "PASS"), ("RTX 4060 OC", "NR200P", "PASS")])
def test_reg04b_catalog(ctx, gpu, case, status):
    assert ctx.engine.check_gpu_length(ctx.c(gpu), ctx.c(case)).status == status

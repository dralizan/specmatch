"""Gestion de catalogo (RF-01), exportacion (RF-07), seguridad y control de acceso (RNF-03) y desacople de reglas (RNF-04)."""
import pytest
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD, CLEAN_BUILD
from app.services.auth import hash_password, AuthService

CPU = {"category": "CPU", "brand": "Test", "model": "X1", "reference_price_mxn": 999,
       "specs": {"socket": "AM5", "tdp_watts": 95, "memory_types": ["DDR5"], "performance_tier": 3, "max_memory_mhz": 5200}}


def post(cl, url, body): return cl.post(url, json=body)


# ------------------------------------------------------------------ RF-01
@pytest.mark.case("CP-14", req="RF-01", title="Administrador registra, edita y da de baja componentes")
def test_admin_crud(admin, client):
    r = post(admin, "/api/admin/components", CPU)
    assert r.status_code == 201
    cid = r.get_json()["id"]
    assert any(c["id"] == cid for c in client.get("/api/components?category=CPU").get_json())
    upd = dict(CPU, model="X1 Plus", reference_price_mxn=1500)
    assert admin.put(f"/api/admin/components/{cid}", json=upd).status_code == 200
    got = client.get(f"/api/components/{cid}").get_json()
    assert got["model"] == "X1 Plus" and got["reference_price_mxn"] == 1500
    assert post(admin, f"/api/admin/components/{cid}/deactivate", {}).status_code == 200
    assert all(c["id"] != cid for c in client.get("/api/components?category=CPU").get_json())
    assert client.get(f"/api/components/{cid}").status_code == 404
    assert any(c["id"] == cid for c in admin.get("/api/components?include_inactive=1").get_json())    # el admin aun lo ve
    r = post(client, "/api/builds/validate", {"name": "x", "target_resolution": "1080p", "workload_type": "gaming", "items": [{"component_id": cid}]})
    assert r.status_code == 400                                          # un componente dado de baja no es seleccionable
    assert post(admin, f"/api/admin/components/{cid}/activate", {}).status_code == 200
    assert client.get(f"/api/components/{cid}").status_code == 200


@pytest.mark.case("CP-14", req="RF-01", title="Validacion de especificaciones: tipos, rangos, campos y duplicados")
@pytest.mark.parametrize("mutate", [
    lambda d: d["specs"].update(tdp_watts=-5), lambda d: d["specs"].update(tdp_watts="65"), lambda d: d["specs"].pop("socket"),
    lambda d: d["specs"].update(performance_tier=9), lambda d: d["specs"].update(memory_types=["DDR3"]),
    lambda d: d["specs"].update(extra_field=1), lambda d: d.update(category="Fuente"), lambda d: d.update(brand=""),
    lambda d: d.update(reference_price_mxn=-1), lambda d: d.update(model="x" * 500), lambda d: d["specs"].update(tdp_watts=True)])
def test_admin_input_validation(admin, mutate):
    import copy
    data = copy.deepcopy(CPU); mutate(data)
    r = post(admin, "/api/admin/components", data)
    assert r.status_code == 400 and "error" in r.get_json()


@pytest.mark.case("CP-14", req="RF-01", title="No se permite registrar un componente duplicado")
def test_admin_duplicate(admin):
    assert post(admin, "/api/admin/components", CPU).status_code == 201
    assert post(admin, "/api/admin/components", CPU).status_code == 400


@pytest.mark.case("CP-14", req="RF-01", title="Fuentes tecnicas y soporte CPU/BIOS administrables")
def test_admin_sources_and_support(admin, ctx):
    cid = ctx.c("Ryzen 5 5600").id
    ok = {"source_type": "manufacturer", "source_url": "https://example.com/spec", "spec_version": "v2", "verified_at": "2026-12-01", "uncertainty_notes": "nota"}
    assert post(admin, f"/api/admin/components/{cid}/sources", ok).status_code == 201
    for bad in (dict(ok, source_url="javascript:alert(1)"), dict(ok, source_type="blog"), dict(ok, verified_at="ayer")):
        assert post(admin, f"/api/admin/components/{cid}/sources", bad).status_code == 400
    assert post(admin, "/api/admin/components/99999/sources", ok).status_code == 404
    body = {"motherboard_id": ctx.c("PRO B760M-A").id, "cpu_id": ctx.c("i5-13600K").id, "is_supported": True, "minimum_bios": "7D98"}
    assert post(admin, "/api/admin/cpu-support", body).status_code == 201
    assert post(admin, "/api/admin/cpu-support", dict(body, motherboard_id=cid)).status_code == 400
    assert post(admin, "/api/admin/cpu-support", dict(body, is_supported="si")).status_code == 400
    rows = admin.get("/api/admin/cpu-support").get_json()
    assert any(r["minimum_bios"] == "7D98" for r in rows)


# ------------------------------------------------------------------ RNF-04
@pytest.mark.case("CP-15", req="RNF-04", title="Reglas desacopladas: desactivar una regla desde el panel cambia el motor sin tocar la interfaz")
def test_rule_toggle(admin, client, ctx):
    body = {"name": "x", "target_resolution": "1080p", "workload_type": "gaming",
            "items": [{"component_id": i} for i in ctx.ids("Ryzen 5 7600", "TUF Gaming B550-PLUS")]}
    codes = lambda: {(l["rule_code"], l["status"]) for l in client.post("/api/builds/validate", json=body).get_json()["logs"]}
    assert ("REG-01", "FAIL") in codes()
    rule_id = next(r["id"] for r in admin.get("/api/admin/rules").get_json() if r["code"] == "REG-01")
    assert post(admin, f"/api/admin/rules/{rule_id}/active", {"active": False}).status_code == 200
    assert all(c != "REG-01" for c, _ in codes())
    assert post(admin, f"/api/admin/rules/{rule_id}/active", {"active": "no"}).status_code == 400
    post(admin, f"/api/admin/rules/{rule_id}/active", {"active": True})
    assert ("REG-01", "FAIL") in codes()


# ------------------------------------------------------------------ RNF-03
@pytest.mark.case("CP-16", req="RNF-03", title="La contrasena se guarda como hash bcrypt con salt (no cifrado reversible)")
def test_password_hashing(ctx):
    row = ctx.users.find_by_email(ADMIN_EMAIL)
    assert row["password_hash"].startswith("$2") and ADMIN_PASSWORD not in row["password_hash"]
    h1, h2 = hash_password("otra-clave-larga-1"), hash_password("otra-clave-larga-1")
    assert h1 != h2                                      # salt distinto por hash
    assert AuthService(ctx.users).authenticate(ADMIN_EMAIL, ADMIN_PASSWORD) is not None
    with pytest.raises(ValueError):
        hash_password("corta")


@pytest.mark.case("CP-16", req="RNF-03", title="Login: credenciales invalidas, mensaje uniforme y bloqueo por intentos")
def test_login_and_lockout(app):
    cl = app.test_client()
    bad = cl.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": "incorrecta"})
    unknown = cl.post("/api/auth/login", json={"email": "nadie@specmatch.test", "password": "incorrecta"})
    assert bad.status_code == unknown.status_code == 401 and bad.get_json() == unknown.get_json()
    for _ in range(3):
        cl.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": "incorrecta"})
    assert cl.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": "incorrecta"}).status_code == 429
    assert cl.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}).status_code == 429   # bloqueado aun con la correcta


@pytest.mark.case("CP-16", req="RNF-03", title="Control de acceso: rutas de administracion exigen sesion de administrador")
@pytest.mark.parametrize("method,url", [("post", "/api/admin/components"), ("put", "/api/admin/components/1"),
                                        ("post", "/api/admin/components/1/deactivate"), ("get", "/api/admin/rules"),
                                        ("post", "/api/admin/rules/1/active"), ("get", "/api/admin/cpu-support"),
                                        ("get", "/api/components?include_inactive=1")])
def test_access_control(client, method, url):
    assert getattr(client, method)(url, json={}).status_code == 401
    assert client.get("/admin").status_code == 401


@pytest.mark.case("CP-16", req="RNF-03", title="Cierre de sesion invalida el acceso y se exige JSON (mitigacion CSRF)")
def test_logout_and_json_required(admin):
    assert admin.post("/api/admin/components", data="x=1", content_type="application/x-www-form-urlencoded").status_code == 415
    assert admin.post("/api/auth/logout", json={}).status_code == 200
    assert admin.get("/api/admin/rules").status_code == 401


@pytest.mark.case("CP-17", req="RNF-03", title="Entradas con intentos de inyeccion SQL no alteran la base ni producen errores")
def test_sql_injection(client, ctx, admin):
    before = ctx.conn.execute("SELECT COUNT(*) FROM components").fetchone()[0]
    for payload in ("CPU' OR '1'='1", "CPU; DROP TABLE components;--", "' UNION SELECT * FROM users--"):
        assert client.get("/api/components", query_string={"category": payload}).status_code == 400
        assert client.get("/api/components/compatible", query_string={"category": payload}).status_code == 400
    for sel in ("1;DROP TABLE components", "1 OR 1=1", "-1,999999"):
        assert client.get("/api/components/compatible", query_string={"category": "CPU", "selected": sel}).status_code in (400, 200)
    r = client.post("/api/auth/login", json={"email": "' OR 1=1 --@x.co", "password": "x' OR '1'='1"})
    assert r.status_code == 401
    inj = dict(CPU, brand="Robert'); DROP TABLE users;--", model="Bobby")
    assert post(admin, "/api/admin/components", inj).status_code == 201
    assert ctx.conn.execute("SELECT COUNT(*) FROM components").fetchone()[0] == before + 1
    assert ctx.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1          # la tabla sigue intacta
    assert any(c["brand"].startswith("Robert'") for c in client.get("/api/components?category=CPU").get_json())   # se guardo como texto


@pytest.mark.case("CP-17", req="RNF-03", title="XSS: cabeceras CSP, sin scripts en linea y componentes con HTML se muestran como texto")
def test_xss_headers_and_templates(client, admin):
    r = client.get("/")
    csp = r.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp and "unsafe-inline" not in csp and r.headers["X-Content-Type-Options"] == "nosniff"
    for page in ("/", "/catalogo", "/admin/login"):
        html = client.get(page).get_data(as_text=True)
        assert "<script>" not in html.replace('<script src=', '') and " onclick=" not in html and "javascript:" not in html
    evil = dict(CPU, brand="<img src=x onerror=alert(1)>", model="<script>alert(1)</script>")
    assert post(admin, "/api/admin/components", evil).status_code == 201
    assert "<script>" not in client.get("/catalogo").get_data(as_text=True)          # el HTML nunca incluye datos del catalogo


# ------------------------------------------------------------------ RF-07
@pytest.mark.case("CP-18", req="RF-07", title="Exportacion de ficha tecnica PDF con estado, demanda y presupuesto")
def test_export_pdf(client, ctx):
    items = [{"component_id": i} for i in ctx.ids(*CLEAN_BUILD)]
    res = client.post("/api/builds/validate", json={"name": "Ficha", "target_resolution": "1440p", "workload_type": "gaming", "items": items})
    assert res.status_code == 200
    body = res.get_json()
    pdf = client.get(f"/api/runs/{body['run_id']}/ficha.pdf")
    assert pdf.status_code == 200 and pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF")
    assert b"attachment" in pdf.headers["Content-Disposition"].encode()
    assert client.get("/api/runs/99999/ficha.pdf").status_code == 404
    assert client.get(f"/api/runs/{body['run_id']}").get_json()["run"]["overall_status"] == "PASS"
    assert body["budget"]["total_mxn"] == 38000 - 38000 + 5600 + 6500 + 1800 + 18500 + 2200 + 1900 + 1500


@pytest.mark.case("CP-18", req="RF-07", title="El PDF contiene los datos de la configuracion (texto extraible)")
def test_pdf_content(client, ctx, tmp_path):
    import subprocess, shutil
    if not shutil.which("pdftotext"):
        pytest.skip("pdftotext no disponible")
    items = [{"component_id": i} for i in ctx.ids(*CLEAN_BUILD)]
    body = client.post("/api/builds/validate", json={"name": "Mi Ficha", "target_resolution": "1440p", "workload_type": "gaming", "items": items}).get_json()
    f = tmp_path / "f.pdf"; f.write_bytes(client.get(f"/api/runs/{body['run_id']}/ficha.pdf").data)
    text = subprocess.run(["pdftotext", str(f), "-"], capture_output=True, text=True).stdout
    for expected in ("Mi Ficha", "COMPATIBLE", "638 W", "650 W", "38,000", "REG-05"):
        assert expected in text, expected


@pytest.mark.case("CP-12", req="RF-02", title="API: cuerpo no JSON o tipos incorrectos producen 400, no errores 500")
@pytest.mark.parametrize("payload", [None, [], "texto", {"items": "x"}, {"target_resolution": "1080p", "workload_type": "gaming", "items": [None]},
                                     {"target_resolution": "1080p", "workload_type": "gaming", "items": [{"component_id": [1]}]}])
def test_api_robustness(client, payload):
    r = client.post("/api/builds/validate", json=payload) if payload is not None else client.post("/api/builds/validate", data="no-json")
    assert r.status_code == 400

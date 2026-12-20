"""Pruebas de atributos de calidad: rendimiento (RNF-01), accesibilidad (RNF-02), seguridad en navegador (RNF-03) y portabilidad (RNF-05)."""
import re
import shutil
import statistics
import threading
import time
from pathlib import Path

import pytest
from conftest import CLEAN_BUILD

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"


# ------------------------------------------------------------------ RNF-01
def _p95(values):
    values = sorted(values)
    return values[max(0, int(round(0.95 * len(values))) - 1)]


@pytest.mark.case("CP-19", req="RNF-01", title="Validacion de 7 componentes: p95 < 300 ms (catalogo semilla)")
def test_performance_seed_catalog(client, ctx):
    body = {"name": "perf", "target_resolution": "1440p", "workload_type": "gaming", "items": [{"component_id": i} for i in ctx.ids(*CLEAN_BUILD)]}
    times = []
    for _ in range(100):
        t0 = time.perf_counter()
        assert client.post("/api/builds/validate", json=body).status_code == 200
        times.append((time.perf_counter() - t0) * 1000)
    print(f"\nRNF-01 catalogo semilla: media={statistics.mean(times):.1f} ms p95={_p95(times):.1f} ms max={max(times):.1f} ms")
    assert _p95(times) < 300


@pytest.mark.case("CP-19", req="RNF-01", title="Validacion con un catalogo de 1,000 registros: p95 < 300 ms")
def test_performance_1000_records(client, ctx):
    rows = [("CPU", "Bulk", f"CPU-{i}", None) for i in range(1000)]
    with ctx.conn:
        ctx.conn.executemany("INSERT INTO components (category, brand, model, reference_price_mxn) VALUES (?,?,?,?)", rows)
        ctx.conn.execute("INSERT INTO cpu_specs (component_id, socket, tdp_watts, performance_tier) "
                         "SELECT id, 'AM5', 65, 3 FROM components WHERE brand = 'Bulk'")
    assert ctx.conn.execute("SELECT COUNT(*) FROM components").fetchone()[0] == 1030
    body = {"name": "perf", "target_resolution": "1440p", "workload_type": "gaming", "items": [{"component_id": i} for i in ctx.ids(*CLEAN_BUILD)]}
    times = []
    for _ in range(100):
        t0 = time.perf_counter()
        assert client.post("/api/builds/validate", json=body).status_code == 200
        times.append((time.perf_counter() - t0) * 1000)
    print(f"\nRNF-01 catalogo de 1,030 registros: media={statistics.mean(times):.1f} ms p95={_p95(times):.1f} ms max={max(times):.1f} ms")
    assert _p95(times) < 300


# ------------------------------------------------------------------ RNF-02
def _lum(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.case("CP-20", req="RNF-02", title="Contraste WCAG AA (>= 4.5:1) de los estados y de los textos base")
def test_contrast_wcag_aa():
    css = (STATIC / "app.css").read_text()
    var = lambda n: re.search(rf"--{n}:(#[0-9a-fA-F]{{6}})", css).group(1)
    pairs = {"PASS": ("ok-fg", "ok-bg"), "WARN": ("warn-fg", "warn-bg"), "FAIL": ("fail-fg", "fail-bg"), "texto": ("ink", "card"),
             "texto-secundario": ("muted", "bg")}
    for name, (fg, bg) in pairs.items():
        ratio = _contrast(var(fg), var(bg))
        print(f"\n{name}: {ratio:.2f}:1", end="")
        assert ratio >= 4.5, f"{name}: {ratio:.2f}"


@pytest.mark.case("CP-20", req="RNF-02", title="Las alertas combinan color + icono + texto descriptivo")
def test_status_icons_and_text():
    js = (STATIC / "common.js").read_text()
    for status, icon, text in (("PASS", "✔", "Compatible"), ("WARN", "⚠", "Advertencia"), ("FAIL", "✖", "Incompatible")):
        assert re.search(rf'{status}: \{{icon: "{icon}", text: "{text}"\}}', js), status


# ------------------------------------------------------------------ navegador (Chrome via Playwright)
@pytest.fixture
def live(app):
    from werkzeug.serving import make_server
    srv = make_server("127.0.0.1", 0, app, threaded=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    p = pw.sync_playwright().start()
    try:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
    except Exception as exc:
        p.stop(); pytest.skip(f"navegador no disponible: {exc}")
    yield b
    b.close(); p.stop()


@pytest.mark.case("CP-21", req="RNF-05", title="Interfaz responsiva: sin desbordamiento horizontal en 390 px y 1280 px")
@pytest.mark.parametrize("width", [390, 768, 1280])
@pytest.mark.parametrize("path", ["/", "/catalogo"])
def test_responsive(live, browser, width, path):
    page = browser.new_page(viewport={"width": width, "height": 800})
    page.goto(live + path); page.wait_for_timeout(500)
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    # el catalogo usa un contenedor con scroll propio (.table-wrap); el documento no debe desbordarse
    assert overflow <= 1, f"desbordamiento de {overflow}px en {path} a {width}px"
    assert page.get_attribute("meta[name=viewport]", "content").startswith("width=device-width")


@pytest.mark.case("CP-22", req="RF-02", title="Flujo de usuario en navegador: seleccionar, filtrar, validar y ver el resultado")
def test_ui_flow(live, browser):
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(live + "/"); page.wait_for_selector("#sel-CPU option:nth-child(2)", state="attached")
    t0 = time.perf_counter()

    def pick(cat, text):
        value = page.eval_on_selector_all(f"#sel-{cat} option", "(els, t) => (els.find(e => e.textContent.includes(t)) || {}).value", text)
        assert value, f"{text} no aparece como opcion compatible en {cat}"
        page.select_option(f"#sel-{cat}", value); page.wait_for_timeout(400)

    pick("Motherboard", "B650 AORUS")
    cpu_options = page.eval_on_selector_all("#sel-CPU option", "els => els.map(e => e.textContent)")
    assert not any("5600" in o or "13600K" in o for o in cpu_options)            # opciones de otro socket se ocultan
    assert "oculta(s) por incompatibilidad" in page.inner_text("#info-CPU")
    pick("CPU", "7600"); pick("RAM", "DDR5-5600"); pick("GPU", "RX 7800 XT"); pick("Case", "4000D"); pick("PSU", "RM750e")
    page.click("#btn-validate"); page.wait_for_selector(".banner")
    elapsed = time.perf_counter() - t0
    banner = page.inner_text(".banner")
    assert "Advertencia" in banner and "⚠" in banner                              # RAM a 5600 MHz con CPU de 5200 MHz
    assert page.locator("ul.logs li.PASS").count() >= 6 and "REG-05" in page.inner_text("#results")
    assert page.get_attribute("a[href*='ficha.pdf']", "href").endswith("/ficha.pdf")
    print(f"\nRNF-02 ensamble base completado en {elapsed:.1f} s (automatizado)")
    assert not errors


@pytest.mark.case("CP-17", req="RNF-03", title="XSS en navegador: un componente con HTML/JS se muestra como texto y no se ejecuta")
def test_xss_in_browser(live, browser, admin, app):
    evil = {"category": "GPU", "brand": "<img src=x onerror=\"window.__xss=1\">", "model": "<script>window.__xss=2</script>",
            "specs": {"length_mm": 250, "tdp_watts": 150}}
    assert admin.post("/api/admin/components", json=evil).status_code == 201
    page = browser.new_page()
    for path in ("/catalogo", "/"):
        page.goto(live + path); page.wait_for_timeout(800)
        assert page.evaluate("window.__xss") is None
    page.goto(live + "/catalogo")
    page.select_option("#cat-filter", "GPU"); page.wait_for_timeout(500)
    assert "<script>window.__xss=2</script>" in page.inner_text("#cat-table")

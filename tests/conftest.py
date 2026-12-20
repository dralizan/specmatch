"""Fixtures y registro de trazabilidad (requisito <-> caso de prueba <-> resultado)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app, db as dbmod                                   # noqa: E402
from app.repositories import ComponentRepository, RuleRepository, BuildRepository, UserRepository  # noqa: E402
from app.services.engine import CompatibilityEngine                       # noqa: E402
from app.services.auth import AuthService                                 # noqa: E402
from app.services.catalog import CatalogService                           # noqa: E402

ADMIN_EMAIL, ADMIN_PASSWORD = "admin@specmatch.test", "clave-segura-de-prueba"
RESULTS = {}


def pytest_configure(config):
    config.addinivalue_line("markers", "case(id, req, rule=None, title=''): caso de prueba con trazabilidad")


def pytest_runtest_makereport(item, call):
    if call.when != "call" and not (call.when == "setup" and call.excinfo):
        return
    marker = item.get_closest_marker("case")
    if not marker:
        return
    outcome = "PASSED" if call.excinfo is None else ("SKIPPED" if call.excinfo.typename == "Skipped" else "FAILED")
    rec = RESULTS.setdefault(item.nodeid, {
        "case": marker.args[0], "req": marker.kwargs.get("req"), "rule": marker.kwargs.get("rule"),
        "title": marker.kwargs.get("title", item.name), "test": item.nodeid, "outcome": outcome})
    rec["outcome"] = outcome


def pytest_sessionfinish(session, exitstatus):
    out = ROOT / "tests" / "resultados.json"
    out.write_text(json.dumps(sorted(RESULTS.values(), key=lambda r: (r["case"], r["test"])), indent=2, ensure_ascii=False), encoding="utf-8")


class Ctx:
    """Acceso directo a repositorios y motor sobre una base temporal con el catalogo semilla."""

    def __init__(self, path):
        self.path = path
        self.conn = dbmod.connect(path)
        self.comps, self.rules, self.builds, self.users = (ComponentRepository(self.conn), RuleRepository(self.conn),
                                                           BuildRepository(self.conn), UserRepository(self.conn))
        self.engine = CompatibilityEngine(self.comps, self.rules, self.builds)
        self.catalog = CatalogService(self.comps, self.rules)

    def c(self, name):
        rows = self.conn.execute("SELECT id FROM components WHERE brand || ' ' || model LIKE ?", (f"%{name}%",)).fetchall()
        assert len(rows) == 1, f"'{name}' coincide con {len(rows)} componentes"
        return self.comps.find_by_id(rows[0]["id"])

    def ids(self, *names):
        return [self.c(n).id for n in names]


@pytest.fixture
def app(tmp_path):
    path = str(tmp_path / "test.db")
    application = create_app({"DATABASE": path, "TESTING": True, "SECRET_KEY": "test-key"})
    conn = dbmod.connect(path)
    AuthService(UserRepository(conn)).create_admin(ADMIN_EMAIL, ADMIN_PASSWORD)
    conn.close()
    return application


@pytest.fixture
def ctx(app):
    c = Ctx(app.config["DATABASE"])
    yield c
    c.conn.close()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(app):
    cl = app.test_client()
    r = cl.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    return cl


CLEAN_BUILD = ["i5-13600K", "Z790 TOMAHAWK", "Fury Beast 32GB (2x16GB) DDR5-5600", "RTX 4070 Ti SUPER", "RM750e", "4000D", "980 1TB"]

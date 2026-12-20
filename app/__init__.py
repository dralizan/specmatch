"""SpecMatch - validador de compatibilidad de hardware (Flask + SQLite)."""
import os
import secrets
import time
from flask import Flask, g, request

from . import db as dbmod
from .repositories import ComponentRepository, RuleRepository, BuildRepository, UserRepository
from .services.engine import CompatibilityEngine
from .services.auth import AuthService
from .services.catalog import CatalogService
from .services.report import ReportService


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.environ.get("SPECMATCH_DB", os.path.join(os.path.dirname(os.path.dirname(__file__)), "specmatch.db")),
        SECRET_KEY=os.environ.get("SPECMATCH_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024, LOGIN_MAX_ATTEMPTS=5, LOGIN_LOCK_SECONDS=60,
        JSON_AS_ASCII=False,
    )
    if config:
        app.config.update(config)
    app.json.ensure_ascii = False
    app.login_attempts = {}

    # ------------- conexion y servicios por peticion -------------
    def get_conn():
        if "conn" not in g:
            g.conn = dbmod.connect(app.config["DATABASE"])
        return g.conn

    def services():
        if "svc" not in g:
            conn = get_conn()
            comps, rules, builds, users = (ComponentRepository(conn), RuleRepository(conn), BuildRepository(conn), UserRepository(conn))
            g.svc = {
                "components": comps, "rules": rules, "builds": builds, "users": users,
                "engine": CompatibilityEngine(comps, rules, builds),
                "auth": AuthService(users), "catalog": CatalogService(comps, rules), "report": ReportService(),
            }
        return g.svc

    app.services = services

    @app.teardown_appcontext
    def close_conn(_exc):
        conn = g.pop("conn", None)
        if conn is not None:
            conn.close()

    @app.before_request
    def start_timer():
        g.t0 = time.perf_counter()

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Response-Time-ms"] = f"{(time.perf_counter() - g.get('t0', time.perf_counter())) * 1000:.1f}"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    from .routes import bp
    app.register_blueprint(bp)

    # inicializa la base si no existe (esquema + semilla)
    with app.app_context():
        conn = get_conn()
        if not dbmod.is_initialized(conn):
            from .seed import seed_database
            dbmod.init_schema(conn)
            seed_database(conn)
    return app

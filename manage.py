"""Utilidades de linea de comandos: init-db, create-admin y run."""
import argparse
import getpass
import os

from app import create_app, db as dbmod
from app.repositories import UserRepository
from app.services.auth import AuthService


def sync_tests(app):
    import json
    import pathlib
    results = json.loads(pathlib.Path(__file__).with_name("tests").joinpath("resultados.json").read_text(encoding="utf-8"))
    by_case = {}
    for r in results:
        c = by_case.setdefault(r["case"], {"title": r["title"], "rule": r["rule"], "ok": True, "n": 0})
        c["ok"] &= r["outcome"] == "PASSED"
        c["n"] += 1
    conn = dbmod.connect(app.config["DATABASE"])
    with conn:
        for code, c in sorted(by_case.items()):
            conn.execute(
                "INSERT INTO test_cases (code, title, expected_result, actual_result, execution_status, executed_at) "
                "VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP) ON CONFLICT(code) DO UPDATE SET title = excluded.title, "
                "actual_result = excluded.actual_result, execution_status = excluded.execution_status, executed_at = CURRENT_TIMESTAMP",
                (code, c["title"], "Todas las verificaciones automatizadas del caso se cumplen", f"{c['n']} prueba(s) ejecutada(s)",
                 "PASSED" if c["ok"] else "FAILED"))
            if c["rule"]:
                conn.execute("INSERT OR IGNORE INTO rule_test_cases (rule_id, test_case_id) "
                             "SELECT r.id, t.id FROM compatibility_rules r, test_cases t WHERE r.code = ? AND t.code = ?", (c["rule"], code))
    print(f"{len(by_case)} casos de prueba sincronizados")


def main():
    p = argparse.ArgumentParser(description="SpecMatch")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db", help="crea la base con el catalogo semilla si no existe")
    ca = sub.add_parser("create-admin", help="crea un administrador (la contrasena se pide por consola o SPECMATCH_ADMIN_PASSWORD)")
    ca.add_argument("email")
    sub.add_parser("sync-tests", help="vuelca tests/resultados.json en test_cases y rule_test_cases")
    run = sub.add_parser("run", help="inicia el servidor de desarrollo")
    run.add_argument("--port", type=int, default=5000)
    args = p.parse_args()
    app = create_app()
    with app.app_context():
        if args.cmd == "init-db":
            print("Base lista en", app.config["DATABASE"])
        elif args.cmd == "create-admin":
            pwd = os.environ.get("SPECMATCH_ADMIN_PASSWORD") or getpass.getpass("Contrasena (min. 10 caracteres): ")
            conn = dbmod.connect(app.config["DATABASE"])
            AuthService(UserRepository(conn)).create_admin(args.email, pwd)
            print("Administrador creado:", args.email)
        elif args.cmd == "sync-tests":
            sync_tests(app)
    if args.cmd == "run":
        app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()

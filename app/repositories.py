"""Capa de persistencia (repositorios). Todas las consultas son parametrizadas (RNF-03: sin inyeccion SQL)."""
import sqlite3
from .models import Component

SPEC_TABLES = {
    "CPU": "cpu_specs", "Motherboard": "motherboard_specs", "RAM": "ram_specs", "GPU": "gpu_specs",
    "PSU": "psu_specs", "Case": "case_specs", "Storage": "storage_specs",
}


class UserRepository:
    def __init__(self, conn):
        self.conn = conn

    def find_by_email(self, email):
        return self.conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    def find_by_id(self, user_id):
        return self.conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    def create_admin(self, email, password_hash):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO users (email, password_hash, role) VALUES (?, ?, 'admin')", (email, password_hash))
        return cur.lastrowid


class ComponentRepository:
    def __init__(self, conn):
        self.conn = conn

    # ---------- lectura ----------
    def _hydrate(self, row):
        cid, cat = row["id"], row["category"]
        spec_row = self.conn.execute(f"SELECT * FROM {SPEC_TABLES[cat]} WHERE component_id = ?", (cid,)).fetchone()
        specs = {k: spec_row[k] for k in spec_row.keys() if k != "component_id"} if spec_row else {}
        comp = Component(id=cid, category=cat, brand=row["brand"], model=row["model"],
                         reference_price_mxn=row["reference_price_mxn"], is_active=bool(row["is_active"]), specs=specs)
        if cat == "CPU":
            comp.memory_types = [r[0] for r in self.conn.execute(
                "SELECT memory_type FROM cpu_memory_types WHERE cpu_id = ? ORDER BY memory_type", (cid,))]
        if cat == "Case":
            comp.form_factors = [r[0] for r in self.conn.execute(
                "SELECT form_factor FROM case_form_factors WHERE case_id = ? ORDER BY form_factor", (cid,))]
        comp.sources = [dict(r) for r in self.conn.execute(
            "SELECT id, source_type, source_url, spec_version, verified_at, uncertainty_notes "
            "FROM component_spec_sources WHERE component_id = ? ORDER BY id", (cid,))]
        return comp

    def find_by_id(self, comp_id):
        row = self.conn.execute("SELECT * FROM components WHERE id = ?", (comp_id,)).fetchone()
        return self._hydrate(row) if row else None

    def find_by_ids(self, ids):
        return [c for c in (self.find_by_id(i) for i in ids) if c]

    def list_components(self, category=None, include_inactive=False):
        sql, params = "SELECT * FROM components WHERE 1=1", []
        if category:
            sql += " AND category = ?"
            params.append(category)
        if not include_inactive:
            sql += " AND is_active = 1"
        sql += " ORDER BY category, brand, model"
        return [self._hydrate(r) for r in self.conn.execute(sql, params)]

    def get_cpu_support(self, motherboard_id, cpu_id):
        row = self.conn.execute(
            "SELECT is_supported, minimum_bios, maximum_bios FROM motherboard_cpu_support "
            "WHERE motherboard_id = ? AND cpu_model_id = ?", (motherboard_id, cpu_id)).fetchone()
        return dict(row) if row else None

    def list_cpu_support(self):
        return [dict(r) for r in self.conn.execute(
            "SELECT s.motherboard_id, mb.brand || ' ' || mb.model AS motherboard, s.cpu_model_id, "
            "cpu.brand || ' ' || cpu.model AS cpu, s.is_supported, s.minimum_bios, s.maximum_bios "
            "FROM motherboard_cpu_support s JOIN components mb ON mb.id = s.motherboard_id "
            "JOIN components cpu ON cpu.id = s.cpu_model_id ORDER BY motherboard, cpu")]

    def get_balance_profile(self, resolution, workload):
        row = self.conn.execute(
            "SELECT * FROM balance_profiles WHERE target_resolution = ? AND workload_type = ?",
            (resolution, workload)).fetchone()
        return dict(row) if row else None

    # ---------- escritura (solo administrador) ----------
    def save_component(self, category, brand, model, price, specs, memory_types=None, form_factors=None):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO components (category, brand, model, reference_price_mxn) VALUES (?, ?, ?, ?)",
                (category, brand, model, price))
            cid = cur.lastrowid
            self._write_specs(cid, category, specs, memory_types, form_factors)
        return cid

    def update_component(self, comp_id, category, brand, model, price, specs, memory_types=None, form_factors=None):
        with self.conn:
            self.conn.execute(
                "UPDATE components SET brand = ?, model = ?, reference_price_mxn = ? WHERE id = ?",
                (brand, model, price, comp_id))
            table = SPEC_TABLES[category]
            sets = ", ".join(f"{k} = ?" for k in specs)
            self.conn.execute(f"UPDATE {table} SET {sets} WHERE component_id = ?", (*specs.values(), comp_id))
            if category == "CPU" and memory_types is not None:
                self.conn.execute("DELETE FROM cpu_memory_types WHERE cpu_id = ?", (comp_id,))
                self.conn.executemany("INSERT INTO cpu_memory_types (cpu_id, memory_type) VALUES (?, ?)",
                                      [(comp_id, m) for m in memory_types])
            if category == "Case" and form_factors is not None:
                self.conn.execute("DELETE FROM case_form_factors WHERE case_id = ?", (comp_id,))
                self.conn.executemany("INSERT INTO case_form_factors (case_id, form_factor) VALUES (?, ?)",
                                      [(comp_id, f) for f in form_factors])

    def _write_specs(self, cid, category, specs, memory_types, form_factors):
        table = SPEC_TABLES[category]
        cols = ["component_id", *specs.keys()]
        self.conn.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                          (cid, *specs.values()))
        if category == "CPU":
            self.conn.executemany("INSERT INTO cpu_memory_types (cpu_id, memory_type) VALUES (?, ?)",
                                  [(cid, m) for m in (memory_types or [])])
        if category == "Case":
            self.conn.executemany("INSERT INTO case_form_factors (case_id, form_factor) VALUES (?, ?)",
                                  [(cid, f) for f in (form_factors or [])])

    def set_active(self, comp_id, active):
        with self.conn:
            cur = self.conn.execute("UPDATE components SET is_active = ? WHERE id = ?", (1 if active else 0, comp_id))
        return cur.rowcount > 0

    def save_source(self, comp_id, source_type, url, spec_version, verified_at, notes):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO component_spec_sources (component_id, source_type, source_url, spec_version, verified_at, "
                "uncertainty_notes) VALUES (?, ?, ?, ?, ?, ?)", (comp_id, source_type, url, spec_version, verified_at, notes))
        return cur.lastrowid

    def save_cpu_support(self, motherboard_id, cpu_id, is_supported, minimum_bios, maximum_bios):
        with self.conn:
            self.conn.execute(
                "INSERT INTO motherboard_cpu_support (motherboard_id, cpu_model_id, is_supported, minimum_bios, maximum_bios) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(motherboard_id, cpu_model_id) DO UPDATE SET "
                "is_supported = excluded.is_supported, minimum_bios = excluded.minimum_bios, "
                "maximum_bios = excluded.maximum_bios",
                (motherboard_id, cpu_id, 1 if is_supported else 0, minimum_bios, maximum_bios))


class RuleRepository:
    def __init__(self, conn):
        self.conn = conn

    def list_rules(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM compatibility_rules ORDER BY id")]

    def find_active_rules(self):
        """Devuelve {codigo: fila} de las reglas activas."""
        return {r["code"]: dict(r) for r in self.conn.execute(
            "SELECT * FROM compatibility_rules WHERE is_active = 1")}

    def set_active(self, rule_id, active):
        with self.conn:
            cur = self.conn.execute("UPDATE compatibility_rules SET is_active = ? WHERE id = ?",
                                    (1 if active else 0, rule_id))
        return cur.rowcount > 0


class BuildRepository:
    def __init__(self, conn):
        self.conn = conn

    def save_build_with_items(self, name, resolution, workload, items, user_id=None):
        """Transaccion 1: guarda builds y build_items. Si falla se hace ROLLBACK y se propaga la excepcion."""
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO builds (user_id, name, target_resolution, workload_type) VALUES (?, ?, ?, ?)",
                    (user_id, name, resolution, workload))
                build_id = cur.lastrowid
                self.conn.executemany(
                    "INSERT INTO build_items (build_id, component_id, category, quantity) VALUES (?, ?, ?, ?)",
                    [(build_id, i["component_id"], i["category"], i["quantity"]) for i in items])
            return build_id
        except sqlite3.IntegrityError as exc:
            raise PersistenceError(f"No se pudo guardar la configuracion: {exc}") from exc

    def create_run(self, build_id):
        with self.conn:
            cur = self.conn.execute("INSERT INTO validation_runs (build_id, overall_status) VALUES (?, 'WARN')", (build_id,))
        return cur.lastrowid

    def save_logs_and_complete(self, run_id, logs, rule_ids, summary):
        """Transaccion 2: persiste validation_logs y completa validation_runs."""
        with self.conn:
            self.conn.executemany(
                "INSERT INTO validation_logs (run_id, rule_id, component_id, status, severity, message) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [(run_id, rule_ids[log.rule_code], log.component_id, log.status, log.severity, log.message) for log in logs])
            self.conn.execute(
                "UPDATE validation_runs SET overall_status = ?, estimated_watts = ?, recommended_psu_watts = ?, "
                "balance_summary = ? WHERE id = ?",
                (summary["overall_status"], summary.get("estimated_watts"), summary.get("recommended_psu_watts"),
                 summary.get("balance_summary"), run_id))

    def get_run(self, run_id):
        run = self.conn.execute("SELECT r.*, b.name AS build_name, b.target_resolution, b.workload_type "
                                "FROM validation_runs r JOIN builds b ON b.id = r.build_id WHERE r.id = ?", (run_id,)).fetchone()
        if not run:
            return None
        items = [dict(r) for r in self.conn.execute(
            "SELECT bi.component_id, bi.category, bi.quantity FROM build_items bi WHERE bi.build_id = ? ORDER BY bi.id",
            (run["build_id"],))]
        logs = [dict(r) for r in self.conn.execute(
            "SELECT l.id, c.code AS rule_code, l.component_id, l.status, l.severity, l.message FROM validation_logs l "
            "JOIN compatibility_rules c ON c.id = l.rule_id WHERE l.run_id = ? ORDER BY l.id", (run_id,))]
        return {"run": dict(run), "items": items, "logs": logs}


class PersistenceError(Exception):
    pass

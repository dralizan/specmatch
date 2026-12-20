"""Carga el catalogo semilla, reglas, perfiles de balance y (opcionalmente) el administrador."""
from . import seed_data as D
from .repositories import ComponentRepository


def seed_database(conn):
    repo = ComponentRepository(conn)
    ids = {}
    for cat, brand, model, price, specs, extra, note in D.CATALOG:
        cid = repo.save_component(cat, brand, model, price, specs, extra.get("memory_types"), extra.get("form_factors"))
        ids[model] = cid
        notes = D.SPEC_NOTE + (" " + note if note else "")
        repo.save_source(cid, "manufacturer", D.SOURCE_URLS.get(model, D.SOURCE_ROOTS[brand]), "Ficha publica del fabricante",
                         D.CAPTURE_DATE, notes)
    for mb, cpu, sup, minbios, maxbios in D.CPU_SUPPORT:
        repo.save_cpu_support(ids[mb], ids[cpu], sup, minbios, maxbios)
    with conn:
        conn.executemany("INSERT INTO compatibility_rules (code, name, severity, description) VALUES (?, ?, ?, ?)", D.RULES)
        conn.executemany(
            "INSERT INTO balance_profiles (workload_type, target_resolution, min_gap, max_gap, rationale) VALUES (?, ?, ?, ?, ?)",
            [(w, r, lo, hi, why + " (criterio heuristico academico, no una medicion)") for w, r, lo, hi, why in D.BALANCE_PROFILES])
    return ids

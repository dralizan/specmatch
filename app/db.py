"""Acceso a SQLite: conexion, inicializacion del esquema y datos semilla."""
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn):
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()


def is_initialized(conn):
    row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='components'").fetchone()
    return row is not None

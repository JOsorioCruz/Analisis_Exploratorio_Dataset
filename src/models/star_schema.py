"""
Módulo de consultas al modelo estrella usando SQLite.
Centraliza la conexión y expone helpers de consulta reutilizables.
"""

import sqlite3
import pandas as pd

DB_PATH = "output/star_schema.db"


def conectar(db_path: str = DB_PATH) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def consultar(sql: str, db_path: str = DB_PATH) -> pd.DataFrame:
    """Ejecuta una consulta SQL y retorna el resultado como DataFrame."""
    with conectar(db_path) as con:
        return pd.read_sql_query(sql, con)


def listar_tablas(db_path: str = DB_PATH) -> list[str]:
    """Devuelve los nombres de todas las tablas del modelo."""
    with conectar(db_path) as con:
        filas = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [f[0] for f in filas]

"""
Módulo de carga: persiste el modelo estrella en una base de datos SQLite
y también exporta cada tabla como archivo CSV.
"""

import sqlite3
import pathlib
import pandas as pd


DB_PATH = "output/star_schema.db"
CSV_DIR = "output/csv"


def _asegurar_directorio(ruta: str) -> None:
    pathlib.Path(ruta).mkdir(parents=True, exist_ok=True)


def cargar_en_sqlite(modelo: dict[str, pd.DataFrame], db_path: str = DB_PATH) -> None:
    """Crea o reemplaza todas las tablas del modelo estrella en SQLite."""
    _asegurar_directorio(str(pathlib.Path(db_path).parent))
    print(f"[LOADER] Cargando modelo en SQLite: {db_path}")

    with sqlite3.connect(db_path) as con:
        for nombre_tabla, df in modelo.items():
            df.to_sql(nombre_tabla, con, if_exists="replace", index=False)
            print(f"  -> Tabla '{nombre_tabla}' cargada ({len(df)} filas)")

        _crear_indices(con)

    print("[LOADER] Carga completada.")


def _crear_indices(con: sqlite3.Connection) -> None:
    """Crea índices sobre las claves foráneas de la tabla de hechos para mejorar consultas."""
    indices = [
        "CREATE INDEX IF NOT EXISTS idx_fv_cliente   ON fact_ventas(id_cliente)",
        "CREATE INDEX IF NOT EXISTS idx_fv_producto  ON fact_ventas(id_producto)",
        "CREATE INDEX IF NOT EXISTS idx_fv_region    ON fact_ventas(id_region)",
        "CREATE INDEX IF NOT EXISTS idx_fv_envio     ON fact_ventas(id_envio)",
        "CREATE INDEX IF NOT EXISTS idx_fv_t_salida  ON fact_ventas(id_tiempo_salida)",
        "CREATE INDEX IF NOT EXISTS idx_fv_t_entrega ON fact_ventas(id_tiempo_entrega)",
    ]
    for sql in indices:
        con.execute(sql)


def exportar_csv(modelo: dict[str, pd.DataFrame], csv_dir: str = CSV_DIR) -> None:
    """Exporta cada tabla del modelo estrella como CSV independiente."""
    _asegurar_directorio(csv_dir)
    print(f"[LOADER] Exportando CSVs en: {csv_dir}")

    for nombre_tabla, df in modelo.items():
        ruta = f"{csv_dir}/{nombre_tabla}.csv"
        df.to_csv(ruta, index=False, encoding="utf-8")
        print(f"  -> {ruta}")


def cargar(modelo: dict[str, pd.DataFrame]) -> None:
    """Punto de entrada del módulo: persiste el modelo en SQLite y CSV."""
    cargar_en_sqlite(modelo)
    exportar_csv(modelo)

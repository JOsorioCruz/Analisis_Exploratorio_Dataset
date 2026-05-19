"""
Módulo de extracción: lee las hojas relevantes del archivo Excel
y retorna DataFrames crudos para su posterior transformación.
"""

import pandas as pd


EXCEL_PATH = "actividad/Dataset Venta.xlsx"

SHEETS = {
    "ventas": "Ventas Supermercado",
    "regiones": "Regiones",
    "productos": "Productos",
}


def extraer_datos(ruta: str = EXCEL_PATH) -> dict[str, pd.DataFrame]:
    """Lee las hojas de datos del archivo Excel y devuelve un diccionario de DataFrames."""
    print(f"[EXTRACTOR] Leyendo archivo: {ruta}")
    datos = {}
    for clave, nombre_hoja in SHEETS.items():
        df = pd.read_excel(ruta, sheet_name=nombre_hoja)
        print(f"  -> Hoja '{nombre_hoja}': {df.shape[0]} filas x {df.shape[1]} columnas")
        datos[clave] = df
    return datos

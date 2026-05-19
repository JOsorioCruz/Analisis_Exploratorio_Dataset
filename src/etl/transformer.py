"""
Módulo de transformación: aplica limpieza, normalización y construcción
de las tablas dimensionales y de hechos del modelo estrella.
"""

import re
import pandas as pd


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _normalizar_texto(serie: pd.Series) -> pd.Series:
    """Colapsa espacios internos múltiples y elimina espacios extremos."""
    return serie.str.strip().str.replace(r"\s+", " ", regex=True)


def _construir_fecha(df: pd.DataFrame, prefijo: str) -> pd.Series:
    """Combina columnas Año/Mes/Dia en una sola columna de tipo fecha."""
    return pd.to_datetime(
        {
            "year": df[f"Año {prefijo}"],
            "month": df[f"Mes {prefijo}"],
            "day": df[f"Dia {prefijo}"],
        },
        errors="coerce",
    )


# ---------------------------------------------------------------------------
# Transformaciones principales
# ---------------------------------------------------------------------------

def limpiar_ventas(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia y normaliza el DataFrame de ventas brutas."""
    print("[TRANSFORMER] Limpiando hoja Ventas Supermercado...")
    df = df.copy()

    # Eliminar duplicados
    antes = len(df)
    df.drop_duplicates(inplace=True)
    print(f"  -> Duplicados eliminados: {antes - len(df)}")

    # Normalizar campos de texto con espacios irregulares
    df["Método Envio"] = _normalizar_texto(df["Método Envio"])
    df["Nombre Cliente"] = _normalizar_texto(df["Nombre Cliente"])
    df["Ciudad"] = _normalizar_texto(df["Ciudad"])
    df["Estado"] = _normalizar_texto(df["Estado"])
    df["País"] = _normalizar_texto(df["País"])
    df["Segmento"] = _normalizar_texto(df["Segmento"])
    df["Prioridad Envio"] = _normalizar_texto(df["Prioridad Envio"])

    # Construir fechas consolidadas
    df["Fecha Salida"] = _construir_fecha(df, "Salida")
    df["Fecha Entrega"] = _construir_fecha(df, "Entrega")

    # Calcular días de entrega
    df["Dias Entrega"] = (df["Fecha Entrega"] - df["Fecha Salida"]).dt.days

    # Asegurar tipos numéricos correctos
    for col in ["Ventas", "Cantidad", "Descuento", "Utilidad", "Costo Envío"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    print(f"  -> Filas finales: {len(df)}")
    return df


def construir_dim_tiempo(df_ventas: pd.DataFrame) -> pd.DataFrame:
    """
    Genera la dimensión tiempo a partir de todas las fechas únicas
    presentes en Fecha Salida y Fecha Entrega.
    """
    print("[TRANSFORMER] Construyendo dim_tiempo...")
    fechas = pd.concat(
        [df_ventas["Fecha Salida"], df_ventas["Fecha Entrega"]]
    ).dropna().unique()

    dim = pd.DataFrame({"fecha": pd.to_datetime(fechas)}).sort_values("fecha").reset_index(drop=True)
    dim["id_tiempo"] = dim.index + 1
    dim["anio"] = dim["fecha"].dt.year
    dim["mes"] = dim["fecha"].dt.month
    dim["dia"] = dim["fecha"].dt.day
    dim["nombre_mes"] = dim["fecha"].dt.strftime("%B")
    dim["trimestre"] = dim["fecha"].dt.quarter
    dim["semestre"] = dim["mes"].apply(lambda m: 1 if m <= 6 else 2)
    dim["dia_semana"] = dim["fecha"].dt.day_name()

    print(f"  -> Fechas únicas: {len(dim)}")
    return dim[["id_tiempo", "fecha", "anio", "mes", "nombre_mes", "trimestre", "semestre", "dia", "dia_semana"]]


def construir_dim_cliente(df_ventas: pd.DataFrame) -> pd.DataFrame:
    """Genera la dimensión cliente con clave sustituta."""
    print("[TRANSFORMER] Construyendo dim_cliente...")
    dim = (
        df_ventas[["Número Cliente", "Nombre Cliente", "Segmento"]]
        .drop_duplicates(subset=["Número Cliente"])
        .reset_index(drop=True)
    )
    dim.insert(0, "id_cliente", range(1, len(dim) + 1))
    dim.columns = ["id_cliente", "numero_cliente", "nombre_cliente", "segmento"]
    print(f"  -> Clientes únicos: {len(dim)}")
    return dim


def construir_dim_producto(df_productos: pd.DataFrame) -> pd.DataFrame:
    """Genera la dimensión producto a partir de la hoja Productos."""
    print("[TRANSFORMER] Construyendo dim_producto...")
    dim = df_productos.drop_duplicates(subset=["ID Producto"]).reset_index(drop=True)
    dim.insert(0, "id_producto", range(1, len(dim) + 1))
    dim.columns = ["id_producto", "codigo_producto", "categoria", "sub_categoria", "nombre_producto"]
    print(f"  -> Productos únicos: {len(dim)}")
    return dim


def construir_dim_region(df_ventas: pd.DataFrame, df_regiones: pd.DataFrame) -> pd.DataFrame:
    """
    Genera la dimensión región combinando datos geográficos de ventas
    con el mapeo País → Mercado → Región.
    """
    print("[TRANSFORMER] Construyendo dim_region...")
    geo = (
        df_ventas[["Ciudad", "Estado", "País"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    geo = geo.merge(df_regiones, on="País", how="left")
    geo.insert(0, "id_region", range(1, len(geo) + 1))
    geo.columns = ["id_region", "ciudad", "estado", "pais", "mercado", "region"]
    print(f"  -> Combinaciones geográficas únicas: {len(geo)}")
    return geo


def construir_dim_envio(df_ventas: pd.DataFrame) -> pd.DataFrame:
    """Genera la dimensión de método y prioridad de envío."""
    print("[TRANSFORMER] Construyendo dim_envio...")
    dim = (
        df_ventas[["Método Envio", "Prioridad Envio"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim.insert(0, "id_envio", range(1, len(dim) + 1))
    dim.columns = ["id_envio", "metodo_envio", "prioridad_envio"]
    print(f"  -> Combinaciones de envío únicas: {len(dim)}")
    return dim


def construir_fact_ventas(
    df_ventas: pd.DataFrame,
    dim_tiempo: pd.DataFrame,
    dim_cliente: pd.DataFrame,
    dim_producto: pd.DataFrame,
    dim_region: pd.DataFrame,
    dim_envio: pd.DataFrame,
) -> pd.DataFrame:
    """
    Construye la tabla de hechos uniendo las claves sustitutas
    de cada dimensión con los registros de ventas.
    """
    print("[TRANSFORMER] Construyendo fact_ventas...")
    fact = df_ventas.copy()

    # Mapas de claves sustitutas
    mapa_tiempo = dim_tiempo.set_index("fecha")["id_tiempo"]
    mapa_cliente = dim_cliente.set_index("numero_cliente")["id_cliente"]
    mapa_producto = dim_producto.set_index("codigo_producto")["id_producto"]
    fact["id_tiempo_salida"] = fact["Fecha Salida"].map(mapa_tiempo)
    fact["id_tiempo_entrega"] = fact["Fecha Entrega"].map(mapa_tiempo)
    fact["id_cliente"] = fact["Número Cliente"].map(mapa_cliente)
    fact["id_producto"] = fact["ID Producto"].map(mapa_producto)

    # Usar merge para claves compuestas (evita InvalidIndexError con índices no únicos)
    mapa_region_df = dim_region[["id_region", "ciudad", "estado", "pais"]].drop_duplicates(
        subset=["ciudad", "estado", "pais"]
    )
    fact = fact.merge(
        mapa_region_df.rename(columns={"ciudad": "Ciudad", "estado": "Estado", "pais": "País"}),
        on=["Ciudad", "Estado", "País"],
        how="left",
    )

    mapa_envio_df = dim_envio[["id_envio", "metodo_envio", "prioridad_envio"]].drop_duplicates()
    fact = fact.merge(
        mapa_envio_df.rename(columns={"metodo_envio": "Método Envio", "prioridad_envio": "Prioridad Envio"}),
        on=["Método Envio", "Prioridad Envio"],
        how="left",
    )

    columnas_fact = [
        "Número Venta",
        "id_tiempo_salida", "id_tiempo_entrega",
        "id_cliente", "id_producto", "id_region", "id_envio",
        "Ventas", "Cantidad", "Descuento", "Utilidad", "Costo Envío", "Dias Entrega",
    ]
    fact = fact[columnas_fact].copy()
    fact.columns = [
        "numero_venta",
        "id_tiempo_salida", "id_tiempo_entrega",
        "id_cliente", "id_producto", "id_region", "id_envio",
        "ventas", "cantidad", "descuento", "utilidad", "costo_envio", "dias_entrega",
    ]

    print(f"  -> Registros de hechos: {len(fact)}")
    return fact


def transformar(datos_crudos: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Orquesta todas las transformaciones y devuelve el modelo estrella completo."""
    df_ventas = limpiar_ventas(datos_crudos["ventas"])
    df_productos = datos_crudos["productos"]
    df_regiones = datos_crudos["regiones"]

    dim_tiempo = construir_dim_tiempo(df_ventas)
    dim_cliente = construir_dim_cliente(df_ventas)
    dim_producto = construir_dim_producto(df_productos)
    dim_region = construir_dim_region(df_ventas, df_regiones)
    dim_envio = construir_dim_envio(df_ventas)
    fact_ventas = construir_fact_ventas(
        df_ventas, dim_tiempo, dim_cliente, dim_producto, dim_region, dim_envio
    )

    return {
        "dim_tiempo": dim_tiempo,
        "dim_cliente": dim_cliente,
        "dim_producto": dim_producto,
        "dim_region": dim_region,
        "dim_envio": dim_envio,
        "fact_ventas": fact_ventas,
    }

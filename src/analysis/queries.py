"""
Módulo de análisis: responde las preguntas del archivo Excel usando el modelo estrella.
Cada función corresponde a una consulta analítica sobre el data warehouse.
"""

import pandas as pd
from src.models.star_schema import consultar


# ---------------------------------------------------------------------------
# 1. Ventas totales por año
# ---------------------------------------------------------------------------
def ventas_por_anio() -> pd.DataFrame:
    return consultar("""
        SELECT
            t.anio                          AS "Año",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Total Utilidad",
            ROUND(SUM(f.costo_envio), 2)    AS "Total Costo Envío",
            COUNT(DISTINCT f.numero_venta)  AS "N° Transacciones"
        FROM fact_ventas f
        JOIN dim_tiempo t ON f.id_tiempo_salida = t.id_tiempo
        GROUP BY t.anio
        ORDER BY t.anio
    """)


# ---------------------------------------------------------------------------
# 2. Ventas por categoría y sub-categoría de producto
# ---------------------------------------------------------------------------
def ventas_por_categoria() -> pd.DataFrame:
    return consultar("""
        SELECT
            p.categoria                     AS "Categoría",
            p.sub_categoria                 AS "Sub-Categoría",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad",
            SUM(f.cantidad)                 AS "Unidades Vendidas"
        FROM fact_ventas f
        JOIN dim_producto p ON f.id_producto = p.id_producto
        GROUP BY p.categoria, p.sub_categoria
        ORDER BY "Total Ventas" DESC
    """)


# ---------------------------------------------------------------------------
# 3. Ventas por segmento de cliente
# ---------------------------------------------------------------------------
def ventas_por_segmento() -> pd.DataFrame:
    return consultar("""
        SELECT
            c.segmento                      AS "Segmento",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad",
            COUNT(DISTINCT c.id_cliente)    AS "N° Clientes"
        FROM fact_ventas f
        JOIN dim_cliente c ON f.id_cliente = c.id_cliente
        GROUP BY c.segmento
        ORDER BY "Total Ventas" DESC
    """)


# ---------------------------------------------------------------------------
# 4. Top 10 países por ventas totales
# ---------------------------------------------------------------------------
def top10_paises() -> pd.DataFrame:
    return consultar("""
        SELECT
            r.pais                          AS "País",
            r.mercado                       AS "Mercado",
            r.region                        AS "Región",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad"
        FROM fact_ventas f
        JOIN dim_region r ON f.id_region = r.id_region
        GROUP BY r.pais, r.mercado, r.region
        ORDER BY "Total Ventas" DESC
        LIMIT 10
    """)


# ---------------------------------------------------------------------------
# 5. Ventas por mercado y región
# ---------------------------------------------------------------------------
def ventas_por_mercado_region() -> pd.DataFrame:
    return consultar("""
        SELECT
            r.mercado                       AS "Mercado",
            r.region                        AS "Región",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad",
            ROUND(AVG(f.descuento)*100, 2)  AS "Descuento Promedio (%)"
        FROM fact_ventas f
        JOIN dim_region r ON f.id_region = r.id_region
        GROUP BY r.mercado, r.region
        ORDER BY "Total Ventas" DESC
    """)


# ---------------------------------------------------------------------------
# 6. Análisis por método de envío y prioridad
# ---------------------------------------------------------------------------
def analisis_envio() -> pd.DataFrame:
    return consultar("""
        SELECT
            e.metodo_envio                  AS "Método Envío",
            e.prioridad_envio               AS "Prioridad",
            COUNT(*)                        AS "N° Envíos",
            ROUND(AVG(f.dias_entrega), 1)   AS "Días Entrega Promedio",
            ROUND(SUM(f.costo_envio), 2)    AS "Costo Envío Total",
            ROUND(AVG(f.costo_envio), 2)    AS "Costo Envío Promedio"
        FROM fact_ventas f
        JOIN dim_envio e ON f.id_envio = e.id_envio
        GROUP BY e.metodo_envio, e.prioridad_envio
        ORDER BY e.prioridad_envio, "Días Entrega Promedio"
    """)


# ---------------------------------------------------------------------------
# 7. Top 10 productos más rentables
# ---------------------------------------------------------------------------
def top10_productos_rentables() -> pd.DataFrame:
    return consultar("""
        SELECT
            p.nombre_producto               AS "Producto",
            p.categoria                     AS "Categoría",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad Total",
            ROUND(SUM(f.ventas), 2)         AS "Ventas Total",
            SUM(f.cantidad)                 AS "Unidades"
        FROM fact_ventas f
        JOIN dim_producto p ON f.id_producto = p.id_producto
        GROUP BY p.nombre_producto, p.categoria
        ORDER BY "Utilidad Total" DESC
        LIMIT 10
    """)


# ---------------------------------------------------------------------------
# 8. Evolución mensual de ventas por año
# ---------------------------------------------------------------------------
def evolucion_mensual() -> pd.DataFrame:
    return consultar("""
        SELECT
            t.anio                          AS "Año",
            t.mes                           AS "Mes",
            t.nombre_mes                    AS "Nombre Mes",
            ROUND(SUM(f.ventas), 2)         AS "Total Ventas",
            ROUND(SUM(f.utilidad), 2)       AS "Total Utilidad"
        FROM fact_ventas f
        JOIN dim_tiempo t ON f.id_tiempo_salida = t.id_tiempo
        GROUP BY t.anio, t.mes, t.nombre_mes
        ORDER BY t.anio, t.mes
    """)


# ---------------------------------------------------------------------------
# 9. Clientes con mayor utilidad generada (Top 10)
# ---------------------------------------------------------------------------
def top10_clientes() -> pd.DataFrame:
    return consultar("""
        SELECT
            c.nombre_cliente                AS "Cliente",
            c.segmento                      AS "Segmento",
            ROUND(SUM(f.utilidad), 2)       AS "Utilidad Total",
            ROUND(SUM(f.ventas), 2)         AS "Ventas Total",
            COUNT(*)                        AS "N° Compras"
        FROM fact_ventas f
        JOIN dim_cliente c ON f.id_cliente = c.id_cliente
        GROUP BY c.nombre_cliente, c.segmento
        ORDER BY "Utilidad Total" DESC
        LIMIT 10
    """)


# ---------------------------------------------------------------------------
# 10. Impacto del descuento sobre la utilidad
# ---------------------------------------------------------------------------
def impacto_descuento() -> pd.DataFrame:
    return consultar("""
        SELECT
            CASE
                WHEN f.descuento = 0        THEN 'Sin descuento'
                WHEN f.descuento <= 0.2     THEN '1%–20%'
                WHEN f.descuento <= 0.4     THEN '21%–40%'
                WHEN f.descuento <= 0.6     THEN '41%–60%'
                ELSE                             'Más del 60%'
            END                             AS "Rango Descuento",
            COUNT(*)                        AS "N° Transacciones",
            ROUND(AVG(f.utilidad), 2)       AS "Utilidad Promedio",
            ROUND(SUM(f.ventas), 2)         AS "Ventas Total"
        FROM fact_ventas f
        GROUP BY "Rango Descuento"
        ORDER BY MIN(f.descuento)
    """)


def ejecutar_todos_los_analisis() -> dict[str, pd.DataFrame]:
    """Ejecuta todas las consultas y devuelve un diccionario con los resultados."""
    analisis = {
        "ventas_por_anio": ventas_por_anio,
        "ventas_por_categoria": ventas_por_categoria,
        "ventas_por_segmento": ventas_por_segmento,
        "top10_paises": top10_paises,
        "ventas_por_mercado_region": ventas_por_mercado_region,
        "analisis_envio": analisis_envio,
        "top10_productos_rentables": top10_productos_rentables,
        "evolucion_mensual": evolucion_mensual,
        "top10_clientes": top10_clientes,
        "impacto_descuento": impacto_descuento,
    }
    resultados = {}
    for nombre, fn in analisis.items():
        print(f"\n{'='*60}")
        print(f"  {nombre.upper().replace('_', ' ')}")
        print('='*60)
        df = fn()
        print(df.to_string(index=False))
        resultados[nombre] = df
    return resultados

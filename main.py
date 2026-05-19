"""
Punto de entrada principal del pipeline ETL + Modelo Estrella.

Flujo:
  1. Extracción   → lee hojas del Excel
  2. Transformación → limpia y construye dimensiones + tabla de hechos
  3. Carga         → persiste en SQLite y exporta CSV
  4. Análisis      → ejecuta consultas analíticas sobre el modelo
"""

from src.etl.extractor import extraer_datos
from src.etl.transformer import transformar
from src.etl.loader import cargar
from src.analysis.queries import ejecutar_todos_los_analisis


def main() -> None:
    print("\n" + "="*60)
    print("  PIPELINE ETL — MODELO ESTRELLA DE VENTAS")
    print("="*60 + "\n")

    datos_crudos = extraer_datos()
    modelo = transformar(datos_crudos)
    cargar(modelo)

    print("\n" + "="*60)
    print("  ANÁLISIS DE RESULTADOS")
    print("="*60)
    ejecutar_todos_los_analisis()

    print("\n[OK] Pipeline finalizado exitosamente.")
    print("  Base de datos: output/star_schema.db")
    print("  CSVs:          output/csv/")


if __name__ == "__main__":
    main()

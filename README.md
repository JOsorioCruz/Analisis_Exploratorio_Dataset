# Actividad Unidad 4 — Modelado Dimensional y Proceso ETL

---

## Portada

| Campo | Detalle |
|---|---|
| **Institución** | Universidad de Cartagena — CTEV |
| **Programa** | Ciencias de Datos |
| **Asignatura** | Fundamentos de Business Intelligence |
| **Actividad** | Unidad 4: Modelado Dimensional y Procesos ETL |
| **Estudiante** | Jairo Osorio |
| **Correo** | josorioc@unicartagena.edu.co |
| **Fecha** | Mayo 2026 |

---

## 1. Introducción

El análisis de grandes volúmenes de datos transaccionales requiere modelos de almacenamiento optimizados para la toma de decisiones. El **modelado dimensional** y en particular el **esquema estrella** es la estructura fundamental en los sistemas de inteligencia de negocios (BI), pues separa los datos en tablas de hechos (métricas cuantitativas) y tablas de dimensiones (contexto descriptivo), facilitando consultas analíticas de alto rendimiento.

En esta actividad se aplica un **proceso ETL** completo (Extracción, Transformación y Carga) sobre un dataset de ventas de supermercado con 51 290 registros transaccionales, abarcando los años 2011–2014 en múltiples mercados globales. El resultado es un **data warehouse** en formato SQLite compuesto por cinco dimensiones y una tabla de hechos, sobre el cual se ejecutan consultas analíticas que responden a preguntas de negocio.

---

## 2. Objetivos

### 2.1 Objetivo General

Diseñar e implementar un modelo de datos de tipo estrella a partir del dataset de ventas suministrado, aplicando un proceso ETL completo con Python y respondiendo a las preguntas analíticas planteadas en el archivo Excel.

### 2.2 Objetivos Específicos

1. Realizar un análisis exploratorio del dataset para identificar variables cuantitativas, categóricas y problemas de calidad de datos.
2. Implementar un pipeline ETL modular en Python que extraiga, limpie, normalice y estructure los datos conforme al modelo dimensional.
3. Diseñar el esquema estrella con una tabla de hechos central y cinco tablas de dimensiones, incluyendo claves sustitutas.
4. Cargar el modelo en una base de datos SQLite y exportar cada tabla como archivo CSV.
5. Responder las preguntas analíticas del archivo Excel mediante consultas SQL sobre el modelo construido.

---

## 3. Desarrollo de la Actividad

### 3.1 Análisis Exploratorio del Dataset

El archivo `Dataset Venta.xlsx` contiene seis hojas:

| Hoja | Filas | Columnas | Descripción |
|---|---|---|---|
| Ventas Supermercado | 51 290 | 21 | Transacciones de ventas 2011–2014 |
| Regiones | 152 | 3 | Mapeo País → Mercado → Región |
| Productos | 10 768 | 4 | Catálogo de productos |
| Funciones de Texto | — | — | Hoja de trabajo (vacía) |
| Funciones de Búsqueda y Ref | — | — | Hoja de trabajo (vacía) |
| Tablas Dinámicas | — | — | Tabla de referencia de prioridades de envío |

#### Variables identificadas

**Variables cuantitativas (medidas de la tabla de hechos):**

| Variable | Tipo | Descripción |
|---|---|---|
| Ventas | float | Monto de venta por línea de transacción |
| Cantidad | int | Unidades vendidas |
| Descuento | float | Tasa de descuento aplicada (0.0–0.85) |
| Utilidad | float | Ganancia neta (puede ser negativa) |
| Costo Envío | float | Costo logístico de la transacción |

**Variables categóricas (posibles dimensiones):**

| Variable | Valores únicos | Dimensión asignada |
|---|---|---|
| Método Envio | 4 (normalizados) | dim_envio |
| Prioridad Envio | 4 | dim_envio |
| Segmento | 3 | dim_cliente |
| País / Ciudad / Estado | 152 países | dim_region |
| Mercado / Región | 7 mercados | dim_region |
| Categoría / Sub-Categoría | 3 / 17 | dim_producto |

#### Problemas de calidad identificados

| Problema | Columna afectada | Ejemplo | Solución aplicada |
|---|---|---|---|
| Espacios internos múltiples | `Método Envio` | `"Standard      Class "` | `str.strip()` + `re.sub(r"\s+", " ")` |
| Fecha fragmentada | Mes/Dia/Año Salida y Entrega | 3 columnas separadas | Consolidar con `pd.to_datetime` |
| Sin duplicados | Todas | — | Verificado: 0 duplicados |
| Sin nulos | Todas | — | Verificado: 0 nulos |

---

### 3.2 Proceso ETL

El pipeline ETL se implementó en tres módulos independientes siguiendo el principio de responsabilidad única:

```
src/
├── etl/
│   ├── extractor.py    # Fase E — lectura del Excel
│   ├── transformer.py  # Fase T — limpieza y construcción del modelo
│   └── loader.py       # Fase L — persistencia en SQLite y CSV
├── models/
│   └── star_schema.py  # Helpers de conexión y consulta
└── analysis/
    └── queries.py      # Consultas analíticas sobre el modelo
```

#### Fase E — Extracción

Se leen las tres hojas con datos (`Ventas Supermercado`, `Regiones`, `Productos`) usando `pandas.read_excel`. Las hojas de trabajo vacías son ignoradas.

```python
def extraer_datos(ruta: str = EXCEL_PATH) -> dict[str, pd.DataFrame]:
    datos = {}
    for clave, nombre_hoja in SHEETS.items():
        df = pd.read_excel(ruta, sheet_name=nombre_hoja)
        datos[clave] = df
    return datos
```

#### Fase T — Transformación

**Limpieza de ventas:**

```python
# Normalización de espacios en Método Envio
df["Método Envio"] = df["Método Envio"].str.strip().str.replace(r"\s+", " ", regex=True)

# Consolidación de fechas fragmentadas
df["Fecha Salida"] = pd.to_datetime(
    {"year": df["Año Salida"], "month": df["Mes Salida"], "day": df["Dia Salida"]}
)

# Cálculo de días de entrega
df["Dias Entrega"] = (df["Fecha Entrega"] - df["Fecha Salida"]).dt.days
```

**Construcción de dimensiones con claves sustitutas:**

Cada dimensión recibe una clave sustituta (`id_*`) generada como índice secuencial entero, independiente de los identificadores de negocio originales.

| Dimensión | Clave natural | Clave sustituta | Registros |
|---|---|---|---|
| dim_tiempo | fecha (date) | id_tiempo | 1 468 |
| dim_cliente | Número Cliente | id_cliente | 1 590 |
| dim_producto | ID Producto | id_producto | 10 292 |
| dim_region | Ciudad+Estado+País | id_region | 5 634 |
| dim_envio | Método+Prioridad | id_envio | 12 |

---

### 3.3 Diseño del Modelo Estrella

#### Diagrama del Esquema Estrella

```
                    ┌─────────────────────┐
                    │     dim_tiempo      │
                    │─────────────────────│
                    │ PK id_tiempo        │
                    │    fecha            │
                    │    anio             │
                    │    mes              │
                    │    nombre_mes       │
                    │    trimestre        │
                    │    semestre         │
                    │    dia              │
                    │    dia_semana       │
                    └──────────┬──────────┘
                               │ 1:N (salida)
                               │ 1:N (entrega)
┌──────────────────┐           │           ┌──────────────────────┐
│   dim_cliente    │           │           │    dim_producto      │
│──────────────────│           │           │──────────────────────│
│ PK id_cliente    │           │           │ PK id_producto       │
│    numero_cliente│           │           │    codigo_producto   │
│    nombre_cliente│           │           │    categoria         │
│    segmento      │           │           │    sub_categoria     │
└────────┬─────────┘           │           │    nombre_producto   │
         │ 1:N                 │           └─────────────┬────────┘
         │            ┌────────▼──────────────┐          │ 1:N
         └───────────►│      fact_ventas      │◄─────────┘
                      │───────────────────────│
                      │    numero_venta       │
                      │ FK id_tiempo_salida   │◄──┐
                      │ FK id_tiempo_entrega  │   │ dim_tiempo
                      │ FK id_cliente         │◄──┘
                      │ FK id_producto        │
                      │ FK id_region          │
                      │ FK id_envio           │
                      │    ventas (medida)    │
                      │    cantidad (medida)  │
                      │    descuento (medida) │
                      │    utilidad (medida)  │
                      │    costo_envio (med.) │
                      │    dias_entrega (med.)│
                      └────────┬──────────────┘
                               │
              ┌────────────────┴─────────────────┐
              │                                  │
  ┌───────────▼──────────┐          ┌────────────▼───────────┐
  │      dim_region      │          │      dim_envio         │
  │──────────────────────│          │────────────────────────│
  │ PK id_region         │          │ PK id_envio            │
  │    ciudad            │          │    metodo_envio        │
  │    estado            │          │    prioridad_envio     │
  │    pais              │          └────────────────────────┘
  │    mercado           │
  │    region            │
  └──────────────────────┘
```

#### Definición formal de tablas

**fact_ventas** (tabla central):

| Columna | Tipo | Rol |
|---|---|---|
| numero_venta | INTEGER | Identificador de negocio |
| id_tiempo_salida | INTEGER | FK → dim_tiempo |
| id_tiempo_entrega | INTEGER | FK → dim_tiempo |
| id_cliente | INTEGER | FK → dim_cliente |
| id_producto | INTEGER | FK → dim_producto |
| id_region | INTEGER | FK → dim_region |
| id_envio | INTEGER | FK → dim_envio |
| ventas | REAL | **Medida** |
| cantidad | INTEGER | **Medida** |
| descuento | REAL | **Medida** |
| utilidad | REAL | **Medida** |
| costo_envio | REAL | **Medida** |
| dias_entrega | INTEGER | **Medida** |

---

### 3.4 Carga del Modelo

El módulo `loader.py` persiste el modelo en dos formatos:

- **SQLite** (`output/star_schema.db`): base de datos relacional con índices sobre todas las FK para optimizar los JOINs.
- **CSV** (`output/csv/*.csv`): archivos independientes por tabla para integración con herramientas de BI como Power BI o Tableau.

```python
# Carga en SQLite con creación de índices
with sqlite3.connect(db_path) as con:
    df.to_sql(nombre_tabla, con, if_exists="replace", index=False)

# Índices sobre claves foráneas
"CREATE INDEX IF NOT EXISTS idx_fv_cliente ON fact_ventas(id_cliente)"
```

---

## 4. Análisis de Resultados

### 4.1 Ventas Totales por Año

| Año | Total Ventas | Total Utilidad | N° Transacciones |
|---|---|---|---|
| 2011 | $2 259 450,90 | $248 940,81 | 4 109 |
| 2012 | $2 677 438,69 | $307 415,28 | 4 881 |
| 2013 | $3 405 746,45 | $406 935,23 | 5 954 |
| 2014 | $4 299 865,87 | $504 165,97 | 7 339 |

**Interpretación:** El negocio muestra una tendencia de crecimiento sostenido. Las ventas aumentaron un **90,3 %** entre 2011 y 2014, mientras que la utilidad creció un **102,5 %** en el mismo periodo, lo que indica una mejora en la eficiencia operacional.

---

### 4.2 Ventas por Categoría de Producto

| Categoría | Sub-Categoría | Total Ventas | Utilidad |
|---|---|---|---|
| Technology | Phones | $1 706 824,14 | $216 717,01 |
| Technology | Copiers | $1 509 436,27 | $258 567,55 |
| Furniture | Chairs | $1 501 681,76 | $140 396,27 |
| Office Supplies | Storage | $1 127 085,86 | $108 461,49 |
| **Furniture** | **Tables** | **$757 041,92** | **–$64 083,39** |

**Interpretación:** La sub-categoría **Tables** (Muebles) genera pérdidas acumuladas de $64 083, a pesar de un volumen de ventas considerable. Esto sugiere que los descuentos o los costos de producto erosionan completamente el margen. Se recomienda revisar la política de precios de esta línea.

**Copiers** es la sub-categoría con mayor utilidad por unidad vendida ($34,69/unidad), lo que la posiciona como la línea más rentable en términos relativos.

---

### 4.3 Ventas por Segmento de Cliente

| Segmento | Total Ventas | Utilidad | N° Clientes |
|---|---|---|---|
| Consumer | $6 507 949,42 | $749 239,78 | 818 |
| Corporate | $3 824 697,52 | $441 208,33 | 476 |
| Home Office | $2 309 854,97 | $277 009,18 | 296 |

**Interpretación:** El segmento **Consumer** representa el 50,4 % del total de ventas, aunque también cuenta con el mayor número de clientes (818). El segmento **Home Office** tiene el menor número de clientes pero una utilidad por cliente promedio de $935,17, superior a Consumer ($915,94) y Corporate ($926,91).

---

### 4.4 Top 10 Países por Ventas

| País | Mercado | Total Ventas | Utilidad |
|---|---|---|---|
| United States | US | $2 297 200,86 | $286 397,02 |
| Australia | APAC | $925 235,85 | $103 907,43 |
| France | EU | $858 931,08 | $109 029,00 |
| China | APAC | $700 562,03 | $150 683,08 |
| Germany | EU | $628 840,03 | $107 322,82 |
| Mexico | LATAM | $622 590,62 | $102 818,10 |
| India | APAC | $589 650,10 | $129 071,84 |
| United Kingdom | EU | $528 576,30 | $111 900,15 |
| Indonesia | APAC | $404 887,50 | $15 608,68 |
| Brazil | LATAM | $361 106,42 | $30 090,50 |

**Interpretación:** Estados Unidos domina con el 17,8 % del total de ventas globales. **China** e **India** destacan por su alta rentabilidad relativa (21,5 % y 21,9 % de margen), mientras que **Indonesia** y **Brasil** muestran márgenes reducidos (3,9 % y 8,3 %) que ameritan revisión de estrategia comercial.

---

### 4.5 Análisis por Método de Envío y Prioridad

| Método Envío | Prioridad | N° Envíos | Días Entrega Prom. | Costo Envío Total |
|---|---|---|---|---|
| Same Day | Critical | 742 | 0,0 | $46 969,49 |
| First Class | Critical | 1 734 | 2,1 | $105 361,22 |
| Second Class | Critical | 1 456 | 2,3 | $82 493,57 |
| Standard Class | Low | 2 424 | 6,5 | $65 633,31 |
| Standard Class | Medium | 21 542 | 5,1 | $351 618,50 |

**Interpretación:** **Standard Class con prioridad Medium** concentra el 42 % de todos los envíos y es la combinación más frecuente, con un tiempo de entrega promedio de 5,1 días y el mayor costo logístico acumulado. Los envíos de prioridad **Critical** se entregan en 0–2,3 días, coherente con la tabla de referencia del archivo Excel (límite superior de 2 días para Critical).

---

### 4.6 Impacto del Descuento sobre la Utilidad

| Rango Descuento | N° Transacciones | Utilidad Promedio | Ventas Total |
|---|---|---|---|
| Sin descuento | 29 009 | $61,04 | $6 992 410,95 |
| 1 %–20 % | 10 953 | $46,69 | $3 719 880,18 |
| 21 %–40 % | 4 367 | **–$42,88** | $1 083 897,81 |
| 41 %–60 % | 4 817 | **–$80,60** | $673 723,63 |
| Más del 60 % | 2 144 | **–$111,55** | $172 589,33 |

**Interpretación:** A partir del 21 % de descuento, la utilidad promedio por transacción se vuelve negativa. El 21,9 % de todas las transacciones operan con descuentos superiores al 20 %, generando pérdidas. Reducir los descuentos agresivos podría tener un impacto significativo en la rentabilidad global.

---

### 4.7 Top 10 Clientes por Utilidad

| Cliente | Segmento | Utilidad Total | N° Compras |
|---|---|---|---|
| Tamara Chand | Corporate | $8 672,90 | 88 |
| Raymond Buch | Consumer | $8 453,05 | 71 |
| Sanjit Chand | Consumer | $8 205,38 | 69 |
| Hunter Lopez | Consumer | $7 816,57 | 53 |
| Bill Eplett | Home Office | $7 410,01 | 102 |

---

### 4.8 Top 10 Productos Más Rentables

| Producto | Categoría | Utilidad Total | Ventas Total |
|---|---|---|---|
| Canon imageCLASS 2200 Advanced Copier | Technology | $25 199,93 | $61 599,82 |
| Cisco Smart Phone, Full Size | Technology | $17 238,52 | $76 441,53 |
| Motorola Smart Phone, Full Size | Technology | $17 027,11 | $73 156,30 |
| Hoover Stove, Red | Office Supplies | $11 728,70 | $25 581,15 |
| Sauder Classic Bookcase, Traditional | Furniture | $10 672,07 | $39 108,30 |

**Interpretación:** La **Canon imageCLASS 2200** tiene el mayor margen de utilidad relativo (40,9 %). Los tres primeros productos pertenecen a Tecnología, confirmando que esta categoría es el motor de rentabilidad del negocio.

---

## 5. Metodología Aplicada

### 5.1 Herramientas

| Herramienta | Versión | Uso |
|---|---|---|
| Python | 3.13 | Lenguaje principal |
| pandas | 2.2.3 | Manipulación y transformación de datos |
| openpyxl | 3.1.5 | Lectura del archivo Excel |
| SQLite | (stdlib) | Persistencia del data warehouse |

### 5.2 Principios de diseño aplicados

- **Separación de responsabilidades**: cada módulo tiene una única función (extracción, transformación o carga).
- **Claves sustitutas**: todas las dimensiones usan claves enteras generadas secuencialmente, desacopladas de las claves de negocio.
- **Rol-playing dimension**: `dim_tiempo` es referenciada dos veces desde `fact_ventas` (fecha de salida y fecha de entrega), patrón estándar del modelado dimensional de Kimball.
- **PEP8**: código formateado con nombres descriptivos, funciones cortas y tipado estático con anotaciones.

---

## 6. Conclusiones

1. **El modelo estrella construido** permite responder preguntas analíticas complejas mediante JOINs simples y directos, validando la ventaja del modelado dimensional frente a un esquema normalizado.

2. **La calidad del dataset** es alta: no contiene nulos ni duplicados, aunque sí presenta problemas de formato en la columna `Método Envio` (espacios irregulares), que fueron corregidos en la fase de transformación.

3. **Los descuentos superiores al 20 %** generan pérdidas en el margen neto por transacción. La política de descuentos es el principal factor de riesgo para la rentabilidad del negocio.

4. **Tecnología es la categoría más rentable** en términos de utilidad, mientras que **Tables** (Furniture) opera con pérdidas acumuladas de más de $64 000, sugiriendo la necesidad de una revisión estratégica.

5. **El crecimiento de ventas interanual del 90 %** en el período 2011–2014 indica una expansión del negocio, con mejora simultánea en márgenes de utilidad, lo que refleja eficiencia operacional creciente.

6. **El pipeline ETL modular** desarrollado en Python es reproducible, escalable y fácil de mantener. Puede adaptarse a nuevas fuentes de datos sin modificar la lógica de carga o análisis.

---

## 7. Referencias Bibliográficas

- Kimball, R., & Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (3rd ed.). Wiley.
- McKinney, W. (2022). *Python for Data Analysis* (3rd ed.). O'Reilly Media.
- pandas Development Team. (2024). *pandas documentation*. https://pandas.pydata.org/docs/
- Python Software Foundation. (2024). *sqlite3 — DB-API 2.0 interface for SQLite databases*. https://docs.python.org/3/library/sqlite3.html
- van Rossum, G., & Warsaw, B. (2001). *PEP 8 — Style Guide for Python Code*. https://peps.python.org/pep-0008/

---

## Anexo: Estructura del Proyecto

```
actividad_4_ciencias_de_datos/
├── actividad/
│   ├── Dataset Venta.xlsx        # Fuente de datos original
│   ├── Actividad Unidad 4.pdf   # Descripción de la actividad
│   └── introduccion.md
├── src/
│   ├── etl/
│   │   ├── extractor.py          # Fase E: lectura del Excel
│   │   ├── transformer.py        # Fase T: limpieza y modelado
│   │   └── loader.py             # Fase L: SQLite y CSV
│   ├── models/
│   │   └── star_schema.py        # Helpers de consulta SQL
│   └── analysis/
│       └── queries.py            # 10 consultas analíticas
├── output/
│   ├── star_schema.db            # Data warehouse SQLite
│   └── csv/                      # Tablas en formato CSV
│       ├── dim_tiempo.csv
│       ├── dim_cliente.csv
│       ├── dim_producto.csv
│       ├── dim_region.csv
│       ├── dim_envio.csv
│       └── fact_ventas.csv
├── main.py                        # Punto de entrada del pipeline
├── requirements.txt               # Dependencias
├── informe_actividad_4.md         # Este documento
└── CLAUDE.md
```

## Anexo: Instrucciones de Ejecución

```bash
# 1. Activar el entorno virtual
source .venv/bin/activate

# 2. Instalar dependencias (solo la primera vez)
pip install -r requirements.txt

# 3. Ejecutar el pipeline completo
python3 main.py
```

El comando `python3 main.py` realiza automáticamente las cuatro fases:
extracción → transformación → carga → análisis.

Los resultados se generan en `output/star_schema.db` y `output/csv/`.

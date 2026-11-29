# Pipeline ETL de Inflación — Banco Central de Chile

Pipeline de datos **automatizado de extremo a extremo** que extrae las series UF e IPC desde la API del Banco Central de Chile (BCCh), las procesa, las almacena en una base de datos y las visualiza en un dashboard interactivo de Power BI. El flujo completo se ejecuta una vez al mes los días de publicación de datos del BCCh.

---

## El Problema

Cuando el dinero pierde valor a lo largo del tiempo, ¿cuánto de su valor se evapora realmente? ¿Y sirve de algo protegerse?

Este proyecto responde con datos reales del BCCh.

**¿Cuánto valor perdió la moneda desde 2015 hasta 2025, y cuánto se hubiera mantenido de haber estado en formato UF?**

La UF (Unidad de Fomento) es una unidad de cuenta chilena que se reajusta diariamente siguiendo el ritmo de la inflación. Este instrumento se utiliza para pactar transacciones reiteradas de largo plazo (como hipotecas, arriendos y contratos).

---

## Dashboard

![Dashboard de inflación](assets/dashboard_demo_bcch_pipeline.gif)

El peso perdió cerca del **38% de su poder de compra** en 11 años, mientras que un peso guardado en UF lo conservó casi intacto. La inflación alcanzó un peak de **14% anual en 2022**.

---

## Arquitectura (ETL)

El pipeline sigue un patrón ETL clásico (Extract → Transform → Load), orquestado por un script central y programado para ejecutarse automáticamente.

```
API BCCh ──► extract.py ──► transform.py ──► load.py ──► PostgreSQL ──► Power BI
 (REST)      (requests)      (pandas)      (SQLAlchemy)  (base local)  (dashboard)
                │               │               │
                └───────────────┴── main.py ────┘
                  (orquesta, con logging y reintentos)
                                    │
                         Windows Task Scheduler
                          (ejecución mensual)
```

- **Extract** — solicita las series IPC y UF a la API REST del Banco Central y las devuelve como DataFrames.  
- **Transform** — alinea ambas series a frecuencia mensual, calcula el índice base 100 y la variación interanual de la inflación (`ipc_var_anual`), y valida la integridad de los datos.  
- **Load** — carga el dataset de 6 columnas en PostgreSQL mediante escritura idempotente (`INSERT ... ON CONFLICT DO UPDATE`), normalizando valores faltantes a `NULL`.  
- **main.py** — orquesta las tres etapas con rutas portables, registro de eventos (logging) y reintentos ante fallos de red.  
- **Task Scheduler** — dispara el pipeline una vez al mes sin intervención manual.

---

## 🛠️ Especificaciones de la Arquitectura

| Componente | Selección Técnica | Justificación Técnica |
| :---- | :---- | :---- |
| **Fuente** | API REST Banco Central de Chile | `requests` puro en lugar de wrapper para control explícito de estado HTTP y códigos de respuesta. |
| **Orquestación** | Python Centralizado (`src/main.py`) | Manejo de logs nativo, creación automática de directorios y política de reintentos (3 intentos, backoff 5s). |
| **Programación** | Windows Task Scheduler | Disparo desatendido 1 vez al mes en fechas de publicación oficial. |
| **Transformación** | `pandas` | Alineación temporal (`resample("ME").last()`), índices base 100, variación interanual y chequeos de integridad. |
| **Persistencia** | PostgreSQL \+ `SQLAlchemy` | Operación idempotente mediante `INSERT ... ON CONFLICT DO UPDATE` sobre llave primaria `mes`. |
| **Capa de Consumo** | Power BI | Visualización de inflación acumulada e índice de protección UF. |

---

## Decisiones de Diseño

Esta sección documenta la razón detrás de las elecciones técnicas más relevantes.

**Frecuencia mensual, no diaria.** El IPC y la UF se actualizan una vez al mes. Ejecutar el pipeline a diario no aportaría nuevas publicaciones mensuales y realizaría llamadas innecesarias a la API.

**Carga idempotente (upsert).** La carga usa `INSERT ... ON CONFLICT DO UPDATE` sobre la llave primaria `mes`. Si el pipeline se ejecuta más de una vez, no duplica filas; actualiza los registros existentes y refresca `fecha_actualizacion`.

**"requests" sin librería.** Construir la extracción directamente con `requests` y validaciones explícitas de estado HTTP y códigos de respuesta mantiene el manejo de errores transparente y legible.

**Rutas portables ancladas a la raíz del repositorio.** Las rutas de archivos se resuelven de forma relativa a la raíz del proyecto (`Path(__file__).resolve().parent.parent`), creando `data/raw`, `data/processed` y `logs` automáticamente sin importar desde dónde se invoque el script.

**Manejo de errores por capas.** `extract.py` valida credenciales, estado HTTP y códigos de respuesta del BCCh; `transform.py` evita mutar los DataFrames de entrada y aplica aserciones de calidad de datos; `load.py` valida las variables de base de datos y convierte `NaN` a `None`; y `main.py` gestiona reintentos y logging.

---

## Hallazgos

- Entre enero de 2015 y diciembre de 2025, el IPC subió de 100 a **\~160**: el costo de vida creció \~60% y el peso perdió cerca del **38% de su poder de compra**.  
- El índice de la UF alcanzó **\~162** en el mismo período — siguiendo de cerca al IPC.  
- Esa cercanía confirma empíricamente que **la UF protege el valor frente a la inflación** a lo largo del horizonte de 11 años.  
- La inflación anual alcanzó un peak de **\~14% en 2022**, reflejando el episodio inflacionario pospandemia muy por encima de la meta del 3% del Banco Central.

---

## Cómo ejecutarlo

**Requisitos:** Python 3, PostgreSQL y una cuenta gratuita en la [Base de Datos Estadísticos del BCCh](https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/index.htm).

1. Clonar el repositorio e instalar dependencias:

```sh
pip install -r requirements.txt
```

2. Crear un archivo `.env` en la raíz (usando `.env.example` como plantilla) con las credenciales del BCCh y PostgreSQL:

```
BCCH_USER=your_email
BCCH_PASS=your_password
PG_HOST=localhost
PG_PORT=5432
PG_DATABASE=bcch_inflacion
PG_USER=postgres
PG_PASSWORD=your_password
```

3. Crear la base de datos y la tabla en PostgreSQL (`sql/schema.sql`):

```sh
psql -U postgres -c "CREATE DATABASE bcch_inflacion;"
psql -U postgres -d bcch_inflacion -f sql/schema.sql
```

4. Ejecutar el pipeline completo desde la raíz del repositorio:

```sh
python -m src.main
```

5. Conectar Power BI a la base de datos `bcch_inflacion` (tabla `inflacion_mensual`) para visualizar el dashboard.

---

## Estructura del Proyecto

```
bcch-inflacion-pipeline/
├── src/
│   ├── __init__.py
│   ├── extract.py            # Etapa 1: extracción desde la API del BCCh
│   ├── transform.py          # Etapa 2: alineación temporal, índices y validaciones
│   ├── load.py               # Etapa 3: carga idempotente a PostgreSQL
│   └── main.py               # Orquestador con logging y reintentos
├── sql/
│   └── schema.sql            # DDL de PostgreSQL para inflacion_mensual
├── data/
│   ├── raw/                  # CSVs crudos desde la API (ignorado en git)
│   └── processed/            # CSVs transformados (ignorado en git)
├── logs/                     # Logs de cada ejecución (ignorado en git)
├── notebooks/                # Notebooks exploratorios (solo referencia; src/main.py es la fuente única de verdad)
├── dashboard/                # Reporte Power BI (.pbix)
├── assets/                   # Recursos visuales del README
├── .env.example              # Plantilla de variables de entorno
├── .gitignore                # Reglas de exclusión de git
├── requirements.txt          # Dependencias de Python fijadas
├── README.md                 # Versión en inglés
└── README.es.md              # Versión en español
```

---

## Stack Tecnológico

| Capa | Herramienta |
| :---- | :---- |
| Extracción | Python (`requests`) |
| Transformación | Python (`pandas`) |
| Almacenamiento | PostgreSQL (`SQLAlchemy`, `psycopg2-binary`) |
| Orquestación | Python (`logging`), Windows Task Scheduler |
| Visualización | Power BI |
| Configuración | `python-dotenv` (gestión de credenciales) |

---

## Fuente de Datos

Series obtenidas desde la **Base de Datos Estadísticos del Banco Central de Chile**. El IPC es producido originalmente por el Instituto Nacional de Estadísticas (INE) y republicado por el BCCh.

- **IPC empalmado** (`G073.IPC.IND.2023.M`, base 2023=100), serie mensual  
- **Unidad de Fomento (UF)** (`F073.UFF.PRE.Z.D`), serie diaria remuestreada a cierre de mes (`resample("ME").last()`)
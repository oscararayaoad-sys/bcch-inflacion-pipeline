<<<<<<< HEAD
# Pipeline ETL de Inflación — Banco Central de Chile

Pipeline de datos **automatizado de extremo a extremo** que extrae las series UF e IPC desde la API del Banco Central de Chile (BCCh), las procesa, las almacena en una base de datos y las visualiza en un dashboard interactivo de Power BI. El flujo completo se ejecuta una vez al mes los días de publicación de datos del BCCh.

---

## El Problema

Cuando el dinero pierde valor a lo largo del tiempo, ¿cuánto de su valor se evapora realmente? ¿Y sirve de algo protegerse?

Este proyecto responde con datos reales del BCCh.

**¿Cuánto valor perdió la moneda desde 2015 hasta 2025, y cuánto se hubiera mantenido de haber estado en formato UF?**

La UF (Unidad de Fomento) es una unidad de cuenta chilena que se reajusta diariamente siguiendo el ritmo de la inflación. Este instrumento se utiliza para pactar transacciones reiteradas de largo plazo (como hipotecas, arriendos y contratos).
=======
# Inflation ETL Pipeline — Central Bank of Chile

An **end-to-end automated data pipeline** that extracts the UF and CPI series from the Central Bank of Chile (BCCh) API, processes them, stores them in a database, and visualizes them in an interactive Power BI dashboard. The complete flow runs once a month on BCCh data update days.

---

## The Problem

When money loses value over time, how much of its value actually evaporates? And is there any point in protecting oneself?

This project answers using real data from the BCCh.

**How much value did the currency lose from 2015 to 2025, and how much would have been maintained had it been in UF format?**

The UF (Unidad de Fomento) is a Chilean unit of account that is adjusted daily following the rate of inflation. This instrument is used to agree on repeated long-term transactions (such as mortgages, leases, and contracts).
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965

---

## Dashboard

<<<<<<< HEAD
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
=======
![Inflation Dashboard](assets/dashboard_demo_bcch_pipeline.gif)

The peso lost nearly **38% of its purchasing power** in 11 years, while a peso saved in UF kept it almost intact. Inflation reached a peak of **14% annually in 2022**.

---

## Architecture (ETL)

The pipeline follows a classic ETL pattern (Extract → Transform → Load), orchestrated by a central script and scheduled to run automatically.

```
BCCh API  ──►  extract.py  ──►  transform.py  ──►  load.py  ──►  PostgreSQL  ──►  Power BI
 (REST)        (requests)       (pandas)       (SQLAlchemy)   (local base)    (dashboard)
                    │                │              │
                    └────────────────┴── main.py ───┘
                       (orchestrates, with logging and retries)
                                    │
                         Windows Task Scheduler
                           (monthly execution)
```

- **Extract** — requests the CPI and UF series from the Central Bank REST API and returns them as DataFrames.
- **Transform** — aligns both series to monthly frequency, calculates the base 100 index and the year-over-year variation of inflation.
- **Load** — loads the data into PostgreSQL with idempotent writing (running the pipeline twice does not duplicate data).
- **main.py** — orchestrates the three stages, with event logging and retries on network failure.
- **Task Scheduler** — triggers the pipeline once a month, without intervention.

---

## 🛠️ Architecture Specifications

| Component | Technical Selection | Technical Justification |
| :--- | :--- | :--- |
| **Source** | Central Bank of Chile REST API | Pure `requests` instead of wrapper for full response control. |
| **Orchestration** | Centralized Python (`main.py`) | Native log handling and retry policy (3 attempts, 5s backoff). |
| **Scheduling** | Windows Task Scheduler | Unattended trigger once a month on official publication dates. |
| **Transformation** | `pandas` | Temporal alignment (daily resample to monthly) and vectorized variation calculation. |
| **Persistence** | PostgreSQL + `SQLAlchemy` | Idempotent operation via `INSERT ... ON CONFLICT DO UPDATE`. |
| **Consumption Layer** | Power BI | Visualization of accumulated inflation and UF protection index. |

---

## Design Decisions

This section documents the reason behind the most relevant technical choices.

**Monthly frequency, not daily.** CPI and UF are updated once a month. Therefore, it is useless to program the pipeline to run daily as this will not update new results. It would also make unnecessary API calls.

**Idempotent loading (upsert).** The load uses "INSERT ... ON CONFLICT DO UPDATE" on a primary key per month. If the pipeline runs twice, for whatever reason, it will not duplicate rows, only update existing ones. This guarantees quality for an unsupervised process.

**"requests" without a library.** Despite the existence of an official library covering the BCCh API (which even returns full ready DataFrames), we chose to build extraction with "requests" to favor control over error handling in a way that improves code readability and simplicity.

**Paths anchored to script location.** File paths are auto-calculated absolutely from the script itself ('pathlib'), not from the execution directory. This makes the pipeline robust so it runs identically whether executed by a human, a terminal, or Windows Task Scheduler.

**Layered error handling.** The extraction function contextualizes errors (which series failed and why), and the orchestrator decides the retry policy. Each layer provides information only it knows, without invading responsibilities of another.

---

## Findings

- Between January 2015 and December 2025, CPI rose from 100 to **~160**: That is, the cost of living grew ~60%, and the peso lost nearly **38% of its purchasing power**.
- The UF index reached **~162** in the same period — basically identical to the CPI.
- That closeness empirically confirms that **UF shields value against inflation**: their curves overlap for 11 full years, just as its design promises.
- Annual inflation reached a peak of **~14% in 2022**, reflecting the post-pandemic inflationary episode, well above the Central Bank's 3% target.

---

## How to run it

**Requirements:** Python 3, PostgreSQL, and a free account at the [BCCh Statistical Database](https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/index.htm).

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file in the root (use `.env.example` as a template) with BCCh and PostgreSQL credentials:
   ```
   BCCH_USER=your_email
   BCCH_PASS=your_password
   PG_HOST=localhost
   PG_PORT=5432
   PG_DATABASE=bcch_inflacion
   PG_USER=postgres
   PG_PASSWORD=your_password
   ```

3. Create the database and table in PostgreSQL (see `sql/schema.sql`).

4. Run the full pipeline:
   ```bash
   cd src
   python main.py
   ```

5. Connect Power BI to the `bcch_inflacion` database (`inflacion_mensual` table) for the dashboard.

---

## Project Structure
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965

```
bcch-inflacion-pipeline/
├── src/
<<<<<<< HEAD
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
=======
│   ├── extract.py      # Stage 1: extraction from BCCh API
│   ├── transform.py    # Stage 2: temporal alignment and indices
│   ├── load.py         # Stage 3: idempotent load to PostgreSQL
│   └── main.py         # Orchestrator with logging and retries
├── data/
│   ├── raw/            # raw data from API
│   └── processed/      # transformed data
├── logs/               # logs for each execution
├── notebooks/          # exploration and development (reference)
├── .env.example        # credentials template
├── requirements.txt
└── README.md
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
```

---

<<<<<<< HEAD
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
=======
## Tech Stack

| Layer | Tool |
|------|-------------|
| Extraction | Python (`requests`) |
| Transformation | Python (`pandas`) |
| Storage | PostgreSQL (`SQLAlchemy`) |
| Orchestration | Python (`logging`), Windows Task Scheduler |
| Visualization | Power BI |
| Configuration | `python-dotenv` (credentials management) |

---

## Data Source

Series obtained from the **Statistical Database of the Central Bank of Chile**. CPI is originally produced by the National Statistics Institute (INE) and republished by the BCCh.

- Spliced CPI (2023=100 base), monthly
- Unidad de Fomento (UF), daily
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965

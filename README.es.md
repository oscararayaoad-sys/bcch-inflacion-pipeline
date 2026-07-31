# Inflation ETL Pipeline — Central Bank of Chile

An **end-to-end automated data pipeline** that extracts the UF and CPI series from the Central Bank of Chile (BCCh) API, processes them, stores them in a database, and visualizes them in an interactive Power BI dashboard. The complete flow runs once a month on BCCh data update days.

---

## The Problem

When money loses value over time, how much of its value actually evaporates? And is there any point in protecting oneself?

This project answers using real data from the BCCh.

**How much value did the currency lose from 2015 to 2025, and how much would have been maintained had it been in UF format?**

The UF (Unidad de Fomento) is a Chilean unit of account that is adjusted daily following the rate of inflation. This instrument is used to agree on repeated long-term transactions (such as mortgages, leases, and contracts).

---

## Dashboard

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

```
bcch-inflacion-pipeline/
├── src/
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
```

---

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

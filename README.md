<div align="center">

# FinPay — Indian Digital Payment Monitoring & Analytics

**End-to-end DBMS + BI demo of India's digital payments — UPI, cards, net banking & wallets in ₹ INR.**

![SQL Server 2022](https://img.shields.io/badge/SQL%20Server-2022-CC2927?logo=microsoftsqlserver&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DirectQuery%20%C2%B7%20PT10S-F2C811?logo=powerbi&logoColor=black)
![DBeaver](https://img.shields.io/badge/DBeaver-26-382923?logo=dbeaver&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-32%20tests-brightgreen?logo=pytest&logoColor=white)

<img src="docs/assets/animated-presentation.webp" alt="FinPay animated presentation — one UPI tap, live everywhere (looping)" width="860" />

*43 s looping 3D walkthrough · [open the interactive presentation](Animated%20Presentation.html)*

[Overview](#1-overview) · [Screenshots](#3-screenshots) · [Architecture](#4-architecture) · [Quick Start](#8-quick-start) · [Demo Walkthrough](#9-classroom-demo--viva-walkthrough) · [API](#11-api-reference) · [Power BI](#12-power-bi-dashboard) · [Tests](#15-tests)

</div>

---

## Table of Contents

- **Get started:** [Overview](#1-overview) · [At a Glance](#2-at-a-glance) · [Screenshots](#3-screenshots) · [Architecture](#4-architecture) · [Tech Stack](#5-tech-stack) · [Repository Layout](#6-repository-layout)
- **Run it:** [First-Time Setup](#7-first-time-setup) · [Quick Start](#8-quick-start) · [Command Cheat-Sheet](#81-command-cheat-sheet) · [Demo Walkthrough](#9-classroom-demo--viva-walkthrough)
- **Reference:** [Database Design](#10-database-design) · [API Reference](#11-api-reference) · [Power BI Dashboard](#12-power-bi-dashboard) · [Payment Simulator](#13-payment-simulator)
- **Quality & extras:** [Automation Scripts](#14-automation-scripts) · [Tests](#15-tests) · [Diagrams, Videos & Report](#16-diagrams-videos--report) · [Troubleshooting](#17-troubleshooting) · [FAQ](#18-faq) · [Notes](#19-notes)

---

## 1. Overview

**FinPay** is a classroom-ready, live-demo system that simulates an Indian digital payment and watches it flow through every layer of the stack:

1. A customer submits a simulated payment in the **Payment Simulator** (`http://127.0.0.1:8600/`) — e.g. Rahul Sharma paying ₹2,500 by UPI at Reliance Retail via Razorpay in Karnataka (`IN-DEMO-001`).
2. The **FastAPI** backend executes parameterized SQL Server **stored procedures** (`india.usp_create_payment`, `india.usp_update_payment_status`).
3. **SQL Server 2022** (`FinTechOpsDB`) writes the row into the normalized `india` schema and appends an audit entry to `dbo.sql_ops_log` (`channel = 'finpay_india'`).
4. **DBeaver** shows the new transaction instantly via the auto-refreshing **Live Monitor** script (5 s).
5. **Power BI Desktop** refreshes automatically every **10 seconds** (`PT10S` automatic page refresh) over **DirectQuery**, updating KPIs, charts, risk analysis and the database-ops monitor.

> [!NOTE]
> All transactions are simulated for DBMS & BI demonstration. Existing `dbo.*` USD tables in `FinTechOpsDB` are preserved untouched; every Indian payment object lives in the `india` schema.

### 1.1 Why It Stands Out

| Strength | What it delivers |
| :--- | :--- |
| **Real database engineering** | Normalized star-ish `india` schema, PK/FK/CHECK/UNIQUE constraints, persisted computed column (`net_settlement_inr`), covering indexes, stored procedures with transactions, error handling and audit logging |
| **Live, not static** | DirectQuery Power BI with `PT10S` automatic page refresh — every demo click shows up in the dashboard ~10 s later |
| **Full audit trail** | Every INSERT/UPDATE from the procedures lands in `dbo.sql_ops_log` (`channel = 'finpay_india'`), surfaced in DBeaver and Power BI's Database Ops page |
| **Tested end to end** | 32 pytest tests covering DB invariants, DBeaver scripts, live API lifecycle, concurrency, SQL-injection literals, PBIP structure and DAX safety |
| **Reproducible** | Idempotent `init_database.py`, one-command launcher (`open_all.cmd`), portable DBeaver restore, `.env.example`, seeded demo data |

---

## 2. At a Glance

| Aspect | Detail |
| :--- | :--- |
| **Domain** | Indian digital payments — UPI, Credit/Debit Cards, Net Banking, Wallets (₹ INR) |
| **Gateways** | Razorpay, Cashfree, PayU, PhonePe PG |
| **Merchants / States** | Reliance Retail, Flipkart, Swiggy, Tata Digital, Apollo Pharmacy · 8 Indian states |
| **Database** | SQL Server 2022 · `FinTechOpsDB` · schema `india` (6 tables, 6 views, 2 procedures) |
| **Backend** | FastAPI + Uvicorn on `:8600`, `pyodbc`, Pydantic v2 |
| **Frontend** | No-build single-file Payment Simulator (`frontend/payment-simulator/index.html`) |
| **Dashboard** | Power BI PBIP · 5 pages · DirectQuery · 10 s auto-refresh · 91 DAX measures |
| **Demo reference** | `IN-DEMO-001` — Rahul Sharma · ₹2,500 · UPI · Reliance Retail · Razorpay · Karnataka |
| **Tests** | 32 pytest tests (DB / live-API tests auto-skip when those services are not running) |

---

## 3. Screenshots

| Payment Simulator — live KPIs & payments | Power BI Dashboard — live Overview page |
| :---: | :---: |
| [<img src="docs/assets/simulator-live.png" alt="FinPay Payment Simulator showing live KPIs — 19 transactions, ₹2,05,988 volume, 78.95% approval rate — and the live payments table" width="450" />](docs/assets/simulator-live.png) | [<img src="docs/assets/powerbi-overview.png" alt="FinPay Power BI Overview page: Total Transactions 19, Total Payment Volume ₹2.06 L, Approval Rate 78.9%, Failed 15.8%" width="450" />](docs/assets/powerbi-overview.png) |

| Architecture — Archify diagram | Payment Journey — Archify sequence diagram |
| :---: | :---: |
| [<img src="docs/assets/architecture-diagram.png" alt="FinPay architecture diagram" width="450" />](docs/assets/architecture-diagram.png) | [<img src="docs/assets/payment-journey-sequence.png" alt="FinPay payment journey sequence diagram" width="450" />](docs/assets/payment-journey-sequence.png) |

*Click any preview to open the full-resolution image. **Payment Simulator** is a live 2× capture (2880×1364) from the running `:8600` API; **Power BI** screenshots are live captures from Power BI Desktop over DirectQuery (`FinTechOpsDB`) — see [§12 Power BI Dashboard](#12-power-bi-dashboard) for all 5 pages and the cycling preview. The two **Archify** PNGs are clean Exports of the interactive diagrams linked in [§4 Architecture](#4-architecture).*

---

## 4. Architecture

```mermaid
flowchart LR
    P([Payer]) -->|"Load demo · submit"| S["Payment Simulator<br/>index.html · :8600"]
    S -->|"POST /api/payments"| A["FastAPI Backend<br/>main.py + payment_service.py"]
    A -->|"EXEC india.usp_*"| D[("SQL Server 2022<br/>FinTechOpsDB · india schema")]
    D -->|"writes audit row"| L[("dbo.sql_ops_log<br/>channel = finpay_india")]
    V["DBeaver 26<br/>Live Monitor · 5s"] -.->|"5s live poll"| D
    B["Power BI Desktop<br/>DirectQuery · PT10S"] -.->|"DirectQuery · PT10S"| D
```

Two interactive, explorable **Archify** diagrams ship with the project — open the HTML files in any browser (dark/light themes, zoom, path tracing, export):

| Diagram | Interactive file | What it shows |
| :--- | :--- | :--- |
| **System Architecture** | [`.archify/architecture-finpay-system-overview-20261219-104031/finpay-system-overview.html`](.archify/architecture-finpay-system-overview-20261219-104031/finpay-system-overview.html) | Components, the Docker/DB boundary, DBeaver & Power BI read paths |
| **Payment Journey (sequence)** | [`.archify/sequence-finpay-payment-journey-20261207-073800/finpay-payment-journey.html`](.archify/sequence-finpay-payment-journey-20261207-073800/finpay-payment-journey.html) | Message-by-message trace from Rahul's tap to the 5 s / 10 s dashboards |

---

## 5. Tech Stack

| Layer | Technology | Location |
| :--- | :--- | :--- |
| **Database** | Microsoft SQL Server 2022 (`FinTechOpsDB`, `india` schema) in Docker container `fintech-ops-mssql` | `database/` |
| **DB client & demo** | DBeaver 26 — Live Monitor (5 s refresh), CRUD/execution-plan tab, ERD, classroom script | `database/dbeaver/`, `database/FinPay_India_Schema.erd` |
| **Backend** | Python 3.14 · FastAPI · Uvicorn · Pydantic v2 · `pyodbc` | `backend/` |
| **Frontend** | Single-file HTML/CSS/JS payment simulator (no build step) | `frontend/payment-simulator/index.html` |
| **BI / Analytics** | Power BI Desktop (PBIP, DirectQuery, 10 s APR, 91 DAX measures) | `powerbi/` |
| **PBIP tooling** | Python generator + validator for the report/semantic model | `scripts/` |
| **Tests** | pytest + httpx (32 tests: static, DB, live API, PBIP invariants) | `tests/` |
| **Docs & media** | Project report, Archify diagrams, HyperFrames videos/deck | `documentation/`, `.archify/`, `cinematic_demo*/`, `finpay_showcase_deck/`, `docs/assets/` |

---

## 6. Repository Layout

```text
FinPay-Indian-Payment-Analytics/
├── backend/
│   ├── main.py                  # FastAPI routes (serves simulator at /, JSON API at /api/*)
│   ├── payment_service.py       # Parameterized stored-proc calls + validation
│   └── database.py              # pyodbc connection (.env driven, ODBC driver auto-pick)
├── frontend/payment-simulator/
│   └── index.html               # Dark-navy simulator UI (form, KPI cards, live payment table)
├── database/
│   ├── 01_create_schema.sql     # CREATE SCHEMA india
│   ├── 02_create_tables.sql     # dims + india.payments + covering indexes
│   ├── 03_seed_master_and_demo_data.sql
│   ├── 04_create_views.sql      # 6 reporting views
│   ├── 05_create_procedures.sql # usp_create_payment / usp_update_payment_status + audit
│   ├── 06_crud_and_analytics_demo.sql
│   ├── 07_classroom_demo_rahul.sql
│   ├── 08_dbeaver_live_monitor.sql
│   ├── 09_add_risk_and_failure_fields.sql   # idempotent risk/failure migration
│   ├── dbeaver/                 # 01 Live Monitor · 02 CRUD & Plans · 03 Classroom Demo
│   ├── layout_backup/workbench.xmi
│   └── FinPay_India_Schema.erd
├── powerbi/
│   ├── FinPay_Dashboard.pbip    # Open this in Power BI Desktop
│   ├── FinPay_Dashboard.Report/ # 5 report pages
│   ├── FinPay_Dashboard.SemanticModel/  # DirectQuery TMDL model + _Measures (91 DAX)
│   └── dax_measures.txt
├── scripts/
│   ├── init_database.py         # Apply SQL 01–05 + 09 (idempotent); --all adds 06–08
│   ├── build_finpay_pbip.py     # Regenerate the PBIP report/model/assets
│   ├── validate_finpay_pbip.py  # Static + schema validation (0 errors expected)
│   ├── render_presentation_preview.py  # HTML → looping WebP banner (docs/assets)
│   ├── export_archify_previews.py      # Archify viewer Export → PNG for README previews
│   ├── export_simulator_preview.py     # 2x live capture of the Payment Simulator (docs/assets)
│   └── pbip/                    # Generator modules (theme, components, pages, TMDL, SVG)
├── tests/                       # pytest: API, DB/DirectQuery, PBIP, regressions, init
├── documentation/FinPay_Project_Report.md   # Report + 8-step viva guide
├── docs/assets/                 # README previews (WebP banner, Power BI GIF + pages, simulator, Archify)
├── Animated Presentation.html   # Interactive 3D (Three.js) looping payment walkthrough
├── .archify/                    # Interactive Archify diagrams (architecture + sequence)
├── cinematic_demo*/             # HyperFrames demo videos (MP4)
├── finpay_showcase_deck/        # HyperFrames HTML showcase deck (slideshow)
├── open_all.ps1 / open_all.cmd  # Boot Docker → API → DBeaver tabs → Simulator → Power BI
├── start_finpay.ps1             # Checks SQL Server health, starts FastAPI on :8600
├── restore_dbeaver_layout.ps1   # Restore cockpit layout + deploy scripts/ERD
├── requirements.txt
├── .env.example                 # Template for .env (never commit .env)
└── README.md
```

---

## 7. First-Time Setup

### 7.1 Prerequisites

- **Windows** with PowerShell, **Docker Desktop**, and **DBeaver** installed.
- **Docker container `fintech-ops-mssql`** running SQL Server 2022 (`localhost,1433`) with the pre-existing database **`FinTechOpsDB`** and its `dbo.*` USD tables.
- **Microsoft ODBC Driver 17 or 18 for SQL Server** installed.
- **Python 3.11+** and **Power BI Desktop** (for the dashboard).

### 7.2 Environment

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env      # then edit MSSQL_SA_PASSWORD / SQL_* values
```

| Variable | Purpose | Default (`.env.example`) |
| :--- | :--- | :--- |
| `MSSQL_SA_PASSWORD` | SQL Server password (**required**, no fallback) | `change-me` |
| `SQL_HOST` | SQL Server host:port | `127.0.0.1,1433` |
| `SQL_DATABASE` | Database name | `FinTechOpsDB` |
| `SQL_USER` | SQL login | `sa` |
| `SQL_TRUST_CERT` | `TrustServerCertificate` | `yes` |
| `API_HOST` / `API_PORT` | Uvicorn bind | `0.0.0.0` / `8600` |

### 7.3 Database Bootstrap (Idempotent)

Make sure `fintech-ops-mssql` is healthy, then apply the schema, seed, views and procedures in order:

```powershell
.venv\Scripts\python.exe scripts\init_database.py            # 01–05 + 09
.venv\Scripts\python.exe scripts\init_database.py --dry-run  # list scripts/batches only
.venv\Scripts\python.exe scripts\init_database.py --all      # also 06, 07, 08 demo/monitor scripts
```

### 7.4 DBeaver Workspace

The three demo tabs live in `database/dbeaver/` and the ERD in `database/FinPay_India_Schema.erd`. Deploy them (and restore the FinPay cockpit layout) for the current Windows user:

```powershell
powershell -ExecutionPolicy Bypass -File .\restore_dbeaver_layout.ps1
```

---

## 8. Quick Start

```powershell
# Lightweight: check SQL Server health and start FastAPI on :8600
powershell -ExecutionPolicy Bypass -File .\start_finpay.ps1

# Full demo launcher: Docker → FastAPI → DBeaver tabs/ERD → Simulator → Power BI
.\open_all.cmd
```

| Component | URL / Path |
| :--- | :--- |
| **Payment Simulator UI** | `http://127.0.0.1:8600/` |
| **REST API base** | `http://127.0.0.1:8600/api/` |
| **API health check** | `http://127.0.0.1:8600/api/health` |
| **Swagger / OpenAPI docs** | `http://127.0.0.1:8600/docs` |
| **Power BI report** | `powerbi/FinPay_Dashboard.pbip` (DirectQuery · 10 s auto-refresh) |
| **SQL Server** | `localhost,1433` · `FinTechOpsDB` · schema `india` |

Manual backend start:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8600
```

### 8.1 Command Cheat-Sheet

| Task | Command |
| :--- | :--- |
| Start the backend only | `.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8600` |
| Launch the full classroom demo | `.\open_all.cmd` |
| Apply / re-apply database scripts | `.venv\Scripts\python.exe scripts\init_database.py` |
| Rebuild the Power BI PBIP | `.venv\Scripts\python.exe scripts\build_finpay_pbip.py` |
| Validate the Power BI PBIP | `.venv\Scripts\python.exe scripts\validate_finpay_pbip.py` |
| Run the test suite | `.venv\Scripts\python.exe -m pytest -q` |
| Restore DBeaver tabs + layout | `powershell -ExecutionPolicy Bypass -File .\restore_dbeaver_layout.ps1` |
| Check SQL Server container health | `docker inspect -f "{{.State.Health.Status}}" fintech-ops-mssql` |

---

## 9. Classroom Demo / Viva Walkthrough

The full 8-step script lives in [`documentation/FinPay_Project_Report.md`](documentation/FinPay_Project_Report.md):

1. Open the Simulator and click **Load Rahul Demo** — fills `IN-DEMO-001`, ₹2,500, UPI, Reliance Retail, Razorpay, Karnataka.
2. Click **1. Create Payment (PENDING)** → `india.usp_create_payment` inserts a `PENDING` row and writes an `INSERT` audit row to `dbo.sql_ops_log`.
3. Show `IN-DEMO-001` immediately in **DBeaver** (`database/dbeaver/01_FinPay_Live_Monitor.sql`, 5 s auto-refresh).
4. Click **Success** in the Simulator (or run `03_FinPay_Classroom_Demo_Rahul.sql` Step 4) → `PENDING → SUCCESS` plus an `UPDATE` audit row.
5. Wait ~10 seconds → **Power BI** refreshes via DirectQuery (`PT10S`) and the KPIs, charts and Database Ops page update live.
6. Advance `SUCCESS → SETTLED` by running `03_FinPay_Classroom_Demo_Rahul.sql` Step 5 and show `net_settlement_inr` (amount − fee).
7. Run `02_FinPay_CRUD_and_Execution_Plans.sql` to demonstrate SELECT, INSERT, UPDATE, DELETE, JOIN + GROUP BY + HAVING, subquery and CTE; highlight a query and press **Ctrl+Shift+E** for the execution plan (`SET STATISTICS IO ON`).
8. Open **Power BI → Database Ops** and section 6 of the Live Monitor to show the `finpay_india` audit trail, then discuss the Import vs DirectQuery trade-offs in the report.

> [!TIP]
> If `IN-DEMO-001` already exists, the API returns `409` and the Simulator shows a hint — run the classroom script (it deletes and re-creates the ref) or use another payment reference.

---

## 10. Database Design

**Schema `india`** — all monetary values in INR ₹; all writes logged to `dbo.sql_ops_log` with `channel = 'finpay_india'`.

```mermaid
erDiagram
    dim_merchants ||--o{ payments : "merchant_id"
    dim_gateways ||--o{ payments : "gateway_id"
    dim_payment_methods ||--o{ payments : "method_id"
    dim_regions ||--o{ payments : "region_id"

    payments {
        BIGINT payment_id PK
        NVARCHAR payment_ref UK
        NVARCHAR customer_name
        NVARCHAR customer_email
        INT merchant_id FK
        INT gateway_id FK
        INT method_id FK
        INT region_id FK
        DECIMAL amount_inr
        DECIMAL fee_inr
        DECIMAL net_settlement_inr "persisted computed"
        NVARCHAR status "PENDING|SUCCESS|FAILED|SETTLED"
        INT risk_score "0-100"
        NVARCHAR failure_reason
        BIT is_blocked
        DATETIME2 created_at
        DATETIME2 updated_at
    }
```

*`india.dim_date` links to payments in the reporting layer via `vw_payment_details.payment_date = dim_date.full_date`; `dbo.sql_ops_log` is shared audit infrastructure filtered by `channel = 'finpay_india'`.*

### 10.1 Tables (`database/02_create_tables.sql`)

| Table | Seed rows | Purpose |
| :--- | :---: | :--- |
| `india.dim_merchants` | 5 | Reliance Retail, Flipkart, Swiggy, Tata Digital, Apollo Pharmacy |
| `india.dim_gateways` | 4 | Razorpay, Cashfree, PayU, PhonePe PG (with `fee_pct`) |
| `india.dim_payment_methods` | 5 | UPI, Credit Card, Debit Card, Net Banking, Digital Wallets |
| `india.dim_regions` | 8 | Indian states with zone (`South`, `West`, …) |
| `india.dim_date` | 730 | Date dimension (2026–2027) with `fy_label` |
| `india.payments` | seeded + live | Fact table: `amount_inr`, `fee_inr`, persisted `net_settlement_inr`, `status`, `risk_score` (0–100, checked), `failure_reason`, `is_blocked`, timestamps |

Indexes: `IX_india_payments_created_at` (covering, DESC), `IX_india_payments_status` (covering). `status` is constrained to `PENDING | SUCCESS | FAILED | SETTLED`.

### 10.2 Views (`database/04_create_views.sql`, latest in `09_…`)

| View | Used by |
| :--- | :--- |
| `india.vw_payment_details` | API payment listing, Power BI main fact (`risk_band`, `payment_date`, `days_ago`) |
| `india.vw_payment_kpis` | Health API + simulator KPI cards |
| `india.vw_period_options` | Power BI 7D / 30D / 90D period slicer |
| `india.vw_method_analytics` | Live Monitor method mix + chart |
| `india.vw_region_analytics` | State/zone analytics |
| `india.vw_db_ops_monitor` | Power BI **Database Ops** page (INSERT/UPDATE/DELETE counters, latest op) |

### 10.3 Stored Procedures (`database/05_create_procedures.sql` + `09_…`)

- **`india.usp_create_payment`** — validates inputs, sets `PENDING`, computes fee, inserts into `india.payments`, writes an `INSERT` row to `dbo.sql_ops_log`, returns the new row through `vw_payment_details`. Duplicate refs raise an error mapped to **HTTP 409**.
- **`india.usp_update_payment_status`** — transitions status, clears/sets `failure_reason` (default `Gateway Declined` for `FAILED`), manages `is_blocked` and `risk_score`, logs an `UPDATE` row, returns the updated row.

The ERD is in [`database/FinPay_India_Schema.erd`](database/FinPay_India_Schema.erd) (DBeaver diagram, aligned with the live schema).

### 10.4 Sample Query — Live Monitor KPI Section

```sql
SELECT total_transactions, total_volume_inr, approval_rate_pct,
       failed_transactions, risky_transactions, blocked_transactions
FROM india.vw_payment_kpis;
```

---

## 11. API Reference

**Base URL:** `http://127.0.0.1:8600` · **Interactive docs:** `http://127.0.0.1:8600/docs`

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/` | Serves the Payment Simulator HTML |
| `GET` | `/api/health` | DB connectivity + database name/schema + KPI row + ops monitor row |
| `POST` | `/api/payments` | Create a payment via `usp_create_payment` (optionally auto-confirm to another status). Returns the payment row. `409` on duplicate `payment_ref` |
| `GET` | `/api/payments` | List latest payments + KPIs. Query: `limit` (1–200, default 25), `status`, `days` (≥0), `blocked_only` |
| `GET` | `/api/payments/{payment_ref}` | Fetch one payment from `vw_payment_details` (`404` if missing) |
| `PATCH` | `/api/payments/{payment_ref}/status` | Update status (`PENDING/SUCCESS/FAILED/SETTLED`), optional `failure_reason`, `is_blocked`, `risk_score` (`404` missing, `409` invalid transition/blocked) |
| `GET` | `/api/ops` | Latest `dbo.sql_ops_log` rows where `channel = 'finpay_india'` (`limit` 1–200) |

<details>
<summary><b>POST /api/payments</b> — request body, field rules &amp; example</summary>

```json
{
  "customer_name": "Rahul Sharma",
  "customer_email": "rahul.sharma@demo.in",
  "merchant_id": 1,
  "gateway_id": 1,
  "method_id": 1,
  "region_id": 1,
  "amount_inr": 2500.0,
  "payment_ref": "IN-DEMO-001",
  "auto_confirm": true,
  "final_status": "SUCCESS",
  "risk_score": 18,
  "failure_reason": null,
  "is_blocked": false
}
```

- `merchant_id` 1–5 · `gateway_id` 1–4 · `method_id` 1–5 · `region_id` 1–8
- `amount_inr` > 0 (≤ 1,00,00,000) · `risk_score` 0–100 · `final_status` ∈ `PENDING|SUCCESS|FAILED|SETTLED`
- Blank/omitted `payment_ref` auto-generates `IN-XXXXXXXX`.
- Blocked payments cannot be auto-confirmed (or transitioned) to `SUCCESS`/`SETTLED` unless `is_blocked: false` is explicitly passed; `FAILED → SETTLED` directly is rejected.

```powershell
curl -s -X POST http://127.0.0.1:8600/api/payments `
  -H "Content-Type: application/json" `
  -d '{"customer_name":"Rahul Sharma","customer_email":"rahul.sharma@demo.in","amount_inr":2500,"payment_ref":"IN-DEMO-001","auto_confirm":false,"final_status":"PENDING"}'
```

</details>

<details>
<summary><b>PATCH /api/payments/{payment_ref}/status</b> — request body &amp; examples</summary>

```json
{ "status": "SUCCESS", "risk_score": 15 }
```

```powershell
# Advance the demo payment to SETTLED
curl -s -X PATCH http://127.0.0.1:8600/api/payments/IN-DEMO-001/status `
  -H "Content-Type: application/json" -d '{"status":"SETTLED"}'
```

</details>

---

## 12. Power BI Dashboard

Open **`powerbi/FinPay_Dashboard.pbip`** in Power BI Desktop.

<div align="center">

<img src="docs/assets/powerbi-dashboard.gif" alt="FinPay Power BI dashboard cycling through all 5 pages: Overview, Transactions Analytics, Merchant & Regional Analytics, Payment Risk & Failure Analysis, Database Ops" width="860" />

*Live capture from Power BI Desktop — all 5 pages cycling (Overview → Transactions → Merchants → Risk → Database Ops), connected with DirectQuery to `FinTechOpsDB`.*

</div>

### 12.1 Report Pages & Live Screenshots

| Page | What it shows | Live screenshot (click to enlarge) |
| :--- | :--- | :---: |
| **Overview** | Headline KPIs (Total Transactions, Total Payment Volume ₹, Approval Rate, Failed), period slicer (7D/30D/90D), method mix, state map, insights | [<img src="docs/assets/powerbi-overview.png" alt="Power BI Overview page" width="300" />](docs/assets/powerbi-overview.png) |
| **Transactions Analytics** | Volume/txn trends, status mix, average ticket, processing fees, net settlement, growth deltas | [<img src="docs/assets/powerbi-transactions.png" alt="Power BI Transactions Analytics page" width="300" />](docs/assets/powerbi-transactions.png) |
| **Merchant & Regional Analytics** | Merchant leaderboard, state/zone performance, share analysis | [<img src="docs/assets/powerbi-merchants.png" alt="Power BI Merchant & Regional Analytics page" width="300" />](docs/assets/powerbi-merchants.png) |
| **Payment Risk & Failure Analysis** | Risk bands, risky rate, blocked transactions, failure reasons, approval/failure rate deltas | [<img src="docs/assets/powerbi-risk.png" alt="Power BI Payment Risk & Failure Analysis page" width="300" />](docs/assets/powerbi-risk.png) |
| **Database Ops** | Live `finpay_india` SQL audit log, INSERT/UPDATE/DELETE counters, latest op, last refreshed | [<img src="docs/assets/powerbi-dbops.png" alt="Power BI Database Ops page" width="300" />](docs/assets/powerbi-dbops.png) |

### 12.2 Model & Maintenance

- **Storage mode:** DirectQuery on `india` views + `dbo.sql_ops_log` (no import; always live).
- **Refresh:** every page has automatic page refresh **`PT10S` (10 seconds)**.
- **Measures:** 91 DAX measures in `_Measures` (period-aware totals, approval/failure/risky rates, MoM growth, conditional colours, donut centre labels, formatted ₹ Lakh/Crore display).

Regenerate / validate after editing the generator:

```powershell
.venv\Scripts\python.exe scripts\build_finpay_pbip.py     # rebuild report + model + SVG assets
.venv\Scripts\python.exe scripts\validate_finpay_pbip.py  # expect: 0 errors across 5 PT10S APR pages
```

<details>
<summary><b>Sample DAX measures</b></summary>

```dax
Total Transactions =
VAR _Days = [Selected Period Days]
RETURN CALCULATE(COUNTROWS('india vw_payment_details'),
                 'india vw_payment_details'[days_ago] <= _Days)

Approval Rate =
VAR _t = [Total Transactions]
RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([Successful Transactions], 0), _t, 0))

Total Payment Volume Display =
VAR _v = [Total Payment Volume]
RETURN IF(_v >= 10000000, "₹" & FORMAT(DIVIDE(_v, 10000000), "0.00") & " Cr",
       IF(_v >= 100000,  "₹" & FORMAT(DIVIDE(_v, 100000),   "0.00") & " L",
           "₹" & FORMAT(_v, "#,0")))
```

Full DAX source is exported in [`powerbi/dax_measures.txt`](powerbi/dax_measures.txt).

</details>

---

## 13. Payment Simulator

`frontend/payment-simulator/index.html` — served by FastAPI at `/`:

- Clean, light product UI: text wordmark, connection status, and a 4-stat **metric strip** (Total transactions, Total payment volume, Approval rate, Failed transactions).
- **Payment form:** customer name/email, merchant, gateway, method, Indian state, amount (INR), optional payment reference — with one primary action (*Create payment (PENDING)*), a secondary *Pay & confirm (SUCCESS)* and a *Load Rahul demo* link.
- **Live payments table** (latest 8 rows, auto-refreshes every 3 s): reference, customer/merchant, method/state, right-aligned amount, status dot (Settled, Success, Pending, Failed), created timestamp, and lifecycle actions — *Approve* / *Decline* for PENDING, *Retry* for FAILED, *Settle* for SUCCESS.
- Rendering uses safe DOM APIs (`textContent`), and API/network errors are shown in the status panel.

*(Screenshot: see [§3 Screenshots](#3-screenshots).)*

---

## 14. Automation Scripts

| Script | Purpose |
| :--- | :--- |
| `scripts/init_database.py` | Applies `database/01–05` + `09` in order (idempotent); `--all` adds `06–08`; `--dry-run` lists batches |
| `scripts/build_finpay_pbip.py` | Deterministically rebuilds `powerbi/FinPay_Dashboard.*` (pages, TMDL, theme, SVG assets) |
| `scripts/validate_finpay_pbip.py` | Validates DirectQuery model, pages, APR, theme, navigations and bindings |
| `scripts/render_presentation_preview.py` | Drives the unmodified `Animated Presentation.html` (hero → 8 scenes) in headless Chrome, records the canvas with MediaRecorder and writes the smooth, full-colour `docs/assets/animated-presentation.webp` banner via ffmpeg (deps: `websocket-client`, ffmpeg) |
| `scripts/export_archify_previews.py` | Exports the two Archify diagrams with their own Export → PNG action (light theme) into `docs/assets/architecture-diagram.png` and `docs/assets/payment-journey-sequence.png` |
| `scripts/export_simulator_preview.py` | Opens the running simulator (`:8600`), waits for live KPIs + payment rows, and saves a 2x full-page capture to `docs/assets/simulator-live.png` |
| `start_finpay.ps1` | Checks SQL Server container health, starts FastAPI on `:8600`, prints URLs |
| `open_all.ps1` / `open_all.cmd` | Full launcher: boots Docker → FastAPI → deploys DBeaver tabs/ERD → opens DBeaver, Simulator, Power BI |
| `restore_dbeaver_layout.ps1` | Restores saved DBeaver cockpit layout (rewriting user paths) and deploys `database/dbeaver/*.sql` + ERD |
| `database/dbeaver/01_FinPay_Live_Monitor.sql` | Single-grid 6-section live monitor (KPI, payments, risk, states, methods, ops log) |
| `database/dbeaver/02_FinPay_CRUD_and_Execution_Plans.sql` | CRUD lifecycle + JOIN/GROUP BY/HAVING, subquery, CTE, execution plans |
| `database/dbeaver/03_FinPay_Classroom_Demo_Rahul.sql` | Scripted `IN-DEMO-001` lifecycle `PENDING → SUCCESS → SETTLED` |

---

## 15. Tests

```powershell
.venv\Scripts\python.exe -m pytest -q          # 32 tests when SQL Server + API are up
```

Tests that need the live database are marked `requires_db`; tests that need the running FastAPI server are marked `requires_live_api`. When those dependencies are unavailable they are **skipped automatically** with a clear reason, so the static suite still runs anywhere (16 passed / 12 skipped without Docker).

| Test file | Tests | Coverage |
| :--- | :---: | :--- |
| `tests/test_finpay_pbip.py` | 9 | PBIP build/validate scripts, pages, TMDL DirectQuery safety, DAX rules, SVG asset bindings |
| `tests/test_finpay_db_and_directquery.py` | 7 | DBeaver scripts execute cleanly, immutable `dbo.*` row counts, ERD ↔ live schema alignment, view/column/predicate parity |
| `tests/test_finpay_api.py` | 6 | Simulator page, error mapping (409/404/500), live health/ops/filters, end-to-end payment lifecycle & risk guards |
| `tests/test_finpay_challenger_regressions.py` | 6 | Boundary/SQLi-literal inputs, concurrent duplicate refs, stored-proc error codes, PBIR invariants, build determinism, DAX blank handling |
| `tests/test_init_database.py` | 4 | GO-batch splitting, script ordering, `--dry-run` |

---

## 16. Diagrams, Videos & Report

| Asset | Location |
| :--- | :--- |
| **Project report & 8-step viva guide** | [`documentation/FinPay_Project_Report.md`](documentation/FinPay_Project_Report.md) |
| **Animated 3D presentation** (interactive HTML — press START, then auto-loops) | `Animated Presentation.html` · looping WebP banner: `docs/assets/animated-presentation.webp` |
| **Power BI dashboard** (live captures) | `docs/assets/powerbi-{overview,transactions,merchants,risk,dbops}.png` · cycling GIF: `docs/assets/powerbi-dashboard.gif` |
| **Archify architecture diagram** (interactive HTML) | [`.archify/architecture-finpay-system-overview-20261219-104031/finpay-system-overview.html`](.archify/architecture-finpay-system-overview-20261219-104031/finpay-system-overview.html) |
| **Archify payment-journey sequence** (interactive HTML) | [`.archify/sequence-finpay-payment-journey-20261207-073800/finpay-payment-journey.html`](.archify/sequence-finpay-payment-journey-20261207-073800/finpay-payment-journey.html) |
| **Rahul classroom demo video** (MP4, ~1.9 MB) | `cinematic_demo/finpay_rahul_demo.mp4` |
| **Bytemonk-style demo video** (MP4, ~1.5 MB) | `cinematic_demo_bytemonk/finpay_bytemonk_demo.mp4` |
| **Showcase deck** (HyperFrames HTML slideshow) | `finpay_showcase_deck/index.html` |
| **ERD** (DBeaver) | `database/FinPay_India_Schema.erd` |

---

## 17. Troubleshooting

| Symptom | Fix |
| :--- | :--- |
| `fintech-ops-mssql is not healthy` | Start Docker Desktop, then `docker start fintech-ops-mssql`; confirm `docker inspect -f "{{.State.Health.Status}}" fintech-ops-mssql` → `healthy` |
| `MSSQL_SA_PASSWORD is not set` | Copy `.env.example` → `.env` and set the password |
| `No SQL Server ODBC driver installed` | Install *Microsoft ODBC Driver 18 (or 17) for SQL Server* |
| `/api/health` → 503 | SQL Server/DB not reachable; check container and `.env`; re-run `scripts/init_database.py` |
| DBeaver tabs/ERD missing after workspace reset | Run `restore_dbeaver_layout.ps1` (or `open_all.cmd`) |
| Tests show `skipped` | Start `fintech-ops-mssql` and the FastAPI server on `:8600`; skips list the missing dependency |
| Power BI shows data-source error | Verify `localhost,1433` / `FinTechOpsDB` credentials in the semantic model; confirm `scripts/init_database.py` has run |
| `git push` returns HTTP 401 with `gh` helper | Run `gh auth refresh -h github.com` and retry |

---

## 18. FAQ

<details>
<summary><b>Why DirectQuery + 10-second auto-refresh instead of Import mode?</b></summary>

Import mode is faster for large historical datasets but is static until refreshed. This project is about **live monitoring**: a payment created in the simulator must appear in the dashboard while the audience watches. DirectQuery queries SQL Server on every refresh, and `PT10S` automatic page refresh re-runs those queries every 10 seconds. The covering indexes on `india.payments` keep those live queries fast. Full comparison table is in [`documentation/FinPay_Project_Report.md`](documentation/FinPay_Project_Report.md).

</details>

<details>
<summary><b>Why keep the existing dbo.* tables and share dbo.sql_ops_log?</b></summary>

The pre-existing `dbo.*` USD tables belong to another workload and must stay untouched (integrity tests assert exact row counts). FinPay only adds the `india` schema and reuses the shared `dbo.sql_ops_log` audit table tagged with `channel = 'finpay_india'`, so DB operations from both schemas can be monitored side by side.

</details>

<details>
<summary><b>How does the payment status lifecycle work?</b></summary>

`PENDING → SUCCESS → SETTLED` is the happy path. `PENDING → FAILED` requires (or defaults to) a `failure_reason`. Blocked payments (`is_blocked = 1`) cannot be auto-confirmed or transitioned to `SUCCESS`/`SETTLED` unless explicitly unblocked, and `FAILED → SETTLED` directly is rejected (HTTP 409). Each transition is logged to `dbo.sql_ops_log`.

</details>

<details>
<summary><b>Can I run the tests without SQL Server or Docker?</b></summary>

Yes — `requires_db` / `requires_live_api` tests auto-skip with a reason; static PBIP tests and unit tests still pass (16 passed / 12 skipped). To run all 32, start `fintech-ops-mssql` and the FastAPI backend on `:8600`.

</details>

<details>
<summary><b>How do I reset the classroom demo payment?</b></summary>

Run `database/dbeaver/03_FinPay_Classroom_Demo_Rahul.sql` — it deletes any existing `IN-DEMO-001` row and recreates it through `usp_create_payment`, or simply use a different Payment Reference in the simulator.

</details>

---

## 19. Notes

- **All data is simulated** for a DBMS & Business Intelligence academic project; no real payment network, customer or merchant data is used.
- Monetary values are in **Indian Rupees (₹)**; formatting uses Indian digit grouping (`₹2,05,988`) and Lakh/Crore abbreviations in Power BI.
- The legacy `dbo.*` USD tables in `FinTechOpsDB` are never modified by FinPay scripts; only `dbo.sql_ops_log` is shared, filtered by `channel = 'finpay_india'`.
- `.env` is git-ignored — never commit credentials.

---

<div align="center">

**Built by [Syed Ayan](https://github.com/SyedAynan)** · If this project helped you, give it a ⭐

</div>

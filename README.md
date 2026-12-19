# FinPay – Indian Digital Payment Monitoring & Analytics System

An end-to-end **Microsoft SQL Server 2022 + DBeaver + Python FastAPI + Microsoft Power BI** academic DBMS & Business Intelligence project modeling India's digital payment ecosystem (`INR ₹`, UPI, Cards, Net Banking, Wallets; Razorpay, Cashfree, PayU, PhonePe PG; Indian states).

> **Note:** All transactions are simulated for DBMS & BI demonstration. Existing `dbo.*` USD tables in `FinTechOpsDB` are preserved untouched; all Indian payment objects live in the `india` schema and reuse `dbo.sql_ops_log` (`channel = 'finpay_india'`).

## 10-Second Presentation Workflow
1. Customer submits a simulated payment on **FinPay Simulator (`http://127.0.0.1:8600/`)** or via `database/07_classroom_demo_rahul.sql`.
2. **DBeaver** shows the new `india.payments` row and `dbo.sql_ops_log` entry immediately.
3. **Power BI Desktop (`powerbi/FinPay_Dashboard.pbip`)** automatically refreshes after **10 seconds (`PT10S` APR)** so you can explain the SQL operation first and then show the updated KPIs & charts live.

## Prerequisites & First-Time Setup
1. **Docker Desktop** running with the SQL Server 2022 container `fintech-ops-mssql` healthy (database `FinTechOpsDB` on `localhost,1433`).
2. **Python venv**: `.venv` with `pip install -r requirements.txt`.
3. **Environment**: copy `.env.example` → `.env` and set `MSSQL_SA_PASSWORD` / `SQL_*` values.
4. **Apply the database scripts** (idempotent; default runs `01–05` + `09`, `--all` also runs demo/monitor scripts `06–08`):
   ```powershell
   .venv\Scripts\python.exe scripts\init_database.py
   .venv\Scripts\python.exe scripts\init_database.py --dry-run   # just list scripts/batches
   ```
5. **DBeaver assets**: the three FinPay demo tabs are versioned in `database/dbeaver/` (`01_FinPay_Live_Monitor.sql`, `02_FinPay_CRUD_and_Execution_Plans.sql`, `03_FinPay_Classroom_Demo_Rahul.sql`) and the ERD in `database/FinPay_India_Schema.erd`. `restore_dbeaver_layout.ps1` (or `open_all.ps1`) copies them into the DBeaver workspace and restores the cockpit layout for the current Windows user. Run `restore_dbeaver_layout.ps1` once on a fresh machine or after resetting DBeaver.
6. **Tests**: `.venv\Scripts\python.exe -m pytest -q` — tests needing SQL Server (`requires_db`) or the live API on `:8600` (`requires_live_api`) are skipped automatically when those are unavailable.

## Quick Start
```powershell
powershell -ExecutionPolicy Bypass -File "S:\FinPay-Indian-Payment-Analytics\start_finpay.ps1"
```
(`open_all.ps1` additionally boots Docker, deploys the DBeaver tabs/ERD, and opens DBeaver + Simulator + Power BI.)
- **Simulator UI:** `http://127.0.0.1:8600/`
- **SQL Server:** `localhost,1433` | Database: `FinTechOpsDB` | Schema: `india`
- **Power BI Report:** `S:\FinPay-Indian-Payment-Analytics\powerbi\FinPay_Dashboard.pbip`

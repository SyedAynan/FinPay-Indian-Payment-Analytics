# FinPay – Indian Digital Payment Monitoring & Analytics System (Project Report & Viva Guide)

## 1. Architecture Overview
- **Frontend Simulator (`http://127.0.0.1:8600/`):** Simulates Indian digital payments (`INR ₹`, UPI, Cards, Net Banking, Wallets) across Indian states and gateways (`Razorpay`, `Cashfree`, `PayU`, `PhonePe PG`).
- **FastAPI Backend (`backend/main.py`):** Parameterized `pyodbc` calls executing `india.usp_create_payment` and `india.usp_update_payment_status` with duplicate `payment_ref` rejection (`HTTP 409`).
- **SQL Server 2022 (`FinTechOpsDB` on `localhost,1433`):** Normalized `india` schema preserving existing `dbo.*` USD tables and reusing `dbo.sql_ops_log` (`channel = 'finpay_india'`).
- **DBeaver 26.3.0:** Displays new transactions immediately in `01_FinPay_Live_Monitor.sql` (5s auto-refresh). Source scripts live in `database/dbeaver/`; `restore_dbeaver_layout.ps1` / `open_all.ps1` deploy them into the DBeaver workspace.
- **Power BI Desktop (`powerbi/FinPay_Dashboard.pbip`):** 5-page Dark Navy 16:9 (`1280×720`) dashboard using **DirectQuery + 10-second Automatic Page Refresh (`PT10S`)** so DBeaver shows the SQL operation first and Power BI updates ~10 seconds later. Pages: Overview, Transactions Analytics, Merchant & Regional Analytics, Payment Risk & Failure Analysis, Database Ops.

## 2. Import Mode vs DirectQuery Trade-Offs
| Feature | Import Mode | DirectQuery (Used in FinPay) |
|---|---|---|
| **Data Freshness** | Static until manual/scheduled refresh | Live SQL Server queries + **10s Automatic Page Refresh (`PT10S`)** |
| **Performance** | Ultra-fast in-memory VertiPaq | Depends on SQL Server indexes (`IX_india_payments_created_at`, `IX_india_payments_status`) |
| **Best Use Case** | Large historical batch analytics | Real-time payment monitoring & classroom/HOD live demos |

## 3. Classroom Demo & Viva Script (8 Steps)
1. Open **Simulator** (`http://127.0.0.1:8600/`) → click **Load Rahul Demo** (`IN-DEMO-001`, ₹2,500, UPI, Reliance Retail, Razorpay, Karnataka).
2. Click **1. Create Payment (`PENDING`)** → `india.usp_create_payment` inserts `PENDING` row & logs `INSERT` in `dbo.sql_ops_log`.
3. Show `IN-DEMO-001` (`PENDING`) immediately in **DBeaver** (`01_FinPay_Live_Monitor.sql`).
4. Click **Success** in the Simulator (or run `database/dbeaver/03_FinPay_Classroom_Demo_Rahul.sql` Step 4) → updates `PENDING → SUCCESS` & logs `UPDATE`.
5. Wait **~10 seconds** → **Power BI Desktop** automatically refreshes via DirectQuery (`PT10S`), updating **Total Transactions**, **Total Payment Volume (₹)**, **Approval Rate**, and **Database Operations Monitor**.
6. Advance the payment from `SUCCESS → SETTLED` by running `database/dbeaver/03_FinPay_Classroom_Demo_Rahul.sql` Step 5, then show `net_settlement_inr` (amount − fee) in the result grid.
7. Run `database/dbeaver/02_FinPay_CRUD_and_Execution_Plans.sql` (or `database/06_crud_and_analytics_demo.sql`) to demonstrate the mandatory DBMS operations — SELECT, INSERT, UPDATE, DELETE, JOIN + GROUP BY + HAVING, subquery, CTE — then highlight a query and press **Ctrl+Shift+E** to show the execution plan (`SET STATISTICS IO ON`).
8. Open **Power BI → Database Ops** page and `01_FinPay_Live_Monitor.sql` section 6 to show the `finpay_india` audit trail in `dbo.sql_ops_log`, then close with the Import vs DirectQuery trade-off (§2).

## 4. First-Time Database Setup
1. Ensure Docker Desktop is running and the SQL Server container `fintech-ops-mssql` is healthy (database `FinTechOpsDB`, `localhost,1433`).
2. Copy `.env.example` → `.env` and set `MSSQL_SA_PASSWORD` / `SQL_*` values.
3. Apply the schema, seed, views and procedures in order:
   ```powershell
   .venv\Scripts\python.exe scripts\init_database.py          # 01–05 + 09 (idempotent)
   .venv\Scripts\python.exe scripts\init_database.py --all    # also 06, 07, 08 demo/monitor scripts
   ```
4. Deploy the DBeaver tabs & ERD (copied from `database/dbeaver/` and `database/FinPay_India_Schema.erd`) with `restore_dbeaver_layout.ps1` or just run `open_all.ps1`.

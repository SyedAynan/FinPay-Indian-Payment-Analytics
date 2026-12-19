"""SQL Server connection helper for FinPay – Indian Digital Payment Monitoring."""

from __future__ import annotations

import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

PREFERRED_DRIVERS = (
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "SQL Server Native Client 11.0",
    "SQL Server",
)


def pick_odbc_driver() -> str:
    installed = set(pyodbc.drivers())
    for d in PREFERRED_DRIVERS:
        if d in installed:
            return d
    if installed:
        return sorted(installed)[0]
    raise RuntimeError("No SQL Server ODBC driver installed.")


def get_connection(timeout: int = 8, autocommit: bool = False) -> pyodbc.Connection:
    driver = pick_odbc_driver()
    host = os.getenv("SQL_HOST", "127.0.0.1,1433")
    db = os.getenv("SQL_DATABASE", "FinTechOpsDB")
    user = os.getenv("SQL_USER", "sa")
    pwd = os.getenv("MSSQL_SA_PASSWORD")
    if not pwd:
        raise RuntimeError(
            "MSSQL_SA_PASSWORD is not set. Copy .env.example to .env and set MSSQL_SA_PASSWORD."
        )
    trust = os.getenv("SQL_TRUST_CERT", "yes")
    conn_str = (
        f"DRIVER={{{driver}}};SERVER={host};DATABASE={db};UID={user};PWD={pwd};"
        f"APP=FinPay-India-API;TrustServerCertificate={trust};"
    )
    if "ODBC Driver 18" in driver or "ODBC Driver 17" in driver:
        conn_str += "Encrypt=yes;"
    return pyodbc.connect(conn_str, timeout=timeout, autocommit=autocommit)

"""Shared pytest configuration.

Tests that need the live SQL Server (`requires_db`) or the running FastAPI backend on :8600
(`requires_live_api`) are skipped automatically when that dependency is unavailable, so the
pure static/unit tests can still run on any machine.
"""

from __future__ import annotations

from contextlib import closing

import pytest

LIVE_BASE_URL = "http://127.0.0.1:8600"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "requires_db: needs a reachable FinTechOpsDB SQL Server")
    config.addinivalue_line("markers", "requires_live_api: needs the FastAPI backend running on :8600")


def _db_available() -> bool:
    try:
        from backend.database import get_connection

        with closing(get_connection(timeout=3, autocommit=True)) as conn:
            conn.cursor().execute("SELECT 1").fetchone()
        return True
    except Exception:
        return False


def _live_api_available() -> bool:
    try:
        import httpx

        res = httpx.get(f"{LIVE_BASE_URL}/api/health", timeout=3.0)
        return res.status_code == 200
    except Exception:
        return False


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    db_ok: bool | None = None
    api_ok: bool | None = None
    for item in items:
        if item.get_closest_marker("requires_db"):
            if db_ok is None:
                db_ok = _db_available()
            if not db_ok:
                item.add_marker(pytest.mark.skip(reason="SQL Server FinTechOpsDB is not reachable"))
                continue
        if item.get_closest_marker("requires_live_api"):
            if api_ok is None:
                api_ok = _live_api_available()
            if not api_ok:
                item.add_marker(pytest.mark.skip(reason=f"FinPay API is not running at {LIVE_BASE_URL}"))

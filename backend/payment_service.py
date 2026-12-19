"""Parameterized T-SQL service layer for FinPay India payments."""

from __future__ import annotations

import uuid
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from backend.database import get_connection

VALID_STATUSES = frozenset({"PENDING", "SUCCESS", "FAILED", "SETTLED"})


def _json_safe(val: Any) -> Any:
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    return val


def _row_to_dict(cur, row) -> dict[str, Any]:
    cols = [d[0] for d in cur.description]
    return {c: _json_safe(v) for c, v in zip(cols, row)}


def _rows_to_dicts(cur) -> list[dict[str, Any]]:
    cols = [d[0] for d in cur.description]
    return [{c: _json_safe(v) for c, v in zip(cols, r)} for r in cur.fetchall()]


def _default_risk_score(
    amount_inr: float,
    auto_confirm: bool,
    final_status: str,
    is_blocked: bool,
) -> int:
    if is_blocked:
        return 90
    if auto_confirm and final_status == "FAILED":
        return 75
    if amount_inr >= 25000:
        return 35
    return 15


def create_payment(
    customer_name: str,
    customer_email: str,
    merchant_id: int,
    gateway_id: int,
    method_id: int,
    region_id: int,
    amount_inr: float,
    payment_ref: str | None = None,
    auto_confirm: bool = True,
    final_status: str = "SUCCESS",
    risk_score: int | None = None,
    failure_reason: str | None = None,
    is_blocked: bool = False,
) -> dict[str, Any]:
    ref = (payment_ref or "").strip() or f"IN-{uuid.uuid4().hex[:8].upper()}"
    target_status = final_status.strip().upper()
    if target_status not in VALID_STATUSES:
        raise ValueError(f"Invalid final_status '{final_status}'.")
    if risk_score is not None and not (0 <= risk_score <= 100):
        raise ValueError("risk_score must be between 0 and 100.")
    if is_blocked and auto_confirm and target_status in ("SUCCESS", "SETTLED"):
        raise ValueError("Blocked payment cannot be auto-confirmed to SUCCESS or SETTLED.")

    resolved_risk_score = (
        risk_score
        if risk_score is not None
        else _default_risk_score(amount_inr, auto_confirm, target_status, is_blocked)
    )
    resolved_failure_reason = failure_reason.strip() if isinstance(failure_reason, str) else failure_reason
    if resolved_failure_reason == "":
        resolved_failure_reason = None
    if auto_confirm and target_status == "FAILED" and resolved_failure_reason is None:
        resolved_failure_reason = "Gateway Declined"

    with closing(get_connection(timeout=10, autocommit=False)) as conn:
        try:
            cur = conn.cursor()
            existing = cur.execute(
                "SELECT payment_ref FROM india.payments WHERE payment_ref = ?", (ref,)
            ).fetchone()
            if existing:
                raise ValueError(f"Duplicate payment_ref '{ref}' already exists.")

            cur.execute(
                """
                EXEC india.usp_create_payment
                    @payment_ref = ?, @customer_name = ?, @customer_email = ?,
                    @merchant_id = ?, @gateway_id = ?, @method_id = ?, @region_id = ?, @amount_inr = ?,
                    @risk_score = ?, @failure_reason = ?, @is_blocked = ?
                """,
                (
                    ref,
                    customer_name,
                    customer_email,
                    merchant_id,
                    gateway_id,
                    method_id,
                    region_id,
                    amount_inr,
                    resolved_risk_score,
                    resolved_failure_reason,
                    int(is_blocked),
                ),
            )
            row = cur.fetchone()
            result = _row_to_dict(cur, row)

            if auto_confirm and target_status != "PENDING":
                cur.execute(
                    """
                    EXEC india.usp_update_payment_status
                        @payment_ref = ?, @new_status = ?, @failure_reason = ?, @is_blocked = ?, @risk_score = ?
                    """,
                    (ref, target_status, resolved_failure_reason, int(is_blocked), resolved_risk_score),
                )
                row = cur.fetchone()
                result = _row_to_dict(cur, row)

            conn.commit()
            return result
        except Exception as exc:
            conn.rollback()
            msg = str(exc)
            if "UQ_india_payment_ref" in msg or "(2627)" in msg or "(2601)" in msg or "(50002)" in msg:
                raise ValueError(f"Duplicate payment_ref '{ref}' already exists.") from exc
            raise


def list_payments(
    limit: int = 25,
    status: str | None = None,
    days: int | None = None,
    blocked_only: bool = False,
) -> dict[str, Any]:
    safe_limit = max(1, min(int(limit), 200))
    conditions: list[str] = []
    params: list[Any] = []

    if status is not None:
        norm_status = status.strip().upper()
        if norm_status:
            if norm_status not in VALID_STATUSES:
                raise ValueError(f"Invalid status filter '{status}'.")
            conditions.append("status = ?")
            params.append(norm_status)

    if days is not None:
        if days < 0:
            raise ValueError("days filter must be >= 0.")
        conditions.append("days_ago <= ?")
        params.append(int(days))

    if blocked_only:
        conditions.append("is_blocked = 1")

    where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"SELECT TOP ({safe_limit}) * FROM india.vw_payment_details{where_sql} ORDER BY payment_id DESC"

    with closing(get_connection(timeout=8, autocommit=True)) as conn:
        cur = conn.cursor()
        cur.execute(query, tuple(params))
        payments = _rows_to_dicts(cur)
        kpi_row = cur.execute("SELECT * FROM india.vw_payment_kpis").fetchone()
        kpis = _row_to_dict(cur, kpi_row) if kpi_row else {}
    return {"kpis": kpis, "payments": payments}


def get_payment_by_ref(payment_ref: str) -> dict[str, Any] | None:
    ref = payment_ref.strip()
    if not ref:
        return None
    with closing(get_connection(timeout=8, autocommit=True)) as conn:
        cur = conn.cursor()
        row = cur.execute(
            "SELECT * FROM india.vw_payment_details WHERE payment_ref = ?", (ref,)
        ).fetchone()
        return _row_to_dict(cur, row) if row else None


def update_payment_status(
    payment_ref: str,
    new_status: str,
    failure_reason: str | None = None,
    is_blocked: bool | None = None,
    risk_score: int | None = None,
) -> dict[str, Any]:
    ref = payment_ref.strip()
    target_status = new_status.strip().upper()
    if target_status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'.")
    if risk_score is not None and not (0 <= risk_score <= 100):
        raise ValueError("risk_score must be between 0 and 100.")
    if not ref:
        raise KeyError(f"Payment '{payment_ref}' not found.")

    resolved_failure_reason = failure_reason.strip() if isinstance(failure_reason, str) else failure_reason
    if resolved_failure_reason == "":
        resolved_failure_reason = None

    with closing(get_connection(timeout=8, autocommit=False)) as conn:
        try:
            cur = conn.cursor()
            existing = cur.execute(
                "SELECT status, is_blocked FROM india.payments WHERE payment_ref = ?", (ref,)
            ).fetchone()
            if not existing:
                raise KeyError(f"Payment '{ref}' not found.")

            current_status = str(existing[0]).upper()
            currently_blocked = bool(existing[1])

            if current_status == "FAILED" and target_status == "SETTLED":
                raise ValueError(
                    "Cannot transition directly from FAILED to SETTLED; payment must transition to SUCCESS first."
                )

            effective_blocked = currently_blocked if is_blocked is None else bool(is_blocked)
            if target_status in ("SUCCESS", "SETTLED") and effective_blocked:
                raise ValueError(
                    "Blocked payment cannot transition to SUCCESS or SETTLED unless is_blocked=False is explicitly passed."
                )

            cur.execute(
                """
                EXEC india.usp_update_payment_status
                    @payment_ref = ?, @new_status = ?, @failure_reason = ?, @is_blocked = ?, @risk_score = ?
                """,
                (
                    ref,
                    target_status,
                    resolved_failure_reason,
                    None if is_blocked is None else int(is_blocked),
                    risk_score,
                ),
            )
            row = cur.fetchone()
            if not row:
                raise KeyError(f"Payment '{ref}' not found.")
            res = _row_to_dict(cur, row)
            conn.commit()
            return res
        except Exception as exc:
            conn.rollback()
            msg = str(exc)
            if "UQ_india_payment_ref" in msg or "(2627)" in msg or "(2601)" in msg or "(50002)" in msg:
                raise ValueError(f"Duplicate payment_ref '{ref}' already exists.") from exc
            raise


def check_health() -> dict[str, Any]:
    with closing(get_connection(timeout=5, autocommit=True)) as conn:
        cur = conn.cursor()
        db_row = cur.execute("SELECT DB_NAME() AS db_name").fetchone()
        db_name = str(db_row[0]) if db_row and db_row[0] else "FinTechOpsDB"
        kpi_row = cur.execute("SELECT * FROM india.vw_payment_kpis").fetchone()
        kpis = _row_to_dict(cur, kpi_row) if kpi_row else {}
        ops_row = cur.execute("SELECT * FROM india.vw_db_ops_monitor").fetchone()
        ops = _row_to_dict(cur, ops_row) if ops_row else {}
    return {
        "status": "ok",
        "database": db_name,
        "schema": "india",
        "kpis": kpis,
        "ops": ops,
    }


def list_ops_logs(limit: int = 25) -> dict[str, Any]:
    safe_limit = max(1, min(int(limit), 200))
    with closing(get_connection(timeout=8, autocommit=True)) as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT TOP ({safe_limit})
                op_id, executed_ts, op_type, target_object, rows_affected,
                duration_ms, logical_reads, channel, sql_snippet
            FROM dbo.sql_ops_log
            WHERE channel = N'finpay_india'
            ORDER BY op_id DESC
            """
        )
        rows = _rows_to_dicts(cur)
    return {"channel": "finpay_india", "count": len(rows), "ops": rows}

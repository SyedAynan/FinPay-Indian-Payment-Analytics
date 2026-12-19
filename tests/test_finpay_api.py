"""Black-box API and live port 8600 integration tests for FinPay Indian Digital Payment API."""

from __future__ import annotations

import uuid
from contextlib import closing
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection
from backend.main import app

LIVE_BASE_URL = "http://127.0.0.1:8600"


def _cleanup_test_payment(payment_ref: str) -> None:
    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM india.payments WHERE payment_ref = ?", (payment_ref,))


def test_simulator_page_served() -> None:
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    assert "FinPay" in res.text


def test_duplicate_ref_returns_409() -> None:
    with patch("backend.payment_service.create_payment", side_effect=ValueError("Duplicate payment_ref")):
        client = TestClient(app)
        res = client.post(
            "/api/payments",
            json={
                "customer_name": "Rahul Sharma",
                "customer_email": "rahul@demo.in",
                "merchant_id": 1,
                "gateway_id": 1,
                "method_id": 1,
                "region_id": 1,
                "amount_inr": 2500.0,
                "payment_ref": "IN-DEMO-001",
            },
        )
    assert res.status_code == 409


def test_patch_unexpected_db_error_returns_500_not_404() -> None:
    with patch("backend.payment_service.update_payment_status", side_effect=RuntimeError("Simulated DB failure")):
        client = TestClient(app)
        res = client.patch("/api/payments/IN-TEST-ERR/status", json={"status": "SUCCESS"})
    assert res.status_code == 500


def test_patch_missing_ref_returns_404() -> None:
    with patch("backend.payment_service.update_payment_status", side_effect=KeyError("Not found")):
        client = TestClient(app)
        res = client.patch("/api/payments/IN-TEST-MISSING/status", json={"status": "SUCCESS"})
    assert res.status_code == 404


@pytest.mark.requires_live_api
def test_live_api_health_ops_and_payment_filters() -> None:
    with httpx.Client(base_url=LIVE_BASE_URL, timeout=10.0) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        hdata = health.json()
        assert hdata["status"] == "ok"
        assert hdata["database"] == "FinTechOpsDB"
        assert hdata["schema"] == "india"
        assert "kpis" in hdata and "ops" in hdata

        ops = client.get("/api/ops?limit=10")
        assert ops.status_code == 200
        odata = ops.json()
        assert odata["channel"] == "finpay_india"
        assert odata["count"] >= 1
        assert all(item["channel"] == "finpay_india" for item in odata["ops"])

        all_res = client.get("/api/payments?limit=25")
        assert all_res.status_code == 200
        assert "kpis" in all_res.json() and "payments" in all_res.json()

        failed_res = client.get("/api/payments?status=FAILED&days=90")
        assert failed_res.status_code == 200
        assert all(p["status"] == "FAILED" for p in failed_res.json()["payments"])

        blocked_res = client.get("/api/payments?blocked_only=true")
        assert blocked_res.status_code == 200
        assert all(bool(p["is_blocked"]) is True for p in blocked_res.json()["payments"])

        bad_status = client.get("/api/payments?status=INVALID_STATUS")
        assert bad_status.status_code == 422


@pytest.mark.requires_live_api
def test_live_api_end_to_end_lifecycle_settled_and_risk_guards() -> None:
    ref = f"IN-TEST-{uuid.uuid4().hex[:8].upper()}"
    ref_ws: str | None = None
    ref_blocked_failed = f"IN-TEST-{uuid.uuid4().hex[:8].upper()}"

    try:
        with httpx.Client(base_url=LIVE_BASE_URL, timeout=10.0) as client:
            # 1. Create PENDING payment with explicit risk_score/failure_reason/is_blocked
            create_res = client.post(
                "/api/payments",
                json={
                    "customer_name": "Ananya Iyer",
                    "customer_email": "ananya@demo.in",
                    "merchant_id": 2,
                    "gateway_id": 1,
                    "method_id": 1,
                    "region_id": 1,
                    "amount_inr": 4200.50,
                    "payment_ref": ref,
                    "auto_confirm": False,
                    "final_status": "PENDING",
                    "risk_score": 28,
                    "failure_reason": None,
                    "is_blocked": False,
                },
            )
            assert create_res.status_code == 200, create_res.text
            created = create_res.json()
            assert created["payment_ref"] == ref
            assert created["status"] == "PENDING"
            assert created["risk_score"] == 28
            assert bool(created["is_blocked"]) is False

            # Duplicate payment_ref -> 409
            dup_res = client.post(
                "/api/payments",
                json={
                    "customer_name": "Ananya Iyer",
                    "customer_email": "ananya@demo.in",
                    "merchant_id": 2,
                    "gateway_id": 1,
                    "method_id": 1,
                    "region_id": 1,
                    "amount_inr": 4200.50,
                    "payment_ref": ref,
                    "auto_confirm": False,
                    "final_status": "PENDING",
                },
            )
            assert dup_res.status_code == 409

            # Whitespace payment_ref normalization -> generated IN-... ref
            ws_res = client.post(
                "/api/payments",
                json={
                    "customer_name": "Vikram Rao",
                    "customer_email": "vikram@demo.in",
                    "merchant_id": 1,
                    "gateway_id": 2,
                    "method_id": 2,
                    "region_id": 2,
                    "amount_inr": 1500.0,
                    "payment_ref": "   ",
                    "auto_confirm": True,
                    "final_status": "SUCCESS",
                },
            )
            assert ws_res.status_code == 200, ws_res.text
            ref_ws = ws_res.json()["payment_ref"]
            assert ref_ws.startswith("IN-") and len(ref_ws) > 3

            # Blocked auto_confirm to SUCCESS or SETTLED -> 409
            for blocked_target in ("SUCCESS", "SETTLED"):
                blk_create = client.post(
                    "/api/payments",
                    json={
                        "customer_name": "Blocked User",
                        "customer_email": "blocked@demo.in",
                        "merchant_id": 1,
                        "gateway_id": 1,
                        "method_id": 1,
                        "region_id": 1,
                        "amount_inr": 9900.0,
                        "payment_ref": f"IN-TEST-BLK-{blocked_target}",
                        "auto_confirm": True,
                        "final_status": blocked_target,
                        "is_blocked": True,
                    },
                )
                assert blk_create.status_code == 409

            # 2. PENDING -> SUCCESS -> SETTLED
            to_success = client.patch(
                f"/api/payments/{ref}/status",
                json={"status": "SUCCESS", "risk_score": 14},
            )
            assert to_success.status_code == 200, to_success.text
            assert to_success.json()["status"] == "SUCCESS"
            assert to_success.json()["risk_score"] == 14

            to_settled = client.patch(
                f"/api/payments/{ref}/status",
                json={"status": "SETTLED"},
            )
            assert to_settled.status_code == 200, to_settled.text
            assert to_settled.json()["status"] == "SETTLED"

            # Verify persistence in india.payments and dbo.sql_ops_log
            get_res = client.get(f"/api/payments/{ref}")
            assert get_res.status_code == 200
            assert get_res.json()["status"] == "SETTLED"
            assert get_res.json()["risk_score"] == 14

            with closing(get_connection(timeout=10, autocommit=True)) as conn:
                cur = conn.cursor()
                db_row = cur.execute(
                    "SELECT status, risk_score, is_blocked FROM india.payments WHERE payment_ref = ?",
                    (ref,),
                ).fetchone()
                assert db_row is not None
                assert str(db_row[0]) == "SETTLED"
                assert int(db_row[1]) == 14
                assert bool(db_row[2]) is False

                ops_count = int(
                    cur.execute(
                        "SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel = N'finpay_india' AND sql_snippet LIKE ?",
                        (f"%{ref}%",),
                    ).fetchone()[0]
                )
                assert ops_count >= 3, f"Expected INSERT + 2 UPDATEs in dbo.sql_ops_log for {ref}, found {ops_count}"

            # 3. Blocked FAILED payment guards & explicit unblock
            blk_failed_res = client.post(
                "/api/payments",
                json={
                    "customer_name": "Risk Check User",
                    "customer_email": "risk@demo.in",
                    "merchant_id": 3,
                    "gateway_id": 3,
                    "method_id": 3,
                    "region_id": 3,
                    "amount_inr": 31000.0,
                    "payment_ref": ref_blocked_failed,
                    "auto_confirm": True,
                    "final_status": "FAILED",
                    "risk_score": 88,
                    "failure_reason": "Fraud Rule Triggered",
                    "is_blocked": True,
                },
            )
            assert blk_failed_res.status_code == 200, blk_failed_res.text
            assert blk_failed_res.json()["status"] == "FAILED"
            assert bool(blk_failed_res.json()["is_blocked"]) is True

            # FAILED -> SETTLED rejected with 409
            failed_to_settled = client.patch(
                f"/api/payments/{ref_blocked_failed}/status",
                json={"status": "SETTLED", "is_blocked": False},
            )
            assert failed_to_settled.status_code == 409

            # Blocked FAILED -> SUCCESS rejected with 409 when not explicitly unblocked
            blocked_to_success = client.patch(
                f"/api/payments/{ref_blocked_failed}/status",
                json={"status": "SUCCESS"},
            )
            assert blocked_to_success.status_code == 409

            # Explicit unblock is_blocked=False allows FAILED -> SUCCESS -> 200 and clears failure_reason
            unblocked_success = client.patch(
                f"/api/payments/{ref_blocked_failed}/status",
                json={"status": "SUCCESS", "is_blocked": False, "risk_score": 25},
            )
            assert unblocked_success.status_code == 200, unblocked_success.text
            unblocked_data = unblocked_success.json()
            assert unblocked_data["status"] == "SUCCESS"
            assert bool(unblocked_data["is_blocked"]) is False
            assert unblocked_data["failure_reason"] is None
            assert unblocked_data["risk_score"] == 25

            # Missing ref -> 404 on live server
            missing_patch = client.patch(
                "/api/payments/IN-TEST-NO-SUCH-REF/status",
                json={"status": "SUCCESS"},
            )
            assert missing_patch.status_code == 404
    finally:
        _cleanup_test_payment(ref)
        _cleanup_test_payment(ref_blocked_failed)
        if ref_ws:
            _cleanup_test_payment(ref_ws)

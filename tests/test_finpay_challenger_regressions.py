"""Orthogonal Gate 2 challenger regression tests for FinPay India stack."""

from __future__ import annotations

import concurrent.futures
import json
import urllib.parse
import uuid
from contextlib import closing
from pathlib import Path

import httpx
import pyodbc
import pytest

from backend.database import get_connection

LIVE_BASE_URL = "http://127.0.0.1:8600"
ROOT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT_DIR / "powerbi" / "FinPay_Dashboard.Report"


def _cleanup_refs(refs: list[str]) -> None:
    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()
        for ref in refs:
            cur.execute("DELETE FROM india.payments WHERE payment_ref = ?", (ref,))


@pytest.mark.requires_live_api
def test_live_api_boundary_inputs_sqli_literal_and_transitions() -> None:
    created_refs: list[str] = []
    try:
        with httpx.Client(base_url=LIVE_BASE_URL, timeout=15.0) as client:
            # risk_score = 0 and 100 boundaries
            for score in (0, 100):
                ref = f"IN-CHALL-RS{score}-{uuid.uuid4().hex[:6].upper()}"
                created_refs.append(ref)
                res = client.post(
                    "/api/payments",
                    json={
                        "customer_name": "Boundary User",
                        "customer_email": "boundary@demo.in",
                        "merchant_id": 1,
                        "gateway_id": 1,
                        "method_id": 1,
                        "region_id": 1,
                        "amount_inr": 100.0,
                        "payment_ref": ref,
                        "risk_score": score,
                    },
                )
                assert res.status_code == 200, res.text
                assert res.json()["risk_score"] == score

            # Out-of-range risk_score and amount_inr = 0 -> 422
            for bad_payload in (
                {"risk_score": -1, "amount_inr": 100.0},
                {"risk_score": 101, "amount_inr": 100.0},
                {"risk_score": 10, "amount_inr": 0},
            ):
                res = client.post(
                    "/api/payments",
                    json={
                        "customer_name": "Invalid User",
                        "customer_email": "invalid@demo.in",
                        "merchant_id": 1,
                        "gateway_id": 1,
                        "method_id": 1,
                        "region_id": 1,
                        "payment_ref": f"IN-CHALL-BAD-{uuid.uuid4().hex[:6].upper()}",
                        **bad_payload,
                    },
                )
                assert res.status_code == 422, f"Expected 422 for {bad_payload}, got {res.status_code}"

            # SQLi-like payment_ref is stored and queried literally via parameterized SQL
            sqli_ref = f"IN-CHALL-{uuid.uuid4().hex[:6]}' OR 1=1--"
            created_refs.append(sqli_ref)
            sqli_post = client.post(
                "/api/payments",
                json={
                    "customer_name": "SQLi Probe",
                    "customer_email": "sqli@demo.in",
                    "merchant_id": 1,
                    "gateway_id": 1,
                    "method_id": 1,
                    "region_id": 1,
                    "amount_inr": 333.0,
                    "payment_ref": sqli_ref,
                    "auto_confirm": False,
                    "final_status": "PENDING",
                },
            )
            assert sqli_post.status_code == 200, sqli_post.text
            assert sqli_post.json()["payment_ref"] == sqli_ref
            enc = urllib.parse.quote(sqli_ref, safe="")
            sqli_get = client.get(f"/api/payments/{enc}")
            assert sqli_get.status_code == 200
            assert sqli_get.json()["payment_ref"] == sqli_ref

            # Blocked PENDING -> SETTLED -> 409
            blk_pend = f"IN-CHALL-BP-{uuid.uuid4().hex[:6].upper()}"
            created_refs.append(blk_pend)
            assert (
                client.post(
                    "/api/payments",
                    json={
                        "customer_name": "Blocked Pend",
                        "customer_email": "bp@demo.in",
                        "merchant_id": 1,
                        "gateway_id": 1,
                        "method_id": 1,
                        "region_id": 1,
                        "amount_inr": 5000.0,
                        "payment_ref": blk_pend,
                        "auto_confirm": False,
                        "final_status": "PENDING",
                        "is_blocked": True,
                    },
                ).status_code
                == 200
            )
            assert client.patch(f"/api/payments/{blk_pend}/status", json={"status": "SETTLED"}).status_code == 409
    finally:
        _cleanup_refs(created_refs)


@pytest.mark.requires_live_api
def test_live_api_concurrent_duplicate_payment_ref_returns_409_not_500() -> None:
    """Concurrent POST /api/payments with identical payment_ref must return 1x 200 and Nx 409 (never 500)."""
    race_ref = f"IN-CHALL-RACE-{uuid.uuid4().hex[:8].upper()}"

    def _submit(_idx: int) -> tuple[int, str]:
        with httpx.Client(base_url=LIVE_BASE_URL, timeout=15.0) as client:
            res = client.post(
                "/api/payments",
                json={
                    "customer_name": "Concurrent User",
                    "customer_email": "conc@demo.in",
                    "merchant_id": 1,
                    "gateway_id": 1,
                    "method_id": 1,
                    "region_id": 1,
                    "amount_inr": 500.0,
                    "payment_ref": race_ref,
                },
            )
            return res.status_code, res.text

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(_submit, range(6)))
        codes = [c for c, _ in results]
        assert codes.count(200) == 1, f"Expected exactly 1x 200, got {codes}: {results}"
        assert all(c == 409 for c in codes if c != 200), (
            f"Expected all losing concurrent duplicate requests to return 409, got {codes}: {results}"
        )
    finally:
        _cleanup_refs([race_ref])


@pytest.mark.requires_db
def test_stored_procedure_error_codes_in_rolled_back_txns() -> None:
    with closing(get_connection(timeout=10, autocommit=False)) as conn:
        cur = conn.cursor()
        existing_ref = str(cur.execute("SELECT TOP 1 payment_ref FROM india.payments").fetchone()[0])

        cases = [
            (
                "50001",
                "EXEC india.usp_create_payment @payment_ref=?, @customer_name=N'T', @customer_email=N't@t.in', "
                "@merchant_id=1, @gateway_id=1, @method_id=1, @region_id=1, @amount_inr=0",
                (f"IN-CHALL-SP1-{uuid.uuid4().hex[:6]}",),
            ),
            (
                "50002",
                "EXEC india.usp_create_payment @payment_ref=?, @customer_name=N'T', @customer_email=N't@t.in', "
                "@merchant_id=1, @gateway_id=1, @method_id=1, @region_id=1, @amount_inr=100",
                (existing_ref,),
            ),
            (
                "50004",
                "EXEC india.usp_create_payment @payment_ref=?, @customer_name=N'T', @customer_email=N't@t.in', "
                "@merchant_id=1, @gateway_id=1, @method_id=1, @region_id=1, @amount_inr=100, @risk_score=101",
                (f"IN-CHALL-SP4-{uuid.uuid4().hex[:6]}",),
            ),
            (
                "50003",
                "EXEC india.usp_update_payment_status @payment_ref=?, @new_status=N'SUCCESS'",
                ("IN-CHALL-NO-SUCH-REF",),
            ),
            (
                "50004",
                "EXEC india.usp_update_payment_status @payment_ref=?, @new_status=N'SUCCESS', @risk_score=-1",
                (existing_ref,),
            ),
        ]
        for expected_code, sql, params in cases:
            try:
                cur.execute(sql, params)
                raise AssertionError(f"Expected SQL error {expected_code}, but statement succeeded")
            except pyodbc.Error as exc:
                assert expected_code in str(exc), f"Expected {expected_code} in {exc}"
            finally:
                conn.rollback()


def test_pbir_structural_invariants_and_selector_bindings() -> None:
    pages_dir = REPORT_DIR / "definition" / "pages"
    pages_meta = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
    for pid in pages_meta["pageOrder"]:
        for vf in (pages_dir / pid / "visuals").glob("*/visual.json"):
            vj = json.loads(vf.read_text(encoding="utf-8"))
            vis = vj["visual"]
            qs = vis.get("query", {}).get("queryState", {})
            projected_refs = [
                pr.get("queryRef")
                for role_val in qs.values()
                for pr in role_val.get("projections", [])
            ]
            for container_name in ("objects", "visualContainerObjects"):
                for obj_key, defs in vis.get(container_name, {}).items():
                    assert isinstance(defs, list), f"{pid}/{vj['name']} {container_name}.{obj_key} must be list"
                    for item in defs:
                        assert "$id" not in item, f"{pid}/{vj['name']} legacy '$id' found"
                        assert "properties" in item, f"{pid}/{vj['name']} missing 'properties'"
                        sel = item.get("selector", {})
                        if "metadata" in sel:
                            assert sel["metadata"] in projected_refs, (
                                f"{pid}/{vj['name']} selector.metadata '{sel['metadata']}' not projected"
                            )


def test_build_finpay_pbip_is_deterministic_across_consecutive_runs() -> None:
    """Running build_finpay_pbip.py twice must produce byte-identical output across all powerbi/ files."""
    import hashlib
    import subprocess
    import sys

    powerbi_dir = ROOT_DIR / "powerbi"
    build_script = ROOT_DIR / "scripts" / "build_finpay_pbip.py"

    def _snap() -> dict[str, str]:
        return {
            str(p.relative_to(powerbi_dir)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(powerbi_dir.rglob("*"))
            if p.is_file()
        }

    r1 = subprocess.run([sys.executable, str(build_script)], cwd=str(ROOT_DIR), capture_output=True, text=True, check=False)
    assert r1.returncode == 0, r1.stderr or r1.stdout
    snap1 = _snap()

    r2 = subprocess.run([sys.executable, str(build_script)], cwd=str(ROOT_DIR), capture_output=True, text=True, check=False)
    assert r2.returncode == 0, r2.stderr or r2.stdout
    snap2 = _snap()

    assert not list(powerbi_dir.rglob("*.pbix")), "Unexpected .pbix artifacts in powerbi/"
    diff_files = sorted(k for k in set(snap1) | set(snap2) if snap1.get(k) != snap2.get(k))
    assert not diff_files, f"Non-deterministic build output across consecutive runs: {diff_files}"


def test_dax_rate_and_count_measures_preserve_blank_for_out_of_period_axis_filtering() -> None:
    """Rate and +0 count measures must return BLANK() when [Total Transactions] is BLANK so 7D/30D/90D filters chart axes."""
    import re

    measures_txt = (
        ROOT_DIR / "powerbi" / "FinPay_Dashboard.SemanticModel" / "definition" / "tables" / "_Measures.tmdl"
    ).read_text(encoding="utf-8")
    measures = {
        m.group(1): m.group(2).strip()
        for m in re.finditer(r"^\tmeasure\s+'([^']+)'\s*=\s*(.+)$", measures_txt, flags=re.MULTILINE)
    }

    for mname in ("Approval Rate", "Failure Rate", "Pending Rate", "Risky Transaction Rate", "UPI Share"):
        dax = measures[mname]
        assert "BLANK()" in dax and ("ISBLANK(" in dax or "> 0" in dax), (
            f"Measure '{mname}' must return BLANK() when denominator/period has no rows so category-axis charts "
            f"(e.g. p4r_m1 Failure Trend, KPI sparklines) exclude dates outside Selected Period Days; got: {dax}"
        )

    for mname in ("Risky Transactions", "Fraud Attempts Blocked"):
        dax = measures[mname]
        assert "BLANK()" in dax and ("ISBLANK(" in dax or "> 0" in dax), (
            f"Measure '{mname}' must not unconditionally append '+ 0' without gating on BLANK()/non-empty period "
            f"(otherwise p4r_k3_spark/p4r_k4_spark plot 0 for out-of-period dates); got: {dax}"
        )


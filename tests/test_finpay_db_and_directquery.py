"""Black-box acceptance tests for FinTechOpsDB integrity, DBeaver readiness, ERD alignment, and DirectQuery SQL parity."""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path

import pytest

from backend.database import get_connection

ROOT_DIR = Path(__file__).resolve().parent.parent
# DBeaver demo tabs are versioned in database/dbeaver/ and deployed into the DBeaver workspace on demand.
DBEAVER_SCRIPTS_DIR = ROOT_DIR / "database" / "dbeaver"
REPO_ERD_PATH = ROOT_DIR / "database" / "FinPay_India_Schema.erd"
DBEAVER_WORKSPACE_ERD_PATH = (
    Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    / "DBeaverData"
    / "workspace6"
    / "General"
    / "Diagrams"
    / "FinPay_India_Schema.erd"
)

pytestmark = pytest.mark.requires_db

IMMUTABLE_DBO_COUNTS: dict[str, int] = {
    "dbo.payments": 10036,
    "dbo.payment_ledger_cdc": 10075,
    "dbo.payments_unindexed_audit": 5000,
    "dbo.fraud_and_sla_alerts": 2943,
    "dbo.settlement_batches": 1708,
    "dbo.sql_telemetry_snapshots": 25,
    "dbo.dim_merchants": 6,
    "dbo.dim_regions": 5,
    "dbo.dim_gateways": 4,
    "dbo.dim_payment_methods": 4,
    "dbo.sql_dmv_prev_counters": 1,
}

BASELINE_INDIA_DIM_COUNTS: dict[str, int] = {
    "india.dim_date": 730,
    "india.dim_gateways": 4,
    "india.dim_merchants": 5,
    "india.dim_payment_methods": 5,
    "india.dim_regions": 8,
}


def _split_tsql_batches(sql_text: str) -> list[str]:
    batches = re.split(r"^\s*GO\s*(?:--.*)?$", sql_text, flags=re.IGNORECASE | re.MULTILINE)
    return [b.strip() for b in batches if b.strip()]


def test_immutable_dbo_usd_tables_and_ops_log_integrity() -> None:
    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()

        # Verify partition row counts and exact COUNT(*) for all immutable dbo.* USD tables
        rows = cur.execute(
            """
            SELECT
                s.name + N'.' + t.name AS fq_name,
                SUM(p.rows) AS row_count
            FROM sys.tables t
            JOIN sys.schemas s ON s.schema_id = t.schema_id
            JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
            WHERE s.name = N'dbo'
            GROUP BY s.name, t.name
            """
        ).fetchall()
        partition_counts = {str(r[0]): int(r[1]) for r in rows}

        for fq_table, expected_count in IMMUTABLE_DBO_COUNTS.items():
            assert fq_table in partition_counts, f"Missing expected table {fq_table}"
            assert partition_counts[fq_table] == expected_count, (
                f"{fq_table} partition row count {partition_counts[fq_table]} != {expected_count}"
            )
            exact_count = int(cur.execute(f"SELECT COUNT(*) FROM {fq_table}").fetchone()[0])
            assert exact_count == expected_count, (
                f"{fq_table} COUNT(*) {exact_count} != {expected_count}"
            )

        # Verify dbo.sql_ops_log preserves >= 89 non-finpay_india rows and logs finpay_india ops
        non_india_ops = int(
            cur.execute(
                "SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel <> N'finpay_india' OR channel IS NULL"
            ).fetchone()[0]
        )
        assert non_india_ops >= 89, f"Expected >= 89 non-finpay_india ops rows, found {non_india_ops}"

        india_ops = int(
            cur.execute(
                "SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel = N'finpay_india'"
            ).fetchone()[0]
        )
        assert india_ops >= 1, "Expected at least 1 finpay_india op in dbo.sql_ops_log"


def test_india_schema_columns_constraints_and_baseline_data_quality() -> None:
    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()

        for fq_table, expected_count in BASELINE_INDIA_DIM_COUNTS.items():
            cnt = int(cur.execute(f"SELECT COUNT(*) FROM {fq_table}").fetchone()[0])
            assert cnt == expected_count, f"{fq_table} row count {cnt} != {expected_count}"

        cols = {
            str(r[0])
            for r in cur.execute(
                """
                SELECT c.name
                FROM sys.columns c
                WHERE c.object_id = OBJECT_ID(N'india.payments')
                """
            ).fetchall()
        }
        for required_col in ("risk_score", "failure_reason", "is_blocked"):
            assert required_col in cols, f"india.payments missing column '{required_col}'"

        ck_names = {
            str(r[0])
            for r in cur.execute(
                """
                SELECT name
                FROM sys.check_constraints
                WHERE parent_object_id = OBJECT_ID(N'india.payments')
                """
            ).fetchall()
        }
        assert "CK_in_pay_risk_score" in ck_names, "india.payments missing CK_in_pay_risk_score check constraint"

        idx_names = {
            str(r[0])
            for r in cur.execute(
                """
                SELECT name
                FROM sys.indexes
                WHERE object_id = OBJECT_ID(N'india.payments') AND name IS NOT NULL
                """
            ).fetchall()
        }
        assert "IX_india_payments_created_at" in idx_names
        assert "IX_india_payments_status" in idx_names

        null_failed_reasons = int(
            cur.execute(
                "SELECT COUNT(*) FROM india.payments WHERE status = N'FAILED' AND failure_reason IS NULL"
            ).fetchone()[0]
        )
        assert null_failed_reasons == 0, (
            f"Expected 0 NULL failure_reason on FAILED rows, found {null_failed_reasons}"
        )

        invalid_risk = int(
            cur.execute(
                "SELECT COUNT(*) FROM india.payments WHERE risk_score IS NOT NULL AND (risk_score < 0 OR risk_score > 100)"
            ).fetchone()[0]
        )
        assert invalid_risk == 0


@pytest.mark.parametrize(
    "script_name",
    [
        "01_FinPay_Live_Monitor.sql",
        "02_FinPay_CRUD_and_Execution_Plans.sql",
        "03_FinPay_Classroom_Demo_Rahul.sql",
    ],
)
def test_dbeaver_scripts_execute_cleanly(script_name: str) -> None:
    script_path = DBEAVER_SCRIPTS_DIR / script_name
    assert script_path.exists(), f"Missing DBeaver script: {script_path}"
    sql_text = script_path.read_text(encoding="utf-8")
    batches = _split_tsql_batches(sql_text)
    assert batches, f"No executable T-SQL batches found in {script_name}"

    # Execute inside an uncommitted transaction and roll back so baseline rows stay untouched
    with closing(get_connection(timeout=15, autocommit=False)) as conn:
        try:
            cur = conn.cursor()
            collected_sections: set[str] = set()
            for batch in batches:
                cur.execute(batch)
                while True:
                    if cur.description:
                        rows = cur.fetchall()
                        if script_name == "01_FinPay_Live_Monitor.sql":
                            assert len(rows) > 0, "01_FinPay_Live_Monitor.sql returned empty grid"
                            for r in rows:
                                collected_sections.add(str(r[0]))
                    if not cur.nextset():
                        break

            if script_name == "01_FinPay_Live_Monitor.sql":
                expected_sections = {
                    "1. FINPAY KPI",
                    "2. LIVE INR PAYMENTS",
                    "3. RISK & FAILURE SUMMARY",
                    "4. STATE ANALYTICS",
                    "5. METHOD MIX",
                    "6. SQL OPS LOG (finpay_india)",
                }
                assert expected_sections.issubset(collected_sections), (
                    f"Missing sections in 01_FinPay_Live_Monitor.sql output: {expected_sections - collected_sections}"
                )
        finally:
            conn.rollback()


def test_erd_alignment_with_live_india_schema() -> None:
    assert REPO_ERD_PATH.exists(), f"Missing repo ERD: {REPO_ERD_PATH}"

    repo_xml = REPO_ERD_PATH.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    if DBEAVER_WORKSPACE_ERD_PATH.exists():
        workspace_xml = DBEAVER_WORKSPACE_ERD_PATH.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
        assert workspace_xml == repo_xml, (
            f"DBeaver workspace ERD {DBEAVER_WORKSPACE_ERD_PATH} is out of sync with {REPO_ERD_PATH}"
        )

    root = ET.fromstring(repo_xml)
    entities_by_id: dict[str, tuple[str, str]] = {}
    for ent in root.findall(".//entity"):
        eid = ent.attrib["id"]
        fq = ent.attrib["fq-name"]  # e.g. FinTechOpsDB.india.payments
        parts = fq.split(".")
        assert len(parts) == 3 and parts[0] == "FinTechOpsDB", f"Unexpected ERD entity fq-name: {fq}"
        entities_by_id[eid] = (parts[1], parts[2])

    expected_entities = {
        ("india", "dim_merchants"),
        ("india", "dim_gateways"),
        ("india", "dim_payment_methods"),
        ("india", "dim_regions"),
        ("india", "payments"),
        ("india", "dim_date"),
        ("dbo", "sql_ops_log"),
    }
    assert expected_entities.issubset(set(entities_by_id.values()))

    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()

        # Verify every ERD entity exists as a live base table in FinTechOpsDB
        for schema_name, table_name in entities_by_id.values():
            exists = cur.execute(
                """
                SELECT COUNT(*)
                FROM sys.tables t
                JOIN sys.schemas s ON s.schema_id = t.schema_id
                WHERE s.name = ? AND t.name = ?
                """,
                (schema_name, table_name),
            ).fetchone()[0]
            assert exists == 1, f"ERD references missing live table {schema_name}.{table_name}"

        # Verify ERD FK relations match live sys.foreign_keys
        live_fks = {
            str(r[0]): (str(r[1]), str(r[2]), str(r[3]), str(r[4]))
            for r in cur.execute(
                """
                SELECT
                    fk.name,
                    cs.name AS child_schema,
                    ct.name AS child_table,
                    ps.name AS parent_schema,
                    pt.name AS parent_table
                FROM sys.foreign_keys fk
                JOIN sys.tables ct ON ct.object_id = fk.parent_object_id
                JOIN sys.schemas cs ON cs.schema_id = ct.schema_id
                JOIN sys.tables pt ON pt.object_id = fk.referenced_object_id
                JOIN sys.schemas ps ON ps.schema_id = pt.schema_id
                WHERE cs.name = N'india'
                """
            ).fetchall()
        }

        erd_relations = root.findall(".//relation")
        assert len(erd_relations) == 4
        for rel in erd_relations:
            fk_name = rel.attrib["name"]
            pk_ref = rel.attrib["pk-ref"]
            fk_ref = rel.attrib["fk-ref"]
            assert fk_name in live_fks, f"ERD relation '{fk_name}' not found in live sys.foreign_keys"
            child_schema, child_table, parent_schema, parent_table = live_fks[fk_name]
            assert entities_by_id[fk_ref] == (child_schema, child_table)
            assert entities_by_id[pk_ref] == (parent_schema, parent_table)


def test_directquery_semantic_model_tables_and_predicates_parity() -> None:
    with closing(get_connection(timeout=10, autocommit=True)) as conn:
        cur = conn.cursor()

        # 1. Semantic model tables/views all resolve cleanly
        cur.execute("SELECT TOP 5 * FROM india.vw_payment_details")
        vd_cols = {d[0] for d in cur.description}
        cur.fetchall()
        expected_vd_cols = {
            "payment_id",
            "payment_ref",
            "customer_name",
            "customer_email",
            "merchant_code",
            "merchant_name",
            "business_type",
            "gateway_name",
            "provider_type",
            "payment_method",
            "region_state",
            "zone_name",
            "amount_inr",
            "fee_inr",
            "net_settlement_inr",
            "status",
            "risk_score",
            "failure_reason",
            "is_blocked",
            "risk_band",
            "payment_date",
            "days_ago",
            "created_at",
            "updated_at",
        }
        assert expected_vd_cols.issubset(vd_cols), f"Missing vw_payment_details columns: {expected_vd_cols - vd_cols}"

        cur.execute("SELECT TOP 5 * FROM india.dim_date")
        dd_cols = {d[0] for d in cur.description}
        cur.fetchall()
        assert {"date_key", "full_date", "year_num", "month_num", "month_name", "quarter_num", "fy_label"}.issubset(dd_cols)

        ops_mon_row = cur.execute("SELECT * FROM india.vw_db_ops_monitor").fetchone()
        assert ops_mon_row is not None
        mon_cols = {d[0] for d in cur.description}
        assert {
            "india_insert_count",
            "india_update_count",
            "india_delete_count",
            "latest_payment_ref",
            "latest_amount_inr",
            "latest_status",
            "latest_sql_op",
            "latest_op_ts",
        }.issubset(mon_cols)

        period_rows = cur.execute(
            "SELECT period_label, days_back, sort_order FROM india.vw_period_options ORDER BY sort_order"
        ).fetchall()
        assert [(str(r[0]), int(r[1]), int(r[2])) for r in period_rows] == [
            ("7D", 7, 1),
            ("30D", 30, 2),
            ("90D", 90, 3),
        ]

        anchor_row = cur.execute("SELECT anchor_id FROM dbo.vw_measure_anchor").fetchone()
        assert anchor_row is not None

        # 2. DirectQuery predicate & relationship parity queries
        for days in (7, 30, 90):
            row = cur.execute(
                """
                SELECT
                    COUNT(*) AS total_txns,
                    ISNULL(SUM(amount_inr), 0) AS total_vol,
                    SUM(CASE WHEN status IN (N'SUCCESS', N'SETTLED') THEN 1 ELSE 0 END) AS ok_txns,
                    SUM(CASE WHEN status = N'FAILED' THEN 1 ELSE 0 END) AS failed_txns,
                    SUM(CASE WHEN risk_score >= 70 THEN 1 ELSE 0 END) AS risky_txns,
                    SUM(CASE WHEN is_blocked = 1 THEN 1 ELSE 0 END) AS blocked_txns
                FROM india.vw_payment_details
                WHERE days_ago <= ?
                """,
                (days,),
            ).fetchone()
            assert row is not None and int(row[0]) >= 0

            # Prior window predicate used by Month-over-Month Growth & Previous Period Failure Rate
            prior_row = cur.execute(
                """
                SELECT COUNT(*), ISNULL(SUM(amount_inr), 0)
                FROM india.vw_payment_details
                WHERE days_ago > ? AND days_ago <= ?
                """,
                (days, days * 2),
            ).fetchone()
            assert prior_row is not None

        # Relationship join parity (vw_payment_details.payment_date -> dim_date.full_date)
        joined_count = int(
            cur.execute(
                """
                SELECT COUNT(*)
                FROM india.vw_payment_details v
                JOIN india.dim_date d ON d.full_date = v.payment_date
                """
            ).fetchone()[0]
        )
        total_count = int(cur.execute("SELECT COUNT(*) FROM india.vw_payment_details").fetchone()[0])
        assert joined_count == total_count, (
            f"Date relationship mismatch: joined {joined_count} != total {total_count}"
        )

        # Page 5 table filter parity (sql_ops_log.channel = 'finpay_india')
        india_log_rows = cur.execute(
            """
            SELECT TOP 20 op_id, executed_ts, op_type, target_object, rows_affected, duration_ms, logical_reads, channel, sql_snippet
            FROM dbo.sql_ops_log
            WHERE channel = N'finpay_india'
            ORDER BY op_id DESC
            """
        ).fetchall()
        assert len(india_log_rows) >= 1
        assert all(str(r[7]) == "finpay_india" for r in india_log_rows)
        assert all(float(r[5]) >= 0 for r in india_log_rows), "Found negative duration_ms in finpay_india sql_ops_log"

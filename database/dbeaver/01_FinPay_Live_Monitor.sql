/* ============================================================================
   [01] FINPAY INDIA ALL-IN-ONE LIVE MONITOR (Single Result Grid for DBeaver)
   Press Ctrl+Enter and set Auto-refresh -> 5 seconds (Power BI refreshes in 10s)!
   ============================================================================ */

WITH
kpi AS (
    SELECT TOP 1
        1 AS ord,
        1 AS sub_ord,
        N'1. FINPAY KPI' AS section,
        CAST(total_transactions AS NVARCHAR(16)) + N' txns ('
            + CAST(settled_transactions AS NVARCHAR(10)) + N' settled)' AS item,
        N'₹' + FORMAT(total_volume_inr, 'N2') AS metric_1,
        CAST(approval_rate_pct AS NVARCHAR(10)) + N'% approved | Avg Risk '
            + CAST(avg_risk_score AS NVARCHAR(10)) AS metric_2,
        N'Success/Settled: ' + CAST(successful_transactions AS NVARCHAR(10))
            + N' | Failed: ' + CAST(failed_transactions AS NVARCHAR(10))
            + N' | Pending: ' + CAST(pending_transactions AS NVARCHAR(10))
            + N' | Risky(>=70): ' + CAST(risky_transactions AS NVARCHAR(10))
            + N' | Blocked: ' + CAST(blocked_transactions AS NVARCHAR(10))
            + N' | Net ₹' + FORMAT(net_settlement_inr, 'N2') AS details
    FROM india.vw_payment_kpis
),
txns AS (
    SELECT TOP 8
        2 AS ord,
        ROW_NUMBER() OVER (ORDER BY payment_id DESC) AS sub_ord,
        N'2. LIVE INR PAYMENTS' AS section,
        payment_ref + N' (' + customer_name + N')' AS item,
        N'₹' + FORMAT(amount_inr, 'N2') + N' ' + status AS metric_1,
        N'Risk ' + ISNULL(CAST(risk_score AS NVARCHAR(6)), N'-') + N' (' + risk_band + N')'
            + CASE WHEN is_blocked = 1 THEN N' [BLOCKED]' ELSE N'' END AS metric_2,
        payment_method + N' / ' + region_state + N' | ' + merchant_name + N' | ' + gateway_name
            + CASE WHEN failure_reason IS NOT NULL THEN N' | Reason: ' + failure_reason ELSE N'' END AS details
    FROM india.vw_payment_details
    ORDER BY payment_id DESC
),
risk_summary AS (
    SELECT
        3 AS ord,
        ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, risk_band) AS sub_ord,
        N'3. RISK & FAILURE SUMMARY' AS section,
        N'Risk Band: ' + risk_band AS item,
        CAST(COUNT(*) AS NVARCHAR(12)) + N' txns' AS metric_1,
        N'₹' + FORMAT(ISNULL(SUM(amount_inr), 0), 'N2') AS metric_2,
        N'Avg Risk: ' + CAST(CAST(ISNULL(AVG(CAST(risk_score AS DECIMAL(10,2))), 0) AS DECIMAL(5,1)) AS NVARCHAR(10))
            + N' | Blocked: ' + CAST(SUM(CASE WHEN is_blocked = 1 THEN 1 ELSE 0 END) AS NVARCHAR(10))
            + N' | Failed: ' + CAST(SUM(CASE WHEN status = N'FAILED' THEN 1 ELSE 0 END) AS NVARCHAR(10)) AS details
    FROM india.vw_payment_details
    GROUP BY risk_band
    UNION ALL
    SELECT
        3 AS ord,
        100 + ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, failure_reason) AS sub_ord,
        N'3. RISK & FAILURE SUMMARY' AS section,
        N'Failure: ' + failure_reason AS item,
        CAST(COUNT(*) AS NVARCHAR(12)) + N' txns' AS metric_1,
        N'₹' + FORMAT(ISNULL(SUM(amount_inr), 0), 'N2') AS metric_2,
        N'Blocked: ' + CAST(SUM(CASE WHEN is_blocked = 1 THEN 1 ELSE 0 END) AS NVARCHAR(10))
            + N' | Avg Risk: ' + CAST(CAST(ISNULL(AVG(CAST(risk_score AS DECIMAL(10,2))), 0) AS DECIMAL(5,1)) AS NVARCHAR(10)) AS details
    FROM india.vw_payment_details
    WHERE failure_reason IS NOT NULL
    GROUP BY failure_reason
),
states AS (
    SELECT TOP 5
        4 AS ord,
        ROW_NUMBER() OVER (ORDER BY total_volume_inr DESC) AS sub_ord,
        N'4. STATE ANALYTICS' AS section,
        state_name + N' (' + zone_name + N')' AS item,
        CAST(txn_count AS NVARCHAR(12)) + N' txns' AS metric_1,
        N'₹' + FORMAT(total_volume_inr, 'N2') AS metric_2,
        N'Net Settlement: ₹' + FORMAT(net_settlement_inr, 'N2') AS details
    FROM india.vw_region_analytics
    ORDER BY total_volume_inr DESC
),
methods AS (
    SELECT TOP 5
        5 AS ord,
        ROW_NUMBER() OVER (ORDER BY total_volume_inr DESC) AS sub_ord,
        N'5. METHOD MIX' AS section,
        payment_method AS item,
        CAST(txn_count AS NVARCHAR(12)) + N' txns' AS metric_1,
        N'₹' + FORMAT(total_volume_inr, 'N2') AS metric_2,
        N'Successful: ' + CAST(successful_count AS NVARCHAR(12)) AS details
    FROM india.vw_method_analytics
    ORDER BY total_volume_inr DESC
),
ops AS (
    SELECT TOP 6
        6 AS ord,
        ROW_NUMBER() OVER (ORDER BY op_id DESC) AS sub_ord,
        N'6. SQL OPS LOG (finpay_india)' AS section,
        op_type + N' -> ' + target_object AS item,
        CAST(rows_affected AS NVARCHAR(12)) + N' rows' AS metric_1,
        CAST(duration_ms AS NVARCHAR(12)) + N' ms' AS metric_2,
        CONVERT(NVARCHAR(19), executed_ts, 120) + N' | ' + LEFT(sql_snippet, 75) AS details
    FROM dbo.sql_ops_log
    WHERE channel = N'finpay_india'
    ORDER BY op_id DESC
)
SELECT section, item, metric_1, metric_2, details
FROM (
    SELECT * FROM kpi
    UNION ALL SELECT * FROM txns
    UNION ALL SELECT * FROM risk_summary
    UNION ALL SELECT * FROM states
    UNION ALL SELECT * FROM methods
    UNION ALL SELECT * FROM ops
) u
ORDER BY ord, sub_ord;

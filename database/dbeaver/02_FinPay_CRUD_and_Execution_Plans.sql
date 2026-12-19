/* ============================================================================
   [02] FINPAY CRUD & EXECUTION PLANS (Mandatory DBMS Operations Showcase)
   Covers: INSERT, SELECT, UPDATE (PENDING -> SUCCESS -> SETTLED), Disposable
   DELETE, Risk & Failure Queries, JOIN, GROUP BY, HAVING, Subquery, CTE, and
   Execution Plan Analysis (Ctrl+Shift+E).
   ============================================================================ */

USE FinTechOpsDB;
GO

-- 1. SELECT: Successful/Settled, Failed (with Risk & Failure Reason), Pending, Risky & Merchant-specific
SELECT payment_ref, customer_name, merchant_name, amount_inr, status, risk_score, risk_band, days_ago
FROM india.vw_payment_details
WHERE status IN (N'SUCCESS', N'SETTLED')
ORDER BY created_at DESC;

SELECT payment_ref, customer_name, gateway_name, amount_inr, status, risk_score, risk_band, failure_reason, is_blocked
FROM india.vw_payment_details
WHERE status = N'FAILED'
ORDER BY created_at DESC;

SELECT payment_ref, customer_name, amount_inr, status, risk_score, risk_band
FROM india.vw_payment_details
WHERE status = N'PENDING'
ORDER BY created_at DESC;

SELECT payment_ref, customer_name, merchant_name, amount_inr, status, risk_score, risk_band, failure_reason, is_blocked
FROM india.vw_payment_details
WHERE risk_score >= 70 OR is_blocked = 1
ORDER BY risk_score DESC, created_at DESC;

SELECT * FROM india.vw_payment_details WHERE merchant_name = N'Reliance Retail' ORDER BY created_at DESC;

-- 2. JOIN + GROUP BY + HAVING: States with > ₹5,000 total volume (including risk & blocked metrics)
SELECT
    r.state_name,
    r.zone_name,
    COUNT(p.payment_id) AS txn_count,
    SUM(p.amount_inr)   AS total_volume_inr,
    AVG(p.amount_inr)   AS avg_ticket_inr,
    CAST(AVG(CAST(p.risk_score AS DECIMAL(10,2))) AS DECIMAL(5,2)) AS avg_risk_score,
    SUM(CASE WHEN p.is_blocked = 1 THEN 1 ELSE 0 END) AS blocked_txns
FROM india.payments p
JOIN india.dim_regions r ON r.region_id = p.region_id
GROUP BY r.state_name, r.zone_name
HAVING SUM(p.amount_inr) > 5000
ORDER BY total_volume_inr DESC;

-- 3. SUBQUERY: Payments above overall average INR ticket
SELECT payment_ref, customer_name, amount_inr, status, risk_score, is_blocked
FROM india.payments
WHERE amount_inr > (SELECT AVG(amount_inr) FROM india.payments)
ORDER BY amount_inr DESC;

-- 4. CTE: Gateway Approval & Risk Ranking
WITH gw_stats AS (
    SELECT
        g.gateway_name,
        COUNT(*) AS total_txns,
        SUM(CASE WHEN p.status IN (N'SUCCESS', N'SETTLED') THEN 1 ELSE 0 END) AS ok_txns,
        SUM(CASE WHEN p.status = N'SETTLED' THEN 1 ELSE 0 END) AS settled_txns,
        SUM(CASE WHEN p.status = N'FAILED'  THEN 1 ELSE 0 END) AS failed_txns,
        AVG(CAST(p.risk_score AS DECIMAL(10,2))) AS avg_risk_score,
        SUM(p.amount_inr) AS volume_inr
    FROM india.payments p
    JOIN india.dim_gateways g ON g.gateway_id = p.gateway_id
    GROUP BY g.gateway_name
)
SELECT
    gateway_name,
    total_txns,
    ok_txns,
    settled_txns,
    failed_txns,
    CAST(100.0 * ok_txns / NULLIF(total_txns, 0) AS DECIMAL(5,2)) AS approval_rate_pct,
    CAST(ISNULL(avg_risk_score, 0) AS DECIMAL(5,2)) AS avg_risk_score,
    volume_inr
FROM gw_stats
ORDER BY approval_rate_pct DESC, volume_inr DESC;

-- 5. CRUD LIFECYCLE + SETTLED TRANSITION + DISPOSABLE DELETE DEMO (uses IN-DELETE-TEST only)
IF EXISTS (SELECT 1 FROM india.payments WHERE payment_ref = N'IN-DELETE-TEST')
    DELETE FROM india.payments WHERE payment_ref = N'IN-DELETE-TEST';

EXEC india.usp_create_payment
    @payment_ref = N'IN-DELETE-TEST', @customer_name = N'Temp Test User',
    @customer_email = N'temp@demo.in', @merchant_id = 1, @gateway_id = 1,
    @method_id = 1, @region_id = 1, @amount_inr = 100.00,
    @risk_score = 22, @failure_reason = NULL, @is_blocked = 0;

EXEC india.usp_update_payment_status
    @payment_ref = N'IN-DELETE-TEST', @new_status = N'SUCCESS', @risk_score = 18;

EXEC india.usp_update_payment_status
    @payment_ref = N'IN-DELETE-TEST', @new_status = N'SETTLED';

DELETE FROM india.payments WHERE payment_ref = N'IN-DELETE-TEST';
INSERT INTO dbo.sql_ops_log (op_type, target_object, rows_affected, duration_ms, logical_reads, channel, sql_snippet)
VALUES (N'DELETE', N'india.payments', 1, 1.00, 2, N'finpay_india', N'Disposable test cleanup: IN-DELETE-TEST');

-- 6. EXECUTION PLAN ANALYSIS (Highlight & press Ctrl+Shift+E in DBeaver)
SET STATISTICS IO ON;
SELECT payment_ref, amount_inr, fee_inr, status, risk_score, is_blocked
FROM india.payments
WHERE status = N'SUCCESS' AND region_id = 1;

SELECT payment_ref, status, amount_inr, risk_score, failure_reason, is_blocked, created_at
FROM india.payments
WHERE created_at >= DATEADD(DAY, -30, SYSUTCDATETIME())
ORDER BY created_at DESC;
SET STATISTICS IO OFF;
GO

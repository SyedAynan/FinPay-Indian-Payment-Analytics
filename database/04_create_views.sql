/* ============================================================================
   04_create_views.sql — Reusable Power BI & DBeaver Analytics Views (india)
   ============================================================================ */

USE FinTechOpsDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

CREATE OR ALTER VIEW india.vw_payment_details
AS
SELECT
    p.payment_id,
    p.payment_ref,
    p.customer_name,
    p.customer_email,
    m.merchant_code,
    m.merchant_name,
    m.business_type,
    g.gateway_name,
    g.provider_type,
    pm.method_name AS payment_method,
    r.state_name   AS region_state,
    r.zone_name,
    p.amount_inr,
    p.fee_inr,
    p.net_settlement_inr,
    p.status,
    p.risk_score,
    p.failure_reason,
    p.is_blocked,
    CASE
        WHEN p.risk_score >= 70 THEN N'High'
        WHEN p.risk_score >= 40 THEN N'Medium'
        WHEN p.risk_score IS NOT NULL THEN N'Low'
        ELSE N'Unscored'
    END AS risk_band,
    CAST(p.created_at AS DATE) AS payment_date,
    DATEDIFF(DAY, CAST(p.created_at AS DATE), CAST(SYSUTCDATETIME() AS DATE)) AS days_ago,
    p.created_at,
    p.updated_at
FROM india.payments p
JOIN india.dim_merchants       m  ON m.merchant_id = p.merchant_id
JOIN india.dim_gateways        g  ON g.gateway_id  = p.gateway_id
JOIN india.dim_payment_methods pm ON pm.method_id  = p.method_id
JOIN india.dim_regions         r  ON r.region_id   = p.region_id;
GO

CREATE OR ALTER VIEW india.vw_period_options
AS
SELECT
    CAST(v.period_label AS NVARCHAR(8)) AS period_label,
    v.days_back,
    v.sort_order
FROM (VALUES
    (N'7D',  7,  1),
    (N'30D', 30, 2),
    (N'90D', 90, 3)
) AS v(period_label, days_back, sort_order);
GO

CREATE OR ALTER VIEW india.vw_payment_kpis
AS
SELECT
    COUNT(*) AS total_transactions,
    ISNULL(SUM(amount_inr), 0) AS total_volume_inr,
    ISNULL(SUM(fee_inr), 0) AS total_fees_inr,
    ISNULL(SUM(net_settlement_inr), 0) AS net_settlement_inr,
    SUM(CASE WHEN status IN (N'SUCCESS', N'SETTLED') THEN 1 ELSE 0 END) AS successful_transactions,
    SUM(CASE WHEN status = N'SETTLED' THEN 1 ELSE 0 END) AS settled_transactions,
    SUM(CASE WHEN status = N'FAILED'  THEN 1 ELSE 0 END) AS failed_transactions,
    SUM(CASE WHEN status = N'PENDING' THEN 1 ELSE 0 END) AS pending_transactions,
    SUM(CASE WHEN risk_score >= 70 THEN 1 ELSE 0 END) AS risky_transactions,
    SUM(CASE WHEN is_blocked = 1 THEN 1 ELSE 0 END) AS blocked_transactions,
    CAST(ISNULL(AVG(CAST(risk_score AS DECIMAL(10,2))), 0) AS DECIMAL(5,2)) AS avg_risk_score,
    CAST(ISNULL(100.0 * SUM(CASE WHEN status IN (N'SUCCESS', N'SETTLED') THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 0) AS DECIMAL(5,2)) AS approval_rate_pct
FROM india.payments;
GO

CREATE OR ALTER VIEW india.vw_method_analytics
AS
SELECT
    pm.method_name AS payment_method,
    COUNT(p.payment_id) AS txn_count,
    ISNULL(SUM(p.amount_inr), 0) AS total_volume_inr,
    SUM(CASE WHEN p.status IN (N'SUCCESS', N'SETTLED') THEN 1 ELSE 0 END) AS successful_count
FROM india.dim_payment_methods pm
LEFT JOIN india.payments p ON p.method_id = pm.method_id
GROUP BY pm.method_name;
GO

CREATE OR ALTER VIEW india.vw_region_analytics
AS
SELECT
    r.state_name,
    r.zone_name,
    COUNT(p.payment_id) AS txn_count,
    ISNULL(SUM(p.amount_inr), 0) AS total_volume_inr,
    ISNULL(SUM(p.net_settlement_inr), 0) AS net_settlement_inr
FROM india.dim_regions r
LEFT JOIN india.payments p ON p.region_id = r.region_id
GROUP BY r.state_name, r.zone_name;
GO

CREATE OR ALTER VIEW india.vw_db_ops_monitor
AS
SELECT
    (SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel = N'finpay_india' AND op_type = N'INSERT') AS india_insert_count,
    (SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel = N'finpay_india' AND op_type = N'UPDATE') AS india_update_count,
    (SELECT COUNT(*) FROM dbo.sql_ops_log WHERE channel = N'finpay_india' AND op_type = N'DELETE') AS india_delete_count,
    (SELECT TOP 1 payment_ref FROM india.payments ORDER BY payment_id DESC) AS latest_payment_ref,
    (SELECT TOP 1 amount_inr  FROM india.payments ORDER BY payment_id DESC) AS latest_amount_inr,
    (SELECT TOP 1 status      FROM india.payments ORDER BY payment_id DESC) AS latest_status,
    (SELECT TOP 1 op_type + N' -> ' + target_object FROM dbo.sql_ops_log WHERE channel = N'finpay_india' ORDER BY op_id DESC) AS latest_sql_op,
    (SELECT TOP 1 executed_ts FROM dbo.sql_ops_log WHERE channel = N'finpay_india' ORDER BY op_id DESC) AS latest_op_ts;
GO

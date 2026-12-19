/* ============================================================================
   09_add_risk_and_failure_fields.sql — Non-destructive Risk & Failure Fields
   Preserves all existing rows; enables risk_score, failure_reason, is_blocked,
   covering indexes, DirectQuery views, and stored procedures for FinPay India.
   ============================================================================ */

USE FinTechOpsDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

IF COL_LENGTH('india.payments', 'risk_score') IS NULL
    ALTER TABLE india.payments ADD risk_score INT NULL;

IF COL_LENGTH('india.payments', 'failure_reason') IS NULL
    ALTER TABLE india.payments ADD failure_reason NVARCHAR(60) NULL;

IF COL_LENGTH('india.payments', 'is_blocked') IS NULL
    ALTER TABLE india.payments ADD is_blocked BIT NOT NULL CONSTRAINT DF_in_pay_blocked DEFAULT (0);
GO

IF OBJECT_ID('india.CK_in_pay_risk_score', 'C') IS NULL
    ALTER TABLE india.payments
    ADD CONSTRAINT CK_in_pay_risk_score CHECK (risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100));
GO

-- Deterministic, idempotent backfill for existing rows with NULL risk/failure fields
UPDATE india.payments
SET failure_reason = CASE
    WHEN payment_ref = N'IN202600005' THEN N'Insufficient Balance'
    WHEN payment_ref = N'IN202600013' THEN N'Bank Timeout'
    ELSE N'Gateway Declined'
END
WHERE status = N'FAILED' AND failure_reason IS NULL;

UPDATE india.payments
SET risk_score = CASE
    WHEN is_blocked = 1 THEN 90
    WHEN status = N'FAILED' THEN CASE WHEN amount_inr >= 15000 THEN 86 ELSE 76 END
    WHEN status = N'PENDING' THEN 45
    WHEN amount_inr >= 30000 THEN 55 + CAST(payment_id % 10 AS INT)
    WHEN amount_inr >= 10000 THEN 30 + CAST(payment_id % 15 AS INT)
    ELSE 10 + CAST(payment_id % 15 AS INT)
END
WHERE risk_score IS NULL;
GO

-- Covering indexes for created_at/status/risk DirectQuery & API workloads
IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_india_payments_created_at' AND object_id = OBJECT_ID('india.payments'))
    CREATE NONCLUSTERED INDEX IX_india_payments_created_at
    ON india.payments (created_at DESC)
    INCLUDE (status, amount_inr, fee_inr, method_id, region_id, gateway_id, risk_score, failure_reason, is_blocked)
    WITH (DROP_EXISTING = ON);
ELSE
    CREATE NONCLUSTERED INDEX IX_india_payments_created_at
    ON india.payments (created_at DESC)
    INCLUDE (status, amount_inr, fee_inr, method_id, region_id, gateway_id, risk_score, failure_reason, is_blocked);

IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_india_payments_status' AND object_id = OBJECT_ID('india.payments'))
    CREATE NONCLUSTERED INDEX IX_india_payments_status
    ON india.payments (status, merchant_id, region_id)
    INCLUDE (amount_inr, fee_inr, risk_score, is_blocked, created_at)
    WITH (DROP_EXISTING = ON);
ELSE
    CREATE NONCLUSTERED INDEX IX_india_payments_status
    ON india.payments (status, merchant_id, region_id)
    INCLUDE (amount_inr, fee_inr, risk_score, is_blocked, created_at);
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

CREATE OR ALTER PROCEDURE india.usp_create_payment
    @payment_ref    NVARCHAR(40),
    @customer_name  NVARCHAR(100),
    @customer_email NVARCHAR(120),
    @merchant_id    INT,
    @gateway_id     INT,
    @method_id      INT,
    @region_id      INT,
    @amount_inr     DECIMAL(12,2),
    @risk_score     INT = NULL,
    @failure_reason NVARCHAR(60) = NULL,
    @is_blocked     BIT = 0
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @t0 DATETIME2(7) = SYSUTCDATETIME();

    BEGIN TRY
        BEGIN TRANSACTION;

        IF @amount_inr <= 0
            THROW 50001, 'Transaction amount_inr must be greater than zero.', 1;

        IF EXISTS (SELECT 1 FROM india.payments WHERE payment_ref = @payment_ref)
            THROW 50002, 'Duplicate payment_ref detected.', 1;

        IF @risk_score IS NOT NULL AND (@risk_score < 0 OR @risk_score > 100)
            THROW 50004, 'Risk score must be between 0 and 100.', 1;

        DECLARE @fee_pct DECIMAL(5,4) = (SELECT fee_pct FROM india.dim_gateways WHERE gateway_id = @gateway_id);
        DECLARE @fee_inr DECIMAL(12,2) = ROUND(@amount_inr * ISNULL(@fee_pct, 0.0150), 2);

        INSERT INTO india.payments (
            payment_ref, customer_name, customer_email,
            merchant_id, gateway_id, method_id, region_id,
            amount_inr, fee_inr, status, risk_score, failure_reason, is_blocked
        )
        VALUES (
            @payment_ref, @customer_name, @customer_email,
            @merchant_id, @gateway_id, @method_id, @region_id,
            @amount_inr, @fee_inr, N'PENDING', @risk_score, @failure_reason, @is_blocked
        );

        DECLARE @raw_us BIGINT = DATEDIFF(MICROSECOND, @t0, SYSUTCDATETIME());
        DECLARE @ms DECIMAL(10,2) = CASE WHEN @raw_us < 0 THEN 0.00 ELSE CAST(@raw_us / 1000.0 AS DECIMAL(10,2)) END;
        INSERT INTO dbo.sql_ops_log (op_type, target_object, rows_affected, duration_ms, logical_reads, channel, sql_snippet)
        VALUES (
            N'INSERT', N'india.payments', 1, @ms, 4, N'finpay_india',
            CONCAT(N'usp_create_payment ref=', @payment_ref, N', amount_inr=', @amount_inr)
        );

        COMMIT TRANSACTION;

        SELECT * FROM india.vw_payment_details WHERE payment_ref = @payment_ref;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

CREATE OR ALTER PROCEDURE india.usp_update_payment_status
    @payment_ref    NVARCHAR(40),
    @new_status     NVARCHAR(20),
    @failure_reason NVARCHAR(60) = NULL,
    @is_blocked     BIT = NULL,
    @risk_score     INT = NULL
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @t0 DATETIME2(7) = SYSUTCDATETIME();

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS (SELECT 1 FROM india.payments WHERE payment_ref = @payment_ref)
            THROW 50003, 'Payment reference not found.', 1;

        IF @risk_score IS NOT NULL AND (@risk_score < 0 OR @risk_score > 100)
            THROW 50004, 'Risk score must be between 0 and 100.', 1;

        UPDATE india.payments
        SET
            status = @new_status,
            failure_reason = CASE
                WHEN @new_status IN (N'SUCCESS', N'SETTLED') AND @failure_reason IS NULL THEN NULL
                WHEN @new_status = N'FAILED' THEN COALESCE(@failure_reason, failure_reason, N'Gateway Declined')
                ELSE COALESCE(@failure_reason, failure_reason)
            END,
            is_blocked = CASE
                WHEN @new_status IN (N'SUCCESS', N'SETTLED') THEN COALESCE(@is_blocked, 0)
                ELSE COALESCE(@is_blocked, is_blocked)
            END,
            risk_score = COALESCE(@risk_score, risk_score),
            updated_at = SYSUTCDATETIME()
        WHERE payment_ref = @payment_ref;

        DECLARE @raw_us BIGINT = DATEDIFF(MICROSECOND, @t0, SYSUTCDATETIME());
        DECLARE @ms DECIMAL(10,2) = CASE WHEN @raw_us < 0 THEN 0.00 ELSE CAST(@raw_us / 1000.0 AS DECIMAL(10,2)) END;
        INSERT INTO dbo.sql_ops_log (op_type, target_object, rows_affected, duration_ms, logical_reads, channel, sql_snippet)
        VALUES (
            N'UPDATE', N'india.payments', 1, @ms, 3, N'finpay_india',
            CONCAT(N'usp_update_payment_status ref=', @payment_ref, N' -> ', @new_status)
        );

        COMMIT TRANSACTION;

        SELECT * FROM india.vw_payment_details WHERE payment_ref = @payment_ref;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

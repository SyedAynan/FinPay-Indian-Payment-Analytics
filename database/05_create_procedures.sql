/* ============================================================================
   05_create_procedures.sql — Transactional Stored Procedures + Audit Logging
   Reuses dbo.sql_ops_log with channel = N'finpay_india'.
   ============================================================================ */

USE FinTechOpsDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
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

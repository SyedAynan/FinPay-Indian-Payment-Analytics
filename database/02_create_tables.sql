/* ============================================================================
   02_create_tables.sql — Normalized Indian Digital Payment Schema (INR)
   ============================================================================ */

USE FinTechOpsDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

IF OBJECT_ID('india.dim_merchants', 'U') IS NULL
CREATE TABLE india.dim_merchants (
    merchant_id   INT           NOT NULL PRIMARY KEY,
    merchant_code NVARCHAR(32)  NOT NULL UNIQUE,
    merchant_name NVARCHAR(100) NOT NULL,
    business_type NVARCHAR(50)  NOT NULL,
    state_name    NVARCHAR(50)  NOT NULL
);

IF OBJECT_ID('india.dim_gateways', 'U') IS NULL
CREATE TABLE india.dim_gateways (
    gateway_id    INT          NOT NULL PRIMARY KEY,
    gateway_name  NVARCHAR(64) NOT NULL UNIQUE,
    provider_type NVARCHAR(40) NOT NULL,
    fee_pct       DECIMAL(5,4) NOT NULL CONSTRAINT DF_in_gw_fee DEFAULT (0.0150)
);

IF OBJECT_ID('india.dim_payment_methods', 'U') IS NULL
CREATE TABLE india.dim_payment_methods (
    method_id   INT          NOT NULL PRIMARY KEY,
    method_name NVARCHAR(40) NOT NULL UNIQUE
);

IF OBJECT_ID('india.dim_regions', 'U') IS NULL
CREATE TABLE india.dim_regions (
    region_id  INT          NOT NULL PRIMARY KEY,
    state_name NVARCHAR(50) NOT NULL UNIQUE,
    zone_name  NVARCHAR(24) NOT NULL
);

IF OBJECT_ID('india.dim_date', 'U') IS NULL
CREATE TABLE india.dim_date (
    date_key     INT          NOT NULL PRIMARY KEY,
    full_date    DATE         NOT NULL UNIQUE,
    year_num     INT          NOT NULL,
    month_num    INT          NOT NULL,
    month_name   NVARCHAR(16) NOT NULL,
    quarter_num  INT          NOT NULL,
    fy_label     NVARCHAR(16) NOT NULL
);

IF OBJECT_ID('india.payments', 'U') IS NULL
CREATE TABLE india.payments (
    payment_id         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_india_payments PRIMARY KEY,
    payment_ref        NVARCHAR(40)  NOT NULL CONSTRAINT UQ_india_payment_ref UNIQUE,
    customer_name      NVARCHAR(100) NOT NULL,
    customer_email     NVARCHAR(120) NOT NULL,
    merchant_id        INT           NOT NULL CONSTRAINT FK_in_pay_merchant FOREIGN KEY REFERENCES india.dim_merchants(merchant_id),
    gateway_id         INT           NOT NULL CONSTRAINT FK_in_pay_gateway  FOREIGN KEY REFERENCES india.dim_gateways(gateway_id),
    method_id          INT           NOT NULL CONSTRAINT FK_in_pay_method   FOREIGN KEY REFERENCES india.dim_payment_methods(method_id),
    region_id          INT           NOT NULL CONSTRAINT FK_in_pay_region   FOREIGN KEY REFERENCES india.dim_regions(region_id),
    amount_inr         DECIMAL(12,2) NOT NULL CONSTRAINT CK_in_pay_amount CHECK (amount_inr > 0),
    fee_inr            DECIMAL(12,2) NOT NULL CONSTRAINT DF_in_pay_fee DEFAULT (0.00),
    net_settlement_inr AS CAST(amount_inr - fee_inr AS DECIMAL(12,2)) PERSISTED,
    status             NVARCHAR(20)  NOT NULL CONSTRAINT CK_in_pay_status CHECK (status IN (N'PENDING', N'SUCCESS', N'FAILED', N'SETTLED')),
    risk_score         INT           NULL     CONSTRAINT CK_in_pay_risk_score CHECK (risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100)),
    failure_reason     NVARCHAR(60)  NULL,
    is_blocked         BIT           NOT NULL CONSTRAINT DF_in_pay_blocked DEFAULT (0),
    created_at         DATETIME2(3)  NOT NULL CONSTRAINT DF_in_pay_created DEFAULT (SYSUTCDATETIME()),
    updated_at         DATETIME2(3)  NOT NULL CONSTRAINT DF_in_pay_updated DEFAULT (SYSUTCDATETIME())
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_india_payments_created_at' AND object_id = OBJECT_ID('india.payments'))
    CREATE NONCLUSTERED INDEX IX_india_payments_created_at
    ON india.payments (created_at DESC)
    INCLUDE (status, amount_inr, fee_inr, method_id, region_id, gateway_id, risk_score, failure_reason, is_blocked);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_india_payments_status' AND object_id = OBJECT_ID('india.payments'))
    CREATE NONCLUSTERED INDEX IX_india_payments_status
    ON india.payments (status, merchant_id, region_id)
    INCLUDE (amount_inr, fee_inr, risk_score, is_blocked, created_at);
GO

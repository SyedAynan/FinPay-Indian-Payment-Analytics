/* ============================================================================
   03_seed_master_and_demo_data.sql — Indian Merchants, Gateways, Methods,
   States, Date Dimension (2026-2027), and Realistic Simulated INR Payments
   ============================================================================ */

USE FinTechOpsDB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

IF NOT EXISTS (SELECT 1 FROM india.dim_merchants)
BEGIN
    INSERT INTO india.dim_merchants (merchant_id, merchant_code, merchant_name, business_type, state_name) VALUES
    (1, N'REL-RET', N'Reliance Retail', N'Retail',     N'Maharashtra'),
    (2, N'FLK-IND', N'Flipkart',        N'E-Commerce', N'Karnataka'),
    (3, N'SWG-FD',  N'Swiggy',          N'Food Tech',  N'Karnataka'),
    (4, N'TAT-DIG', N'Tata Digital',    N'Super App',  N'Maharashtra'),
    (5, N'APL-PHM', N'Apollo Pharmacy', N'Healthcare', N'Tamil Nadu');
END

IF NOT EXISTS (SELECT 1 FROM india.dim_gateways)
BEGIN
    INSERT INTO india.dim_gateways (gateway_id, gateway_name, provider_type, fee_pct) VALUES
    (1, N'Razorpay',   N'Aggregator', 0.0180),
    (2, N'Cashfree',   N'Aggregator', 0.0165),
    (3, N'PayU',       N'Gateway',    0.0195),
    (4, N'PhonePe PG', N'UPI Native', 0.0050);
END

IF NOT EXISTS (SELECT 1 FROM india.dim_payment_methods)
BEGIN
    INSERT INTO india.dim_payment_methods (method_id, method_name) VALUES
    (1, N'UPI'),
    (2, N'Credit Card'),
    (3, N'Debit Card'),
    (4, N'Net Banking'),
    (5, N'Digital Wallets');
END

IF NOT EXISTS (SELECT 1 FROM india.dim_regions)
BEGIN
    INSERT INTO india.dim_regions (region_id, state_name, zone_name) VALUES
    (1, N'Karnataka',     N'South'),
    (2, N'Maharashtra',   N'West'),
    (3, N'Tamil Nadu',    N'South'),
    (4, N'Delhi',         N'North'),
    (5, N'Telangana',     N'South'),
    (6, N'Gujarat',       N'West'),
    (7, N'Uttar Pradesh', N'North'),
    (8, N'West Bengal',   N'East');
END

IF NOT EXISTS (SELECT 1 FROM india.dim_date)
BEGIN
    ;WITH d AS (
        SELECT CAST('2026-01-01' AS DATE) AS dt
        UNION ALL
        SELECT DATEADD(DAY, 1, dt) FROM d WHERE dt < '2027-12-31'
    )
    INSERT INTO india.dim_date (date_key, full_date, year_num, month_num, month_name, quarter_num, fy_label)
    SELECT
        CONVERT(INT, FORMAT(dt, 'yyyyMMdd')),
        dt,
        YEAR(dt),
        MONTH(dt),
        DATENAME(MONTH, dt),
        DATEPART(QUARTER, dt),
        CASE WHEN MONTH(dt) >= 4
             THEN CONCAT(N'FY ', YEAR(dt), N'-', RIGHT(CAST(YEAR(dt) + 1 AS NVARCHAR(4)), 2))
             ELSE CONCAT(N'FY ', YEAR(dt) - 1, N'-', RIGHT(CAST(YEAR(dt) AS NVARCHAR(4)), 2))
        END
    FROM d
    OPTION (MAXRECURSION 800);
END

IF NOT EXISTS (SELECT 1 FROM india.payments)
BEGIN
    INSERT INTO india.payments (
        payment_ref, customer_name, customer_email, merchant_id, gateway_id, method_id, region_id,
        amount_inr, fee_inr, status, risk_score, failure_reason, is_blocked, created_at, updated_at
    ) VALUES
    (N'IN202600001', N'Aarav Mehta',    N'aarav.mehta@demo.in',    1, 1, 1, 2,  1450.00,   7.25, N'SETTLED', 14, NULL,                    0, DATEADD(DAY, -12, SYSUTCDATETIME()), DATEADD(DAY, -12, SYSUTCDATETIME())),
    (N'IN202600002', N'Diya Nair',      N'diya.nair@demo.in',      2, 4, 1, 1, 12999.00,  64.99, N'SUCCESS', 22, NULL,                    0, DATEADD(DAY, -10, SYSUTCDATETIME()), DATEADD(DAY, -10, SYSUTCDATETIME())),
    (N'IN202600003', N'Karthik Iyer',   N'karthik.iyer@demo.in',   3, 2, 1, 3,   640.00,   3.20, N'SETTLED', 10, NULL,                    0, DATEADD(DAY,  -9, SYSUTCDATETIME()), DATEADD(DAY,  -9, SYSUTCDATETIME())),
    (N'IN202600004', N'Sneha Kapoor',   N'sneha.kapoor@demo.in',   4, 3, 2, 4, 24500.00, 477.75, N'SUCCESS', 38, NULL,                    0, DATEADD(DAY,  -8, SYSUTCDATETIME()), DATEADD(DAY,  -8, SYSUTCDATETIME())),
    (N'IN202600005', N'Vikram Rao',     N'vikram.rao@demo.in',     5, 1, 3, 5,  1890.00,  28.35, N'FAILED',  76, N'Insufficient Balance', 0, DATEADD(DAY,  -7, SYSUTCDATETIME()), DATEADD(DAY,  -7, SYSUTCDATETIME())),
    (N'IN202600006', N'Ananya Patel',   N'ananya.patel@demo.in',   2, 2, 4, 6,  8499.00, 140.23, N'SETTLED', 19, NULL,                    0, DATEADD(DAY,  -6, SYSUTCDATETIME()), DATEADD(DAY,  -6, SYSUTCDATETIME())),
    (N'IN202600007', N'Rohan Verma',    N'rohan.verma@demo.in',    1, 1, 2, 7, 35200.00, 633.60, N'SUCCESS', 56, NULL,                    0, DATEADD(DAY,  -5, SYSUTCDATETIME()), DATEADD(DAY,  -5, SYSUTCDATETIME())),
    (N'IN202600008', N'Meera Sen',      N'meera.sen@demo.in',      3, 4, 5, 8,   980.00,   4.90, N'PENDING', 45, NULL,                    0, DATEADD(DAY,  -4, SYSUTCDATETIME()), DATEADD(DAY,  -4, SYSUTCDATETIME())),
    (N'IN202600009', N'Siddharth Jain', N'siddharth.j@demo.in',    4, 1, 1, 1,  4200.00,  21.00, N'SETTLED', 16, NULL,                    0, DATEADD(DAY,  -3, SYSUTCDATETIME()), DATEADD(DAY,  -3, SYSUTCDATETIME())),
    (N'IN202600010', N'Pooja Deshmukh', N'pooja.d@demo.in',        2, 3, 2, 2, 54990.00,1072.31, N'SUCCESS', 62, NULL,                    0, DATEADD(DAY,  -3, SYSUTCDATETIME()), DATEADD(DAY,  -3, SYSUTCDATETIME())),
    (N'IN202600011', N'Arjun Reddy',    N'arjun.reddy@demo.in',    5, 2, 1, 5,  2150.00,  10.75, N'SETTLED', 15, NULL,                    0, DATEADD(DAY,  -2, SYSUTCDATETIME()), DATEADD(DAY,  -2, SYSUTCDATETIME())),
    (N'IN202600012', N'Neha Gupta',     N'neha.gupta@demo.in',     3, 4, 1, 4,   790.00,   3.95, N'SUCCESS', 11, NULL,                    0, DATEADD(DAY,  -2, SYSUTCDATETIME()), DATEADD(DAY,  -2, SYSUTCDATETIME())),
    (N'IN202600013', N'Pranav Joshi',   N'pranav.joshi@demo.in',   1, 3, 4, 6, 16800.00, 327.60, N'FAILED',  86, N'Bank Timeout',         1, DATEADD(DAY,  -1, SYSUTCDATETIME()), DATEADD(DAY,  -1, SYSUTCDATETIME())),
    (N'IN202600014', N'Kavya Menon',    N'kavya.menon@demo.in',    2, 1, 1, 3,  6750.00,  33.75, N'SETTLED', 21, NULL,                    0, DATEADD(HOUR, -18, SYSUTCDATETIME()), DATEADD(HOUR, -18, SYSUTCDATETIME())),
    (N'IN202600015', N'Aditya Kulkarni',N'aditya.k@demo.in',       4, 2, 3, 2, 11400.00, 188.10, N'SUCCESS', 34, NULL,                    0, DATEADD(HOUR, -10, SYSUTCDATETIME()), DATEADD(HOUR, -10, SYSUTCDATETIME())),
    (N'IN202600016', N'Ishita Banerjee',N'ishita.b@demo.in',       5, 4, 1, 8,  3250.00,  16.25, N'SETTLED', 18, NULL,                    0, DATEADD(HOUR,  -4, SYSUTCDATETIME()), DATEADD(HOUR,  -4, SYSUTCDATETIME()));
END
GO

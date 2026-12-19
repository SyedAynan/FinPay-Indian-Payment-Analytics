/* ============================================================================
   07_classroom_demo_rahul.sql — Live Classroom Demonstration (Sections 10 & 11)
   Customer: Rahul Sharma | Ref: IN-DEMO-001 | ₹2,500 | UPI | Reliance Retail | Razorpay | Karnataka
   Lifecycle: PENDING -> SUCCESS -> SETTLED (with risk_score & failure_reason check)
   ============================================================================ */

USE FinTechOpsDB;
GO

-- STEP 1 & 2: Insert simulated payment (starts as PENDING)
IF EXISTS (SELECT 1 FROM india.payments WHERE payment_ref = N'IN-DEMO-001')
    DELETE FROM india.payments WHERE payment_ref = N'IN-DEMO-001';

EXEC india.usp_create_payment
    @payment_ref    = N'IN-DEMO-001',
    @customer_name  = N'Rahul Sharma',
    @customer_email = N'rahul.sharma@demo.in',
    @merchant_id    = 1, -- Reliance Retail
    @gateway_id     = 1, -- Razorpay
    @method_id      = 1, -- UPI
    @region_id      = 1, -- Karnataka
    @amount_inr     = 2500.00,
    @risk_score     = 18,
    @failure_reason = NULL,
    @is_blocked     = 0;

-- STEP 3: Verify PENDING record in DBeaver
SELECT payment_ref, customer_name, amount_inr, status, risk_score, risk_band, failure_reason, is_blocked, days_ago
FROM india.vw_payment_details
WHERE payment_ref = N'IN-DEMO-001';

-- STEP 4: Update status from PENDING -> SUCCESS (Wait ~10s for Power BI APR!)
EXEC india.usp_update_payment_status
    @payment_ref = N'IN-DEMO-001',
    @new_status  = N'SUCCESS',
    @risk_score  = 15;

-- STEP 5: Advance status from SUCCESS -> SETTLED
EXEC india.usp_update_payment_status
    @payment_ref = N'IN-DEMO-001',
    @new_status  = N'SETTLED';

-- STEP 6: Verify settled record, KPIs & SQL Audit Log
SELECT * FROM india.vw_payment_details WHERE payment_ref = N'IN-DEMO-001';
SELECT * FROM india.vw_payment_kpis;
SELECT TOP 5 * FROM dbo.sql_ops_log WHERE channel = N'finpay_india' ORDER BY op_id DESC;
GO

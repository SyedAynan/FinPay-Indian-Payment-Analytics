/* ============================================================================
   01_create_schema.sql — FinPay India Schema inside FinTechOpsDB
   Preserves all existing dbo.* tables and USD records untouched.
   ============================================================================ */

USE FinTechOpsDB;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'india')
BEGIN
    EXEC(N'CREATE SCHEMA india');
END
GO

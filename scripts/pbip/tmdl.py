"""DirectQuery TMDL & single-line DAX measure generators for FinPay_Dashboard.SemanticModel."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PBIP_DIR = ROOT / "powerbi"
MODEL_DIR = PBIP_DIR / "FinPay_Dashboard.SemanticModel"
REPORT_DIR = PBIP_DIR / "FinPay_Dashboard.Report"

DAX_MEASURES_TMDL = """table _Measures

\tmeasure 'Selected Period Days' = SELECTEDVALUE('india vw_period_options'[days_back], 30)
\t\tformatString: #,0

\tmeasure 'Selected Period Label' = "Last " & [Selected Period Days] & " Days"

\tmeasure 'Is In Selected Period' = IF(MAX('india vw_payment_details'[days_ago]) <= [Selected Period Days], 1, 0)
\t\tformatString: 0

\tmeasure 'Total Transactions' = VAR _Days = [Selected Period Days] RETURN CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'Total Transactions Display' = VAR _t = [Total Transactions] RETURN IF(_t >= 1000, FORMAT(DIVIDE(_t, 1000), "0.00") & "K", FORMAT(_t, "#,0"))

\tmeasure 'Total Payment Volume' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Total Payment Volume Display' = VAR _v = [Total Payment Volume] RETURN IF(_v >= 10000000, "₹" & FORMAT(DIVIDE(_v, 10000000), "0.00") & " Cr", IF(_v >= 100000, "₹" & FORMAT(DIVIDE(_v, 100000), "0.00") & " L", "₹" & FORMAT(_v, "#,0")))

\tmeasure 'Successful Transactions' = VAR _Days = [Selected Period Days] RETURN CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] IN {"SUCCESS", "SETTLED"}, 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'Failed Transactions' = VAR _Days = [Selected Period Days] RETURN CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] = "FAILED", 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'Pending Transactions' = VAR _Days = [Selected Period Days] RETURN CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] = "PENDING", 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'Approval Rate' = VAR _t = [Total Transactions] RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([Successful Transactions], 0), _t, 0))
\t\tformatString: 0.0%

\tmeasure 'Failure Rate' = VAR _t = [Total Transactions] RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([Failed Transactions], 0), _t, 0))
\t\tformatString: 0.0%

\tmeasure 'Average Transaction Value' = VAR _Days = [Selected Period Days] RETURN CALCULATE(AVERAGE('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Total Processing Fees' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[fee_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Net Settlement' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[net_settlement_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Net Settlement Footer' = VAR _v = [Net Settlement] RETURN "Net Settlement: " & IF(_v >= 10000000, "₹" & FORMAT(DIVIDE(_v, 10000000), "0.00") & " Cr", IF(_v >= 100000, "₹" & FORMAT(DIVIDE(_v, 100000), "0.00") & " Lakh", "₹" & FORMAT(_v, "#,0")))

\tmeasure 'UPI Transactions' = VAR _Days = [Selected Period Days] RETURN CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[payment_method] = "UPI", 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'UPI Payment Volume' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[payment_method] = "UPI", 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'UPI Share' = VAR _t = [Total Transactions] RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([UPI Transactions], 0), _t, 0))
\t\tformatString: 0.0%

\tmeasure 'Regional Payment Volume' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Merchant Payment Volume' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Month-over-Month Growth' = VAR _Days = [Selected Period Days] VAR CurrVol = CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevVol = CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrVol - PrevVol, PrevVol, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Growth Footer' = "Growth: " & FORMAT([Month-over-Month Growth], "+0.0%;-0.0%;0.0%")

\tmeasure 'Transactions Growth' = VAR _Days = [Selected Period Days] VAR CurrCnt = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevCnt = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrCnt - PrevCnt, PrevCnt, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Transactions Delta Label' = VAR _g = [Transactions Growth] RETURN IF(_g >= 0, "▲ +" & FORMAT(_g, "0.0%"), "▼ " & FORMAT(_g, "0.0%"))

\tmeasure 'Volume Delta Label' = VAR _g = [Month-over-Month Growth] RETURN IF(_g >= 0, "▲ +" & FORMAT(_g, "0.0%"), "▼ " & FORMAT(_g, "0.0%"))

\tmeasure 'Approval Rate Delta' = VAR _Days = [Selected Period Days] VAR CurrOk = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] IN {"SUCCESS", "SETTLED"}, 'india vw_payment_details'[days_ago] <= _Days) VAR CurrAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevOk = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] IN {"SUCCESS", "SETTLED"}, 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) VAR PrevAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrOk, CurrAll, 0) - DIVIDE(PrevOk, PrevAll, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Approval Delta Label' = VAR _d = [Approval Rate Delta] RETURN IF(_d >= 0, "▲ +" & FORMAT(_d, "0.0%"), "▼ " & FORMAT(_d, "0.0%"))

\tmeasure 'Failure Delta Label' = VAR _d = [Failure Rate Change] RETURN IF(_d >= 0, "▲ +" & FORMAT(_d, "0.0%"), "▼ " & FORMAT(_d, "0.0%"))

\tmeasure 'Pending Rate Delta' = VAR _Days = [Selected Period Days] VAR CurrP = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] = "PENDING", 'india vw_payment_details'[days_ago] <= _Days) VAR CurrAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevP = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] = "PENDING", 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) VAR PrevAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrP, CurrAll, 0) - DIVIDE(PrevP, PrevAll, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Pending Delta Label' = VAR _d = [Pending Rate Delta] RETURN IF(_d >= 0, "▲ +" & FORMAT(_d, "0.0%"), "▼ " & FORMAT(_d, "0.0%"))

\tmeasure 'Risky Transaction Rate' = VAR _t = [Total Transactions] RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([Risky Transactions], 0), _t, 0))
\t\tformatString: 0.0%

\tmeasure 'Risky Rate Delta' = VAR _Days = [Selected Period Days] VAR CurrR = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[risk_score] >= 70, 'india vw_payment_details'[days_ago] <= _Days) VAR CurrAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevR = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[risk_score] >= 70, 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) VAR PrevAll = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrR, CurrAll, 0) - DIVIDE(PrevR, PrevAll, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Risky Rate Delta Label' = VAR _d = [Risky Rate Delta] RETURN IF(_d >= 0, "▲ +" & FORMAT(_d, "0.0%"), "▼ " & FORMAT(_d, "0.0%"))

\tmeasure 'Blocked Growth' = VAR _Days = [Selected Period Days] VAR CurrB = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[is_blocked] = TRUE(), 'india vw_payment_details'[days_ago] <= _Days) VAR PrevB = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[is_blocked] = TRUE(), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(CurrB - PrevB, PrevB, 0)
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Blocked Delta Label' = VAR _g = [Blocked Growth] RETURN IF(_g >= 0, "▲ +" & FORMAT(_g, "0.0%"), "▼ " & FORMAT(_g, "0.0%"))

\tmeasure 'Delta Color Volume' = IF([Month-over-Month Growth] >= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Txns' = IF([Transactions Growth] >= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Approval' = IF([Approval Rate Delta] >= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Failure' = IF([Failure Rate Change] <= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Pending' = IF([Pending Rate Delta] <= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Risky' = IF([Risky Rate Delta] <= 0, "#16B978", "#EA4561")

\tmeasure 'Delta Color Blocked' = IF([Blocked Growth] >= 0, "#2878F0", "#16B978")

\tmeasure 'Financial Year Performance' = CALCULATE([Total Payment Volume], VALUES('india dim_date'[fy_label]))
\t\tformatString: "₹"#,0.00

\tmeasure 'Last Refreshed' = FORMAT(NOW(), "dd MMM yyyy hh:mm AM/PM")

\tmeasure 'DB Connection Status' = VAR _Ops = MAX('india vw_db_ops_monitor'[india_insert_count]) + MAX('india vw_db_ops_monitor'[india_update_count]) + MAX('india vw_db_ops_monitor'[india_delete_count]) VAR _Latest = MAX('india vw_db_ops_monitor'[latest_op_ts]) RETURN IF(ISBLANK(_Latest), "Connected • FinTechOpsDB", "Live • FinTechOpsDB (" & FORMAT(_Ops, "#,0") & " ops)")

\tmeasure 'Status Color' = SWITCH(MAX('india vw_payment_details'[status]), "SUCCESS", "#16B978", "SETTLED", "#2878F0", "PENDING", "#D97706", "FAILED", "#EA4561", "#6B7A90")

\tmeasure 'Status Bg Color' = SWITCH(MAX('india vw_payment_details'[status]), "SUCCESS", "#E8F8F1", "SETTLED", "#EAF2FE", "PENDING", "#FEF3C7", "FAILED", "#FEE2E2", "#F3F7FD")

\tmeasure 'Risk Score Color' = VAR _Score = MAX('india vw_payment_details'[risk_score]) RETURN IF(ISBLANK(_Score), "#6B7A90", IF(_Score >= 70, "#EA4561", IF(_Score >= 40, "#D97706", "#16B978")))

\tmeasure 'Risk Score Bg Color' = VAR _Score = MAX('india vw_payment_details'[risk_score]) RETURN IF(ISBLANK(_Score), "#F3F7FD", IF(_Score >= 70, "#FEE2E2", IF(_Score >= 40, "#FEF3C7", "#E8F8F1")))

\tmeasure 'State Share Bg Color' = VAR _s = [State Share %] RETURN IF(_s >= 0.20, "#BFDBFE", IF(_s >= 0.12, "#DBEAFE", "#EAF2FE"))

\tmeasure 'Center Label Total Volume' = [Total Payment Volume Display] & UNICHAR(10) & "Total"

\tmeasure 'Center Label Txn Count' = [Total Transactions Display] & UNICHAR(10) & "Total"

\tmeasure 'Center Label Volume' = [Total Payment Volume Display] & UNICHAR(10) & "Volume"

\tmeasure 'Center Label Success Rate' = FORMAT([Approval Rate], "0.0%") & UNICHAR(10) & "Success Rate"

\tmeasure 'Center Label Failure Rate' = FORMAT([Failure Rate], "0.0%") & UNICHAR(10) & "Failure Rate"

\tmeasure 'Top Merchant KPI' = VAR TopM = TOPN(1, VALUES('india vw_payment_details'[merchant_name]), [Merchant Payment Volume], DESC, 'india vw_payment_details'[merchant_name], ASC) VAR MName = CONCATENATEX(TopM, 'india vw_payment_details'[merchant_name], ", ") VAR MVol = CALCULATE([Total Payment Volume], KEEPFILTERS(TopM)) RETURN MName & " (₹" & FORMAT(MVol, "#,0") & ")"

\tmeasure 'Top Region KPI' = VAR TopS = TOPN(1, VALUES('india vw_payment_details'[region_state]), [Regional Payment Volume], DESC, 'india vw_payment_details'[region_state], ASC) VAR SName = CONCATENATEX(TopS, 'india vw_payment_details'[region_state], ", ") VAR SVol = CALCULATE([Total Payment Volume], KEEPFILTERS(TopS)) RETURN SName & " (₹" & FORMAT(SVol, "#,0") & ")"

\tmeasure 'Top Merchant Display' = VAR TopM = TOPN(1, VALUES('india vw_payment_details'[merchant_name]), [Merchant Payment Volume], DESC, 'india vw_payment_details'[merchant_name], ASC) VAR MName = CONCATENATEX(TopM, 'india vw_payment_details'[merchant_name], ", ") VAR MVol = CALCULATE([Total Payment Volume], KEEPFILTERS(TopM)) RETURN MName & UNICHAR(10) & IF(MVol >= 10000000, "₹" & FORMAT(DIVIDE(MVol, 10000000), "0.00") & " Cr", IF(MVol >= 100000, "₹" & FORMAT(DIVIDE(MVol, 100000), "0.00") & "L", "₹" & FORMAT(MVol, "#,0")))

\tmeasure 'Top Region Display' = VAR TopS = TOPN(1, VALUES('india vw_payment_details'[region_state]), [Regional Payment Volume], DESC, 'india vw_payment_details'[region_state], ASC) VAR SName = CONCATENATEX(TopS, 'india vw_payment_details'[region_state], ", ") VAR SVol = CALCULATE([Total Payment Volume], KEEPFILTERS(TopS)) RETURN SName & UNICHAR(10) & IF(SVol >= 10000000, "₹" & FORMAT(DIVIDE(SVol, 10000000), "0.00") & " Cr", IF(SVol >= 100000, "₹" & FORMAT(DIVIDE(SVol, 100000), "0.00") & "L", "₹" & FORMAT(SVol, "#,0")))

\tmeasure 'Top Merchant Share %' = VAR TopM = TOPN(1, VALUES('india vw_payment_details'[merchant_name]), [Merchant Payment Volume], DESC, 'india vw_payment_details'[merchant_name], ASC) RETURN DIVIDE(CALCULATE([Total Payment Volume], KEEPFILTERS(TopM)), [Total Payment Volume], 0)
\t\tformatString: 0.0%

\tmeasure 'Top Merchant Delta Label' = FORMAT([Top Merchant Share %], "0.0%") & " volume share"

\tmeasure 'Top Region Delta Label' = VAR TopS = TOPN(1, VALUES('india vw_payment_details'[region_state]), [Regional Payment Volume], DESC, 'india vw_payment_details'[region_state], ASC) RETURN FORMAT(DIVIDE(CALCULATE([Total Payment Volume], KEEPFILTERS(TopS)), [Total Payment Volume], 0), "0.0%") & " state share"

\tmeasure 'Total Merchants' = VAR _Days = [Selected Period Days] RETURN CALCULATE(DISTINCTCOUNT('india vw_payment_details'[merchant_name]), 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: #,0

\tmeasure 'Top 5 Merchant Share' = VAR Top5 = TOPN(5, VALUES('india vw_payment_details'[merchant_name]), [Merchant Payment Volume], DESC, 'india vw_payment_details'[merchant_name], ASC) RETURN DIVIDE(CALCULATE([Total Payment Volume], KEEPFILTERS(Top5)), [Total Payment Volume], 0)
\t\tformatString: 0.0%

\tmeasure 'State Share %' = DIVIDE([Regional Payment Volume], CALCULATE([Total Payment Volume], ALL('india vw_payment_details'[region_state])), 0)
\t\tformatString: 0.0%

\tmeasure 'Pending Rate' = VAR _t = [Total Transactions] RETURN IF(ISBLANK(_t), BLANK(), DIVIDE(COALESCE([Pending Transactions], 0), _t, 0))
\t\tformatString: 0.0%

\tmeasure 'Success Rate' = [Approval Rate]
\t\tformatString: 0.0%

\tmeasure 'Failed Payment Volume' = VAR _Days = [Selected Period Days] RETURN CALCULATE(SUM('india vw_payment_details'[amount_inr]), 'india vw_payment_details'[status] = "FAILED", 'india vw_payment_details'[days_ago] <= _Days)
\t\tformatString: "₹"#,0.00

\tmeasure 'Gateway Failure Rate' = [Failure Rate]
\t\tformatString: 0.0%

\tmeasure 'Payment Method Failure Rate' = [Failure Rate]
\t\tformatString: 0.0%

\tmeasure 'Regional Failure Count' = [Failed Transactions]
\t\tformatString: #,0

\tmeasure 'Previous Period Failure Rate' = VAR _Days = [Selected Period Days] VAR PrevFailed = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[status] = "FAILED", 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) VAR PrevTotal = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] > _Days && 'india vw_payment_details'[days_ago] <= _Days * 2) RETURN DIVIDE(PrevFailed, PrevTotal, 0)
\t\tformatString: 0.0%

\tmeasure 'Failure Rate Change' = [Failure Rate] - [Previous Period Failure Rate]
\t\tformatString: +0.0%;-0.0%;0.0%

\tmeasure 'Risky Transactions' = VAR _Days = [Selected Period Days] VAR _All = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) RETURN IF(ISBLANK(_All), BLANK(), COALESCE(CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[risk_score] >= 70, 'india vw_payment_details'[days_ago] <= _Days), 0))
\t\tformatString: #,0

\tmeasure 'Fraud Attempts Blocked' = VAR _Days = [Selected Period Days] VAR _All = CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[days_ago] <= _Days) RETURN IF(ISBLANK(_All), BLANK(), COALESCE(CALCULATE(COUNTROWS('india vw_payment_details'), 'india vw_payment_details'[is_blocked] = TRUE(), 'india vw_payment_details'[days_ago] <= _Days), 0))
\t\tformatString: #,0

\tmeasure 'Insight Volume Summary' = "Payment volume reached " & [Total Payment Volume Display] & " across " & FORMAT([Total Transactions], "#,0") & " txns (" & [Volume Delta Label] & " vs prior period)."

\tmeasure 'Insight Top Method' = "UPI remains the most preferred payment method (" & FORMAT([UPI Share], "0.0%") & ", " & FORMAT([UPI Transactions], "#,0") & " txns)."

\tmeasure 'Insight Failure Health' = "Failure rate is " & FORMAT([Failure Rate], "0.0%") & " (" & FORMAT([Failed Transactions], "#,0") & " failed, " & FORMAT([Pending Transactions], "#,0") & " pending)."

\tmeasure 'Insight Top Region' = VAR TopState = TOPN(1, VALUES('india vw_payment_details'[region_state]), [Regional Payment Volume], DESC, 'india vw_payment_details'[region_state], ASC) RETURN CONCATENATEX(TopState, 'india vw_payment_details'[region_state], ", ") & " leads in payment volume with " & FORMAT(DIVIDE(CALCULATE([Total Payment Volume], KEEPFILTERS(TopState)), [Total Payment Volume], 0), "0.0%") & " share."

\tmeasure 'Insight Top Merchant' = VAR TopM = TOPN(1, VALUES('india vw_payment_details'[merchant_name]), [Merchant Payment Volume], DESC, 'india vw_payment_details'[merchant_name], ASC) RETURN CONCATENATEX(TopM, 'india vw_payment_details'[merchant_name], ", ") & " is top merchant (" & FORMAT([Top Merchant Share %], "0.0%") & " share; Top-5: " & FORMAT([Top 5 Merchant Share], "0.0%") & ")."

\tmeasure 'Insight Top Gateway' = VAR TopG = TOPN(1, VALUES('india vw_payment_details'[gateway_name]), [Total Payment Volume], DESC, 'india vw_payment_details'[gateway_name], ASC) RETURN "Top Gateway: " & CONCATENATEX(TopG, 'india vw_payment_details'[gateway_name], ", ") & " (Approval " & FORMAT([Approval Rate], "0.0%") & ")."

\tmeasure 'Insight Failure Comparison' = "Failure rate is " & FORMAT([Failure Rate], "0.0%") & ", " & FORMAT([Failure Rate Change], "+0.0%;-0.0%;0.0%") & " vs prior period."

\tmeasure 'Insight Risky Method' = VAR TopFailM = TOPN(1, VALUES('india vw_payment_details'[payment_method]), [Failure Rate], DESC, 'india vw_payment_details'[payment_method], ASC) RETURN CONCATENATEX(TopFailM, 'india vw_payment_details'[payment_method], ", ") & " has the highest risk with " & FORMAT(CALCULATE([Failure Rate], KEEPFILTERS(TopFailM)), "0.0%") & " failure rate."

\tmeasure 'Insight Highest Failure State' = VAR TopFailS = TOPN(1, VALUES('india vw_payment_details'[region_state]), [Failed Transactions], DESC, 'india vw_payment_details'[region_state], ASC) RETURN CONCATENATEX(TopFailS, 'india vw_payment_details'[region_state], ", ") & " reports the most failed txns (" & FORMAT(DIVIDE(CALCULATE([Failed Transactions], KEEPFILTERS(TopFailS)), [Failed Transactions], 0), "0.0%") & ")."

\tmeasure 'Insight Success Health' = "Transaction success rate is " & FORMAT([Success Rate], "0.0%") & " (" & FORMAT([Successful Transactions], "#,0") & " txns)."

\tmeasure 'SQL Insert Count' = MAX('india vw_db_ops_monitor'[india_insert_count])
\t\tformatString: #,0

\tmeasure 'SQL Update Count' = MAX('india vw_db_ops_monitor'[india_update_count])
\t\tformatString: #,0

\tmeasure 'SQL Delete Count' = MAX('india vw_db_ops_monitor'[india_delete_count])
\t\tformatString: #,0

\tmeasure 'Latest Payment Ref' = MAX('india vw_db_ops_monitor'[latest_payment_ref])

\tmeasure 'Latest SQL Operation' = MAX('india vw_db_ops_monitor'[latest_sql_op])

\tcolumn anchor_id
\t\tdataType: int64
\t\tisHidden
\t\tsourceColumn: anchor_id

\tpartition _Measures = m
\t\tmode: directQuery
\t\tsource =
\t\t\tlet
\t\t\t    Source = Sql.Database(SqlServerHost, SqlDatabaseName),
\t\t\t    tbl = Source{[Schema="dbo",Item="vw_measure_anchor"]}[Data]
\t\t\tin
\t\t\t    tbl
"""

TABLE_SCHEMAS: dict[str, tuple[str, str, list[tuple[str, str]]]] = {
    "india vw_payment_details": (
        "india",
        "vw_payment_details",
        [
            ("payment_id", "int64"),
            ("payment_ref", "string"),
            ("customer_name", "string"),
            ("customer_email", "string"),
            ("merchant_code", "string"),
            ("merchant_name", "string"),
            ("business_type", "string"),
            ("gateway_name", "string"),
            ("provider_type", "string"),
            ("payment_method", "string"),
            ("region_state", "string"),
            ("region_state_india", "string"),
            ("zone_name", "string"),
            ("amount_inr", "double"),
            ("fee_inr", "double"),
            ("net_settlement_inr", "double"),
            ("status", "string"),
            ("risk_score", "int64"),
            ("failure_reason", "string"),
            ("is_blocked", "boolean"),
            ("risk_band", "string"),
            ("payment_date", "dateTime"),
            ("days_ago", "int64"),
            ("created_at", "dateTime"),
            ("updated_at", "dateTime"),
        ],
    ),
    "india dim_date": (
        "india",
        "dim_date",
        [
            ("date_key", "int64"),
            ("full_date", "dateTime"),
            ("year_num", "int64"),
            ("month_num", "int64"),
            ("month_name", "string"),
            ("quarter_num", "int64"),
            ("fy_label", "string"),
        ],
    ),
    "india vw_db_ops_monitor": (
        "india",
        "vw_db_ops_monitor",
        [
            ("india_insert_count", "int64"),
            ("india_update_count", "int64"),
            ("india_delete_count", "int64"),
            ("latest_payment_ref", "string"),
            ("latest_amount_inr", "double"),
            ("latest_status", "string"),
            ("latest_sql_op", "string"),
            ("latest_op_ts", "dateTime"),
        ],
    ),
    "india vw_period_options": (
        "india",
        "vw_period_options",
        [
            ("period_label", "string"),
            ("days_back", "int64"),
            ("sort_order", "int64"),
        ],
    ),
    "sql_ops_log": (
        "dbo",
        "sql_ops_log",
        [
            ("op_id", "int64"),
            ("executed_ts", "dateTime"),
            ("op_type", "string"),
            ("target_object", "string"),
            ("rows_affected", "int64"),
            ("duration_ms", "double"),
            ("logical_reads", "int64"),
            ("channel", "string"),
            ("sql_snippet", "string"),
        ],
    ),
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def write_json(path: Path, obj: dict) -> None:
    write_text(path, json.dumps(obj, indent=2))


def write_tmdl(pbip_dir: Path | None = None, model_dir: Path | None = None) -> None:
    """Write .pbip, SemanticModel metadata, DirectQuery TMDLs, and dax_measures.txt."""
    p_dir = pbip_dir or PBIP_DIR
    m_dir = model_dir or (p_dir / "FinPay_Dashboard.SemanticModel")
    def_dir = m_dir / "definition"
    tables_dir = def_dir / "tables"

    write_json(
        p_dir / "FinPay_Dashboard.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "FinPay_Dashboard.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    write_json(
        m_dir / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "SemanticModel", "displayName": "FinPay_Dashboard"},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, "finpay://SemanticModel/FinPay_Dashboard"))},
        },
    )
    write_text(m_dir / "definition.pbism", json.dumps({"version": "4.0", "settings": {}}, indent=2))
    write_text(def_dir / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    write_text(
        def_dir / "expressions.tmdl",
        'expression SqlServerHost = "127.0.0.1,1433" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\n'
        'expression SqlDatabaseName = "FinTechOpsDB" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n',
    )

    tables = [
        "_Measures",
        "india vw_payment_details",
        "india dim_date",
        "india vw_db_ops_monitor",
        "india vw_period_options",
        "sql_ops_log",
    ]
    model_txt = (
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n\n"
        + "\n".join(f"ref table '{t}'" if " " in t else f"ref table {t}" for t in tables)
        + "\n"
    )
    write_text(def_dir / "model.tmdl", model_txt)

    write_text(
        def_dir / "relationships.tmdl",
        "relationship r_pay_date\n"
        "\tfromColumn: 'india vw_payment_details'.payment_date\n"
        "\ttoColumn: 'india dim_date'.full_date\n",
    )

    write_text(tables_dir / "_Measures.tmdl", DAX_MEASURES_TMDL)
    write_text(p_dir / "dax_measures.txt", DAX_MEASURES_TMDL)

    for tbl, (schema_name, item_name, cols) in TABLE_SCHEMAS.items():
        qname = f"'{tbl}'" if " " in tbl else tbl
        lines = [f"table {qname}", ""]
        for col, dtype in cols:
            lines.extend([f"\tcolumn {col}", f"\t\tdataType: {dtype}"])
            if col in {"region_state", "region_state_india"}:
                lines.append("\t\tdataCategory: StateOrProvince")
            if tbl == "india vw_period_options" and col == "period_label":
                lines.append("\t\tsortByColumn: sort_order")
            lines.extend([f"\t\tsourceColumn: {col}", ""])

        if tbl == "india vw_payment_details":
            m_lines = [
                f"\tpartition {qname} = m",
                "\t\tmode: directQuery",
                "\t\tsource =",
                "\t\t\tlet",
                "\t\t\t    Source = Sql.Database(SqlServerHost, SqlDatabaseName),",
                f'\t\t\t    tbl = Source{{[Schema="{schema_name}",Item="{item_name}"]}}[Data],',
                '\t\t\t    withIndia = Table.AddColumn(tbl, "region_state_india", each [region_state] & ", India", type text)',
                "\t\t\tin",
                "\t\t\t    withIndia",
                "",
            ]
        else:
            m_lines = [
                f"\tpartition {qname} = m",
                "\t\tmode: directQuery",
                "\t\tsource =",
                "\t\t\tlet",
                "\t\t\t    Source = Sql.Database(SqlServerHost, SqlDatabaseName),",
                f'\t\t\t    tbl = Source{{[Schema="{schema_name}",Item="{item_name}"]}}[Data]',
                "\t\t\tin",
                "\t\t\t    tbl",
                "",
            ]
        lines.extend(m_lines)
        write_text(tables_dir / f"{tbl}.tmdl", "\n".join(lines))

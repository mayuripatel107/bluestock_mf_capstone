-- Q1: Top 5 fund houses by latest AUM
SELECT fund_house, aum_crore FROM fact_aum WHERE date = (SELECT MAX(date) FROM fact_aum) ORDER BY aum_crore DESC LIMIT 5;
-- Q2: Average monthly NAV of SBI Bluechip (119551)
SELECT substr(date,1,7) AS month, ROUND(AVG(nav),2) AS avg_nav FROM fact_nav WHERE amfi_code='119551' GROUP BY 1 ORDER BY 1 LIMIT 12;
-- Q3: SIP inflow year-on-year growth
SELECT month, sip_inflow_crore, ROUND(sip_inflow_crore*100.0/LAG(sip_inflow_crore,12) OVER (ORDER BY month)-100,2) AS yoy_pct FROM fact_sip_industry ORDER BY month DESC LIMIT 12;
-- Q4: Transaction value by state (Rs crore)
SELECT state, COUNT(*) AS n, ROUND(SUM(amount_inr)/1e7,2) AS amount_cr FROM fact_transactions GROUP BY state ORDER BY amount_cr DESC;
-- Q5: Funds with expense ratio below 1 percent
SELECT scheme_name, expense_ratio_pct FROM dim_fund WHERE expense_ratio_pct < 1 ORDER BY expense_ratio_pct;
-- Q6: Average SIP amount by age group
SELECT age_group, ROUND(AVG(amount_inr)) AS avg_sip FROM fact_transactions WHERE transaction_type='SIP' GROUP BY age_group ORDER BY age_group;
-- Q7: Top 5 funds by Sharpe ratio
SELECT f.scheme_name, f.category, p.sharpe_ratio FROM fact_performance p JOIN dim_fund f USING (amfi_code) ORDER BY p.sharpe_ratio DESC LIMIT 5;
-- Q8: Value split by transaction type
SELECT transaction_type, ROUND(SUM(amount_inr)/1e7,2) AS amount_cr, ROUND(100.0*SUM(amount_inr)/(SELECT SUM(amount_inr) FROM fact_transactions),1) AS pct FROM fact_transactions GROUP BY 1;
-- Q9: Sector weights across equity portfolios
SELECT sector, ROUND(SUM(weight_pct),1) AS total_weight FROM fact_portfolio GROUP BY sector ORDER BY total_weight DESC;
-- Q10: T30 vs B30 contribution
SELECT city_tier, ROUND(SUM(amount_inr)/1e7,2) AS amount_cr, ROUND(100.0*SUM(amount_inr)/(SELECT SUM(amount_inr) FROM fact_transactions),1) AS pct FROM fact_transactions GROUP BY 1;

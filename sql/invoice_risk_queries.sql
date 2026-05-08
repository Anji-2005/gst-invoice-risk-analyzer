-- Total Invoice Value
SELECT 
    ROUND(SUM(total_amount), 2) AS total_invoice_value,
    COUNT(*) AS total_invoices
FROM invoices;

-- Risk Level Summary
SELECT 
    risk_level,
    COUNT(*) AS invoice_count,
    ROUND(SUM(total_amount), 2) AS total_value,
    ROUND(AVG(risk_score), 2) AS average_risk_score
FROM invoices
GROUP BY risk_level;

-- Top Risky Vendors
SELECT 
    vendor_id,
    vendor_name,
    COUNT(*) AS total_invoices,
    ROUND(AVG(risk_score), 2) AS average_risk_score
FROM invoices
GROUP BY vendor_id, vendor_name
ORDER BY average_risk_score DESC
LIMIT 10;
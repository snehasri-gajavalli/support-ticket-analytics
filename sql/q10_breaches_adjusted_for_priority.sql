-- Expected breaches = what a type would have if each ticket breached at its priority's overall rate.
WITH judged AS (
    SELECT issue_type, priority, (ticket_sla = 'Breached') AS b
    FROM v_ticket_sla WHERE ticket_sla IN ('Met', 'Breached')
), rates AS (SELECT priority, AVG(b) AS rate FROM judged GROUP BY priority)
SELECT issue_type, SUM(b) AS actual_breaches, ROUND(SUM(rate), 1) AS expected_breaches,
    ROUND(SUM(b) / NULLIF(SUM(rate), 0), 3) AS actual_vs_expected
FROM judged JOIN rates USING (priority)
GROUP BY issue_type ORDER BY actual_vs_expected DESC;

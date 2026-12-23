-- Compliance = Met / (Met + Breached). Pending and Not measurable stay visible but outside the ratio.
WITH legs AS (
    SELECT priority, 'Response' AS sla, response_sla AS result FROM v_ticket_sla
    UNION ALL SELECT priority, 'Resolution', resolution_sla FROM v_ticket_sla
    UNION ALL SELECT priority, 'Ticket (either)', ticket_sla FROM v_ticket_sla
), both_levels AS (
    SELECT * FROM legs UNION ALL SELECT 'All', sla, result FROM legs
)
SELECT priority, sla,
    SUM(result = 'Met') AS met,
    SUM(result = 'Breached') AS breached,
    SUM(result = 'Pending') AS pending,
    SUM(result = 'Not measurable') AS not_measurable,
    ROUND(100.0 * SUM(result = 'Met') / NULLIF(SUM(result IN ('Met', 'Breached')), 0), 2) AS compliance_pct
FROM both_levels
GROUP BY priority, sla
ORDER BY sla, priority;

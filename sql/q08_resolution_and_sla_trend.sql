-- Resolution time and resolution SLA compliance, by the period in which tickets were resolved.
WITH r AS (
    SELECT p.period, t.resolution_hours AS h, t.resolution_sla,
        ROW_NUMBER() OVER (PARTITION BY p.period ORDER BY t.resolution_hours) AS rn,
        COUNT(*) OVER (PARTITION BY p.period) AS n
    FROM periods p JOIN v_ticket_sla t ON t.resolved_at >= p.start_date AND t.resolved_at < p.end_date
)
SELECT period, COUNT(*) AS resolved_tickets, ROUND(AVG(h), 2) AS avg_resolution_hours,
    ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN h END), 2) AS median_resolution_hours,
    ROUND(100.0 * SUM(resolution_sla = 'Met') / NULLIF(SUM(resolution_sla IN ('Met', 'Breached')), 0), 2) AS resolution_compliance_pct
FROM r GROUP BY period ORDER BY period;

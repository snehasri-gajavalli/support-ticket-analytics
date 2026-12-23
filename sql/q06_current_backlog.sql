-- Tickets still open at the as-of time, and how many are already past the resolution target.
SELECT issue_type, priority, COUNT(*) AS open_tickets,
    SUM(resolution_sla = 'Breached') AS open_past_resolution_target,
    ROUND(AVG(open_age_hours), 1) AS avg_open_age_hours,
    ROUND(MAX(open_age_hours), 1) AS oldest_open_hours
FROM v_ticket_sla WHERE is_open = 1
GROUP BY issue_type, priority ORDER BY open_tickets DESC, issue_type, priority;

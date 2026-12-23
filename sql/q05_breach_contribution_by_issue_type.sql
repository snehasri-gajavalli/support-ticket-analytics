-- Which issue type contributes most to SLA breaches?
-- index_vs_volume = share of breaches / share of judged tickets. Near 1 means volume explains it.
WITH g AS (
    SELECT issue_type, COUNT(*) AS judged, SUM(ticket_sla = 'Breached') AS breaches
    FROM v_ticket_sla WHERE ticket_sla IN ('Met', 'Breached') GROUP BY issue_type
)
SELECT RANK() OVER (ORDER BY breaches DESC) AS breach_rank, issue_type, judged AS judged_tickets, breaches,
    ROUND(100.0 * breaches / NULLIF(SUM(breaches) OVER (), 0), 2) AS share_of_breaches_pct,
    ROUND(100.0 * judged / SUM(judged) OVER (), 2) AS share_of_judged_tickets_pct,
    ROUND(100.0 * breaches / judged, 2) AS breach_rate_pct,
    ROUND((1.0 * breaches / NULLIF(SUM(breaches) OVER (), 0)) / (1.0 * judged / SUM(judged) OVER ()), 3) AS index_vs_volume
FROM g ORDER BY breaches DESC, issue_type;

-- Does the answer depend on the targets? Every target is multiplied by target_factor.
WITH g AS (
    SELECT factor, issue_type, SUM(ticket_sla = 'Breached') AS breaches
    FROM v_sla_scenario WHERE ticket_sla IN ('Met', 'Breached') GROUP BY factor, issue_type
)
SELECT factor AS target_factor, issue_type, breaches,
    ROUND(100.0 * breaches / NULLIF(SUM(breaches) OVER (PARTITION BY factor), 0), 2) AS share_of_breaches_pct,
    RANK() OVER (PARTITION BY factor ORDER BY breaches DESC) AS breach_rank
FROM g ORDER BY factor, breach_rank, issue_type;

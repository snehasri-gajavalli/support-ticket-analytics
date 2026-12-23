-- The same metrics for each issue type and priority pair. Watch for small counts.
WITH ranked AS (
    SELECT issue_type, priority, metric, value,
           ROW_NUMBER() OVER (PARTITION BY issue_type, priority, metric ORDER BY value) AS rn,
           COUNT(*)     OVER (PARTITION BY issue_type, priority, metric)                AS n
    FROM v_metric_long
)
SELECT issue_type, priority,
    MAX(CASE WHEN metric = 'ticket'     THEN n END) AS tickets,
    MAX(CASE WHEN metric = 'response'   THEN n END) AS response_measured,
    ROUND(AVG(CASE WHEN metric = 'response'   THEN value END), 2) AS avg_response_hours,
    ROUND(AVG(CASE WHEN metric = 'response'   AND rn IN ((n + 1) / 2, (n + 2) / 2) THEN value END), 2) AS median_response_hours,
    MAX(CASE WHEN metric = 'resolution' THEN n END) AS resolution_measured,
    ROUND(AVG(CASE WHEN metric = 'resolution' THEN value END), 2) AS avg_resolution_hours,
    ROUND(AVG(CASE WHEN metric = 'resolution' AND rn IN ((n + 1) / 2, (n + 2) / 2) THEN value END), 2) AS median_resolution_hours,
    MAX(CASE WHEN metric = 'csat'       THEN n END) AS rated_tickets,
    ROUND(AVG(CASE WHEN metric = 'csat'       THEN value END), 2) AS avg_satisfaction
FROM ranked
GROUP BY issue_type, priority
ORDER BY issue_type, priority;

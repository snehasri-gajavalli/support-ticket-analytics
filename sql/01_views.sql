-- SLA status of every ticket, at each target multiplier in sla_scenarios.
-- Met / Breached: outcome known.  Pending: still open and inside target.
-- Not measurable: a time or the priority is missing or unusable.
CREATE VIEW v_sla_scenario AS
WITH base AS (
    SELECT t.*, s.factor, r.clock_basis,
           p.response_target_hours   * s.factor AS response_target,
           p.resolution_target_hours * s.factor AS resolution_target,
           CASE WHEN t.is_open = 1
                THEN (julianday(r.as_of) - julianday(t.clock_start)) * 24 END AS open_age_hours
    FROM tickets t
    CROSS JOIN sla_scenarios s
    CROSS JOIN run_info r
    LEFT JOIN sla_targets p ON p.priority = t.priority
), legs AS (
    SELECT *,
        CASE
            WHEN response_target IS NULL THEN 'Not measurable'
            WHEN response_hours <= response_target THEN 'Met'
            WHEN response_hours >  response_target THEN 'Breached'
            WHEN clock_basis = 'created' AND is_open = 1 AND response_unusable = 0
                 AND open_age_hours >  response_target THEN 'Breached'
            WHEN clock_basis = 'created' AND is_open = 1 AND response_unusable = 0
                 AND open_age_hours <= response_target THEN 'Pending'
            ELSE 'Not measurable'
        END AS response_sla,
        CASE
            WHEN resolution_target IS NULL THEN 'Not measurable'
            WHEN resolution_hours <= resolution_target THEN 'Met'
            WHEN resolution_hours >  resolution_target THEN 'Breached'
            WHEN open_age_hours   >  resolution_target THEN 'Breached'
            WHEN open_age_hours   <= resolution_target THEN 'Pending'
            ELSE 'Not measurable'
        END AS resolution_sla
    FROM base
)
SELECT *,
    CASE
        WHEN 'Breached' IN (response_sla, resolution_sla) THEN 'Breached'
        WHEN 'Pending'  IN (response_sla, resolution_sla) THEN 'Pending'
        WHEN resolution_sla = 'Met' THEN 'Met'
        ELSE 'Not measurable'
    END AS ticket_sla
FROM legs;

CREATE VIEW v_ticket_sla AS SELECT * FROM v_sla_scenario WHERE factor = 1.0;

-- One row per ticket per metric. Lets one query do averages and medians.
CREATE VIEW v_metric_long AS
SELECT ticket_id, issue_type, priority, 'ticket' AS metric, 1.0 AS value FROM tickets
UNION ALL SELECT ticket_id, issue_type, priority, 'response',   response_hours   FROM tickets WHERE response_hours   IS NOT NULL
UNION ALL SELECT ticket_id, issue_type, priority, 'resolution', resolution_hours FROM tickets WHERE resolution_hours IS NOT NULL
UNION ALL SELECT ticket_id, issue_type, priority, 'csat',       satisfaction     FROM tickets WHERE satisfaction     IS NOT NULL;

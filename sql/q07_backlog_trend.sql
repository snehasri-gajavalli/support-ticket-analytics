-- Tickets open at the end of each period. Closed tickets with no usable resolution time are left out.
SELECT p.period,
    SUM(t.clock_start >= p.start_date) AS opened,
    SUM(COALESCE(t.resolved_at >= p.start_date AND t.resolved_at < p.end_date, 0)) AS resolved,
    SUM(t.resolved_at IS NULL OR t.resolved_at >= p.end_date) AS backlog_at_end
FROM periods p JOIN tickets t
  ON t.clock_start < p.end_date AND (t.is_open = 1 OR t.resolved_at IS NOT NULL)
GROUP BY p.period ORDER BY p.period;

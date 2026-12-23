DROP VIEW IF EXISTS v_metric_long;
DROP VIEW IF EXISTS v_ticket_sla;
DROP VIEW IF EXISTS v_sla_scenario;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS sla_targets;
DROP TABLE IF EXISTS sla_scenarios;
DROP TABLE IF EXISTS periods;
DROP TABLE IF EXISTS run_info;
DROP TABLE IF EXISTS cleaning_log;

CREATE TABLE tickets (
    ticket_id         TEXT PRIMARY KEY,
    issue_type        TEXT NOT NULL,
    priority          TEXT NOT NULL,
    status            TEXT NOT NULL,
    channel           TEXT NOT NULL,
    is_open           INTEGER NOT NULL CHECK (is_open IN (0, 1)),
    created_at        TEXT,
    first_response_at TEXT,
    resolved_at       TEXT,
    clock_start       TEXT,              -- moment the SLA clock starts
    response_hours    REAL CHECK (response_hours >= 0),
    resolution_hours  REAL CHECK (resolution_hours >= 0),
    response_unusable INTEGER NOT NULL,  -- 1 = a response is recorded but its time is not usable
    satisfaction      REAL CHECK (satisfaction BETWEEN 1 AND 5)
);
CREATE INDEX ix_tickets_issue ON tickets (issue_type, priority);

CREATE TABLE sla_targets (
    priority TEXT PRIMARY KEY,
    sort_order INTEGER NOT NULL,
    response_target_hours REAL NOT NULL,
    resolution_target_hours REAL NOT NULL
);
CREATE TABLE sla_scenarios (factor REAL PRIMARY KEY);   -- 1.0 = the real targets
CREATE TABLE periods (period TEXT PRIMARY KEY, start_date TEXT, end_date TEXT);  -- end is exclusive
CREATE TABLE run_info (as_of TEXT, clock_basis TEXT, grain TEXT, source_file TEXT, is_synthetic INTEGER);
CREATE TABLE cleaning_log (rule TEXT, rows INTEGER, action TEXT);

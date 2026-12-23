# Customer Support Ticket Analytics

An end-to-end analytics pipeline for support-ticket SLA performance. It cleans raw ticket data with **pandas**, loads it into **SQLite**, measures SLA compliance and breach drivers in **SQL**, and exports a star schema for a **Power BI** dashboard.

## Highlights

- **Single source of truth for SLA status.** One SQL view defines Met, Breached, Pending and Not measurable; every query and the Power BI model reuse it.
- **Honest handling of missing data.** Missing times, ratings and priorities are never imputed. If a file has no creation time, response SLA is reported as not measurable.
- **Volume-adjusted breach analysis.** Breach share is compared with ticket share, adjusted for priority mix, stress-tested against alternative SLA targets, and bootstrapped to check whether the leader is firm.
- **Validated.** Automated tests cover SLA boundaries, file layouts, and reconcile SQL results against independent pandas calculations.

> **Note on data.** `data/SYNTHETIC_sample_tickets.csv` is generated only to test the code; its issue types are random, so its rankings carry no meaning. The Kaggle dataset used for the demonstration also appears synthetic, so its findings demonstrate the method, not a real support team.

## Quick start

```bash
pip install -r requirements.txt
python run_all.py --input data/your_file.csv
python -m unittest discover tests -v
```

Results are written to `outputs/<input file name>/`. Read `findings.md` first, then `cleaning_log.csv`.

| Option | Effect |
|---|---|
| *(no `--input`)* | Runs the synthetic sample |
| `--dayfirst` | Reads `03/04/2025` as 3 April |
| `--as-of "2025-12-31 23:59"` | Time at which open tickets are aged (default: latest timestamp in the file) |

**Requirements:** Python 3.9+ and SQLite 3.25+ (window functions). If a column is not recognised, map it in `config.json`, e.g. `"column_map": {"created_at": "Date Raised"}`.

### Files without a creation time
The Kaggle "Customer Support Ticket Dataset" layout is one example. The pipeline reports response time as not measurable and runs the resolution clock from first response to resolution. It never substitutes the purchase date for the creation date. Describe these results as "first response to resolution", not full SLA compliance.

## SLA targets

| Priority | First response | Resolution |
|---|---|---|
| Critical | 1 h | 8 h |
| High | 4 h | 24 h |
| Medium | 8 h | 48 h |
| Low | 24 h | 72 h |

Targets are illustrative, in calendar hours, and were fixed before any data was examined. Query `q09` shows how conclusions change when they are scaled from 0.5x to 2x. Edit them in `config.json` only for a business reason, and document it.

## Project structure

| Path | Purpose |
|---|---|
| `run_all.py` | Runs every step; writes results and `findings.md` |
| `config.json` | SLA targets, column names, priority names, closed statuses |
| `src/clean.py` | Cleaning rules and cleaning log |
| `src/make_sample.py` | Synthetic test-data generator |
| `sql/00_schema.sql`, `sql/01_views.sql` | Tables, keys, checks, and the SLA status view |
| `sql/q01`–`q10` | Analysis queries (below) |
| `powerbi/measures.dax` | Full DAX measure set, including date and trend measures |
| `powerbi/measures_paste.dax` | The 17 measures used in the built dashboard |
| `powerbi/support_ticket_dashboard.pbix` | Finished three-page dashboard (Kaggle data) |
| `powerbi/DASHBOARD_STEPS.md` | How to build and check the dashboard |
| `tests/test_pipeline.py` | 10 tests: SLA edge cases, file layouts, SQL vs pandas |
| `outputs/<name>/` | `tickets.db`, query CSVs, `findings.md`, `cleaning_log.csv`, `powerbi_data/` |

## Analysis queries

| Query | Question |
|---|---|
| `q01` | Response, resolution and satisfaction by issue type |
| `q02` | The same by priority |
| `q03` | The same by issue type and priority together |
| `q04` | SLA compliance by priority: response, resolution, either |
| `q05` | Which issue type contributes most to breaches, and is that just volume? |
| `q06` | Current backlog and how much is past target |
| `q07` | Tickets opened, resolved and still open at each period end |
| `q08` | Resolution time and compliance trend by resolution date |
| `q09` | Does the `q05` answer hold under other targets? |
| `q10` | Does a type breach more than its priority mix predicts? |

## Metric definitions

| Metric | Definition |
|---|---|
| Response time | First response minus creation |
| Resolution time | Resolution minus creation |
| Met / Breached | At or under target / over target. An open ticket already past target is Breached |
| Pending | Open and still inside target |
| Not measurable | Priority or a required time is missing or impossible |
| Ticket breached | Response **or** resolution breached |
| SLA compliance | Met / (Met + Breached) |
| Share of breaches | A type's breaches / all breaches |
| Breach rate | A type's breaches / its judged tickets |
| Index vs volume | Share of breaches / share of judged tickets (≈1 means volume explains it) |
| Backlog | Tickets not closed at that moment |
| Satisfaction | Mean rating (1–5), rated tickets only |

## Data cleaning rules

- Removes exact duplicates and rows without a ticket ID; for a repeated ID, keeps the last row.
- Normalises spacing and case; maps priority aliases such as "urgent" or "P1".
- Blanks unreadable dates and ratings outside 1–5.
- Excludes impossible negative durations from metrics but keeps the ticket.
- Never imputes a missing time, rating or priority, and never modifies the input file.

## Results on the Kaggle dataset

Source: Kaggle *Customer Support Ticket Dataset* (`suraj520/customer-support-ticket-dataset`, 8,469 tickets). The raw file is not stored in this repo; download `customer_support_tickets.csv` into `data/` and run `python run_all.py --input data/customer_support_tickets.csv`. Precomputed results are in `outputs/customer_support_tickets/`.

- No creation time, so response SLA is not measurable; resolution runs from first response to resolution.
- Only 1,938 tickets receive a Met or Breached result: 1,270 met and 668 breached (**65.53% compliance**). 2,347 are pending and 4,184 are not measurable.
- **Technical issue** leads breaches at 22.31% (149 of 668), close to its 21.98% share of judged tickets, so volume explains most of it. Cancellation request is second at 21.71%. Technical issue stayed first in only 55% of 10,000 bootstrap resamples, so the lead may be chance.
- 5,700 tickets are open, of which 534 are past their resolution target (499 Critical).

## Limitations

- Hours are calendar hours: no weekends, business hours, or pauses while awaiting the customer.
- A ticket with one unusable time can still count as Breached on the other measure, but not as Met. When many tickets are not measurable, breach rate is somewhat overstated.
- Satisfaction reflects only customers who left a rating.
- Issue type is associated with breaches; this does not establish causation.
- The 17 measures in `measures_paste.dax` were run in Power BI and checked against the SQL and pandas output. The date and trend measures in `measures.dax` were not, because the Kaggle file spans only three days (31 May – 2 June 2023).
- The dashboard has three pages (Overview, Breach Drivers, Backlog and quality). `dim_date` is loaded but unused, and there is no trend page.

## Design notes

- **Why a view for SLA status?** Every query and Power BI share one definition, so numbers cannot drift apart.
- **Open tickets:** past target counts as Breached; inside target is Pending and excluded from the ratio. Looking only at closed tickets would hide the worst delays.
- **Median alongside mean:** a few very slow tickets inflate the mean; the median shows the typical ticket. SQLite lacks a built-in median, so it is computed with `ROW_NUMBER` and `COUNT` window functions.
- **Two date relationships:** tickets have a start date and a resolved date, but only one relationship can be active, so resolution measures switch with `USERELATIONSHIP`.
- **`REMOVEFILTERS` in Share of Breaches:** the denominator must cover all issue types even when one is selected; other slicers still apply.
- **Bootstrap:** breaches are resampled 10,000 times; if the leader changes often, the lead may be chance.

## Future improvements

- Business-hour clocks and pause-while-waiting-for-customer logic
- History tracking for reopened tickets
- A trend page in the dashboard, using data that spans a longer period

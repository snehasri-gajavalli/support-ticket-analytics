# Customer Support Ticket Analytics

Cleans support tickets with pandas, loads them into SQLite, measures SLA performance in SQL, and exports a star schema for Power BI.

> **The included data is synthetic.** `data/SYNTHETIC_sample_tickets.csv` was generated only to test the code. Issue type was drawn at random, independent of ticket times, so its rankings mean nothing. Do not put any number from `outputs/SYNTHETIC_sample/` on a resume. Run your own file first.

## Run it

```
pip install -r requirements.txt
python run_all.py --input data/your_file.csv
python -m unittest discover tests -v
```

- Results go to `outputs/<your file name>/`. **Read `findings.md` first**, then `cleaning_log.csv`.
- Leave out `--input` to run the synthetic sample.
- `--dayfirst` reads 03/04/2025 as 3 April. The cleaning log counts dates written with slashes.
- `--as-of "2025-12-31 23:59"` sets the time at which open tickets are aged. The default is the latest timestamp in the file.
- Needs SQLite 3.25 or later (window functions), which current Python versions include.

If a column is not recognised, name it in `config.json`, for example `"column_map": {"created_at": "Date Raised"}`.

### If your file has no creation time
The Kaggle "Customer Support Ticket Dataset" layout is an example. The code then reports response time as not measurable and runs the resolution clock from first response to resolution. It never treats the purchase date as the creation date. Describe those results as "first response to resolution", not full SLA compliance.

## SLA targets

| Priority | First response | Resolution |
|---|---|---|
| Critical | 1 h | 8 h |
| High | 4 h | 24 h |
| Medium | 8 h | 48 h |
| Low | 24 h | 72 h |

These are illustrative targets in calendar hours, not an industry standard. They were fixed before any data was seen and were not adjusted to reach a particular result. `q09` shows what happens if they are scaled from 0.5x to 2x. Change them in `config.json` only for a business reason, and say so.

## Files

| File | Purpose |
|---|---|
| `run_all.py` | Runs every step and writes results and `findings.md` |
| `config.json` | SLA targets, column names, priority names, closed statuses |
| `src/clean.py` | Cleaning rules and the cleaning log |
| `src/make_sample.py` | Generates the synthetic test data |
| `sql/00_schema.sql` | Tables, keys and checks |
| `sql/01_views.sql` | The single definition of Met, Breached, Pending and Not measurable |
| `sql/q01` to `q10` | Analysis queries, listed below |
| `powerbi/measures.dax` | Full DAX measure set, including date and trend measures |
| `powerbi/measures_paste.dax` | The 17 measures used in the built dashboard. Paste into DAX query view, then Update model |
| `powerbi/support_ticket_dashboard.pbix` | The finished dashboard (Kaggle data, three pages) |
| `powerbi/DASHBOARD_STEPS.md` | How to build and check the dashboard |
| `tests/test_pipeline.py` | 10 tests: SLA edges, file layouts, and SQL against separate pandas calculations |
| `outputs/<name>/tickets.db` | SQLite database; open it in DB Browser for SQLite |
| `outputs/<name>/powerbi_data/` | CSVs to load into Power BI |

## Queries

| Query | Question it answers |
|---|---|
| `q01` | Response, resolution and satisfaction by issue type |
| `q02` | The same by priority |
| `q03` | The same by issue type and priority together |
| `q04` | SLA compliance by priority: response, resolution and either |
| `q05` | **Which issue type contributes most to breaches, and is that just volume?** |
| `q06` | Current backlog and how much is past target |
| `q07` | Tickets opened, resolved and still open at each period end |
| `q08` | Resolution time and compliance trend by resolution date |
| `q09` | Does the `q05` answer change with other targets? |
| `q10` | Does a type breach more than its priority mix would predict? |

## Metrics

| Metric | Definition |
|---|---|
| Response time | First response minus creation |
| Resolution time | Resolution minus creation |
| Met / Breached | Time at or under target / over target. An open ticket already past target is Breached. |
| Pending | Open and still inside target |
| Not measurable | Priority or a needed time is missing or impossible |
| Ticket breached | Response **or** resolution breached |
| SLA compliance | Met / (Met + Breached) |
| Share of breaches | A type's breaches / all breaches |
| Breach rate | A type's breaches / its judged tickets |
| Index vs volume | Share of breaches / share of judged tickets. About 1 means volume explains it. |
| Backlog | Tickets not closed at that moment |
| Satisfaction | Average rating from 1 to 5, rated tickets only |

## Cleaning rules
- Removes exact duplicates and rows with no ticket ID. For a repeated ID, keeps the last row.
- Tidies spacing and capital letters, and maps priority names such as "urgent" or "P1".
- Blanks unreadable dates and ratings outside 1 to 5.
- Excludes impossible negative durations from metrics but keeps the ticket.
- Never fills in a missing time, rating or priority. Never changes the input file.

## Limits
- Hours are calendar hours: no weekends, business hours or pauses while waiting for the customer.
- A ticket with one unusable time can still count as Breached on the other, but not as Met. If many tickets are not measurable, the breach rate is somewhat overstated.
- Satisfaction covers only customers who left a rating.
- Issue type is associated with breaches; this does not prove it causes them.
- The 17 measures in `measures_paste.dax` were run in Power BI and checked against the SQL and pandas output. The date and trend measures in `measures.dax` were not, because the Kaggle file covers only three days (31 May to 2 June 2023).
- The built dashboard has three pages: Overview, Breach Drivers, and Backlog and quality. `dim_date` is loaded but unused, and there is no trend page.

## Results on the Kaggle dataset
Source: Kaggle "Customer Support Ticket Dataset" (8,469 tickets). The raw file is not stored in this repo. Download `customer_support_tickets.csv` from Kaggle (dataset `suraj520/customer-support-ticket-dataset`), put it in `data/`, and run `python run_all.py --input data/customer_support_tickets.csv`. Results are already in `outputs/customer_support_tickets/`. It looks synthetic, so treat the findings as a demonstration of the method, not of a real support team.

- No creation time, so response SLA is not measurable. Resolution runs from first response to resolution.
- Only 1,938 tickets get a Met or Breached result: 1,270 met, 668 breached (65.53% compliance). 2,347 are pending and 4,184 are not measurable.
- Technical issue is first for breaches at 22.31% (149 of 668), close to its 21.98% share of judged tickets, so volume explains most of it. Cancellation request is second at 21.71%. Technical issue stayed first in only 55% of 10,000 bootstrap resamples, so the lead could be chance.
- Open tickets: 5,700, of which 534 are past their resolution target, 499 of them Critical.
- An earlier claim that Technical issues cause 38% of breaches is not supported by this data.

## Likely interview questions

**What does the project do?**
It cleans raw tickets, stores them in SQL, judges each against response and resolution targets, and shows which issue types drive breaches in Power BI.

**How did you choose the SLA targets?**
They are illustrative and tighter for higher priorities. I fixed them before seeing results, then tested 0.5x to 2x to see whether the conclusion held.

**Which issue type contributes most to breaches?**
Answer from your own `findings.md`: give its share of breaches, its share of tickets, and whether first place is firm.

**A type has the most breaches. Is it the worst performer?**
Not necessarily; it may just have the most tickets. I compare breach rate and index vs volume, and `q10` adjusts for priority mix.

**How do you treat open tickets?**
Past target counts as breached. Inside target is pending and stays out of the ratio. Looking only at closed tickets would hide the worst delays.

**Why show the median as well as the average?**
A few very slow tickets pull the average up. The median shows the typical ticket.

**How did you get a median in SQLite?**
It has no built-in median in many builds, so I used `ROW_NUMBER` and `COUNT` window functions and averaged the middle one or two rows.

**Why use a view for SLA status?**
Every query and Power BI then use one definition, so numbers cannot drift apart.

**Why does the date table have two relationships?**
Tickets have a start date and a resolved date. Only one relationship can be active, so resolution measures switch with `USERELATIONSHIP`.

**Why use `REMOVEFILTERS` in Share of Breaches?**
The denominator must be all issue types, even when a row or slicer selects one. Other slicers still apply.

**What does the bootstrap show?**
I resample the breaches 10,000 times. If the leader changes often, the lead may be chance.

**How did you validate it?**
Automated tests check the boundaries, compare SQL with separate pandas calculations, and confirm totals reconcile.

**What would you improve?**
Business-hour clocks, pausing while waiting for the customer, and history for reopened tickets.

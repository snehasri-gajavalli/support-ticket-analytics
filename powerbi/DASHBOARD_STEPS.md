# Build the Power BI dashboard

Run `python run_all.py --input data/your_file.csv` first. The CSVs you need are in `outputs/<your file>/powerbi_data/`.

## 1. Load the data
1. In Power BI Desktop choose **Get data > Text/CSV** and load `fact_tickets`, `dim_priority`, `dim_issue_type` and `dim_date`.
2. Choose **Transform data** and check the types:
   - `start_date`, `resolved_date`, `dim_date[date]` and `month_start`: **Date**
   - hours, targets and `satisfaction`: **Decimal number**
   - `is_open`, `in_backlog_trend`, `sort_order`: **Whole number**
   - everything else: **Text**. Blanks stay blank; do not replace them with 0.
3. **Close & Apply**.

## 2. Build the model
In **Model view**, delete any relationships Power BI guessed, then create these. All are one-to-many with single-direction filtering.

| From (one) | To (many) | Active |
|---|---|---|
| dim_priority[priority] | fact_tickets[priority] | Yes |
| dim_issue_type[issue_type] | fact_tickets[issue_type] | Yes |
| dim_date[date] | fact_tickets[start_date] | Yes |
| dim_date[date] | fact_tickets[resolved_date] | **No** |

1. Select `dim_date`, choose **Mark as date table**, and pick `date`.
2. Select `dim_priority[priority]`, then **Sort by column > sort_order**.
3. If your file has only durations and no dates, skip `dim_date` and pages with trends.

## 3. Add the measures
Paste each block of `measures.dax` as a new measure, from top to bottom (later ones use earlier ones). Format names containing `%` as **Percentage**, 2 decimals.

## 4. Build the pages
Always take issue type, priority and dates from the `dim_` tables, not from `fact_tickets`.

**Page 1: Overview**
- Cards: Tickets, SLA Compliance %, SLA Breached, Open Tickets, Median Resolution Hours, Avg Satisfaction
- Clustered column: Response Compliance % and Resolution Compliance % by `dim_priority[priority]`
- Slicers: issue type, priority, `month_start`

**Page 2: Breach drivers**
- Bar chart: SLA Breached by issue type, sorted descending
- Clustered bar: Share of Breaches % beside Share of Judged Tickets % by issue type. This shows whether a type leads only because of volume.
- Matrix: issue type rows, priority columns, Breach Rate % values, with background colour scale
- Card: Top Breach Issue Type

**Page 3: Backlog and trends**
- Line: Backlog at Period End by `month_start`
- Line: Median and Avg Resolution Hours by Resolved Date, by `month_start`
- Line: Resolution Compliance % by Resolved Date, by `month_start`
- Matrix: Open Tickets and Open Past Resolution Target by issue type and priority

Use `date` in place of `month_start` when the file covers under 60 days.

**Page 4: Service quality**
- Matrix: issue type and priority rows; Median Response Hours, Median Resolution Hours, Avg Satisfaction, Rated Tickets
- Table: `dim_priority` targets, so readers see the rules

## 5. Check it against SQL
With all slicers cleared, these must match before you share the report:

| Power BI | SQL output |
|---|---|
| SLA Met, SLA Breached, SLA Compliance % | `q04`, row All / Ticket (either) |
| Share of Breaches % by issue type | `q05` |
| Open Tickets | `q06`, total |
| Backlog at Period End by month | `q07` |
| Avg and median hours by Resolved Date | `q08` |

If one differs, check the relationships and date types first.

# Findings

Source: `customer_support_tickets.csv`. As-of time: 2023-06-02 00:55:33.

> **No creation time in this file.** Response time cannot be measured. Resolution runs from first response to resolution, so this is not full SLA compliance.

## SLA results

| SLA | Met | Breached | Pending | Not measurable | Compliance |
|---|---|---|---|---|---|
| Resolution | 1270 | 668 | 2347 | 4184 | 65.53% |
| Response | 0 | 0 | 0 | 8469 | n/a |
| Ticket (either) | 1270 | 668 | 2347 | 4184 | 65.53% |

## Which issue type contributes most to breaches?

**Technical issue**: 149 of 668 breaches (22.31%). It makes up 21.98% of judged tickets.

In 10,000 bootstrap resamples it stayed first in 55%. **First place is not firm: the lead could be chance.**

| Issue type | Breaches | Share of breaches | 95% range | Share of tickets | Breach rate |
|---|---|---|---|---|---|
| Technical issue | 149 | 22.31% | 19.2 to 25.4% | 21.98% | 34.98% |
| Cancellation request | 145 | 21.71% | 18.7 to 24.9% | 19.66% | 38.06% |
| Refund request | 129 | 19.31% | 16.3 to 22.3% | 21.05% | 31.62% |
| Product inquiry | 126 | 18.86% | 15.9 to 21.9% | 18.47% | 35.20% |
| Billing inquiry | 119 | 17.81% | 15.0 to 20.7% | 18.83% | 32.60% |

## Check of the earlier 38% claim

Technical issues cause **22.31%** of breaches in this file; the earlier claim was 38%. **The claim is not supported by this file with these targets. Use the measured figure.**

## Share of breaches if every target is scaled

| Target factor | Billing inquiry | Cancellation request | Product inquiry | Refund request | Technical issue |
|---|---|---|---|---|---|
| 0.5x | 18.54% | 20.13% | 18.18% | 20.93% | 22.23% |
| 0.75x | 17.88% | 20.84% | 19.31% | 20.84% | 21.14% |
| 1x | 17.81% | 21.71% | 18.86% | 19.31% | 22.31% |
| 1.25x | 17.06% | 21.90% | 18.67% | 19.93% | 22.44% |
| 1.5x | 17.31% | 21.18% | 18.94% | 20.16% | 22.40% |
| 2x | 17.54% | 21.85% | 19.08% | 19.38% | 22.15% |

## Targets used (calendar hours, illustrative)

| Priority | Response | Resolution |
|---|---|---|
| Critical | 1 | 8 |
| High | 4 | 24 |
| Medium | 8 | 48 |
| Low | 24 | 72 |

## Columns read

| Field | Column in your file |
|---|---|
| ticket_id | Ticket ID |
| issue_type | Ticket Type |
| priority | Ticket Priority |
| status | Ticket Status |
| channel | Ticket Channel |
| first_response_at | First Response Time |
| resolved_at | Time to Resolution |
| satisfaction | Customer Satisfaction Rating |

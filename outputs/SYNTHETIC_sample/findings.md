# Findings

Source: `SYNTHETIC_sample_tickets.csv`. As-of time: 2025-12-31 20:27:00.

> **SYNTHETIC TEST DATA.** These numbers only show that the code works. They describe no real support team. Do not quote them.

## SLA results

| SLA | Met | Breached | Pending | Not measurable | Compliance |
|---|---|---|---|---|---|
| Resolution | 2113 | 844 | 13 | 30 | 71.46% |
| Response | 2412 | 574 | 1 | 13 | 80.78% |
| Ticket (either) | 1758 | 1202 | 13 | 27 | 59.39% |

## Which issue type contributes most to breaches?

**Cancellation request**: 262 of 1202 breaches (21.80%). It makes up 21.39% of judged tickets.

In 10,000 bootstrap resamples it stayed first in 45%. **First place is not firm: the lead could be chance.**

| Issue type | Breaches | Share of breaches | 95% range | Share of tickets | Breach rate |
|---|---|---|---|---|---|
| Cancellation request | 262 | 21.80% | 19.5 to 24.2% | 21.39% | 41.39% |
| Product inquiry | 259 | 21.55% | 19.2 to 24.0% | 20.91% | 41.84% |
| Refund request | 252 | 20.97% | 18.7 to 23.3% | 19.86% | 42.86% |
| Billing inquiry | 223 | 18.55% | 16.4 to 20.8% | 19.76% | 38.12% |
| Technical issue | 206 | 17.14% | 15.1 to 19.3% | 18.07% | 38.50% |

## Check of the earlier 38% claim

Technical issues cause **17.14%** of breaches in this file; the earlier claim was 38%. This file is synthetic, so it neither supports nor refutes the claim.

## Share of breaches if every target is scaled

| Target factor | Billing inquiry | Cancellation request | Product inquiry | Refund request | Technical issue |
|---|---|---|---|---|---|
| 0.5x | 19.76% | 21.52% | 21.40% | 19.64% | 17.68% |
| 0.75x | 18.55% | 21.53% | 21.08% | 20.18% | 18.66% |
| 1x | 18.55% | 21.80% | 21.55% | 20.97% | 17.14% |
| 1.25x | 18.33% | 21.67% | 20.60% | 21.55% | 17.86% |
| 1.5x | 17.14% | 22.32% | 20.36% | 21.25% | 18.93% |
| 2x | 17.92% | 22.58% | 21.15% | 21.15% | 17.20% |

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
| issue_type | Issue Type |
| priority | Priority |
| status | Status |
| channel | Channel |
| created_at | Created At |
| first_response_at | First Response At |
| resolved_at | Resolved At |
| satisfaction | Satisfaction |

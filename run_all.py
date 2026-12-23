"""Run everything: python run_all.py --input data/your_file.csv"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from clean import clean, read_raw          # noqa: E402
from make_sample import make_sample        # noqa: E402

SAMPLE = ROOT / "data" / "SYNTHETIC_sample_tickets.csv"
FACTORS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]


def build_periods(start, end):
    """Months for long files; days when the file covers under 60 days."""
    grain = "D" if (end - start).days < 60 else "M"
    p = pd.period_range(start, end, freq=grain)
    ends = (p + 1).to_timestamp()
    ends = ends.where(ends <= end.normalize() + pd.Timedelta(days=1), end.normalize() + pd.Timedelta(days=1))
    return grain, pd.DataFrame({"period": p.astype(str), "start_date": p.to_timestamp().strftime("%Y-%m-%d"),
                                "end_date": ends.strftime("%Y-%m-%d")})


def leader_check(breaches, n=10000, seed=0):
    """Bootstrap: how firm is first place, and the 95% range of each share?"""
    b = breaches.set_index("issue_type")["breaches"]
    total = int(b.sum())
    if total == 0:
        return None
    draws = np.random.default_rng(seed).multinomial(total, b / total, n)
    top = float((draws.argmax(axis=1) == int(b.to_numpy().argmax())).mean())
    lo, hi = np.percentile(draws / total * 100, [2.5, 97.5], axis=0)
    return top, {k: (l, h) for k, l, h in zip(b.index, lo, hi)}


def write_findings(path, res, info, cols, targets, claim):
    b = res["q05_breach_contribution_by_issue_type"]
    s = res["q04_sla_compliance_by_priority"].query("priority == 'All'")
    L = ["# Findings", "", f"Source: `{info['source_file']}`. As-of time: {info['as_of']}.", ""]
    if info["is_synthetic"]:
        L += ["> **SYNTHETIC TEST DATA.** These numbers only show that the code works. "
              "They describe no real support team. Do not quote them.", ""]
    if info["clock_basis"] == "first_response":
        L += ["> **No creation time in this file.** Response time cannot be measured. "
              "Resolution runs from first response to resolution, so this is not full SLA compliance.", ""]
    if info["clock_basis"] == "duration" and not info["as_of"]:
        L += ["> **Durations only.** There are no dates, so there are no trends and open tickets cannot be judged.", ""]
    L += ["## SLA results", "", "| SLA | Met | Breached | Pending | Not measurable | Compliance |", "|---|---|---|---|---|---|"]
    for r in s.itertuples():
        pct = "n/a" if pd.isna(r.compliance_pct) else f"{r.compliance_pct:.2f}%"
        L.append(f"| {r.sla} | {r.met} | {r.breached} | {r.pending} | {r.not_measurable} | {pct} |")
    L += ["", "## Which issue type contributes most to breaches?", ""]
    check = leader_check(b) if len(b) else None
    if check is None:
        L += ["No breaches could be measured."]
    else:
        top, ci = check
        lead = b.iloc[0]
        L += [f"**{lead.issue_type}**: {int(lead.breaches)} of {int(b.breaches.sum())} breaches "
              f"({lead.share_of_breaches_pct:.2f}%). It makes up {lead.share_of_judged_tickets_pct:.2f}% of judged tickets.", "",
              f"In 10,000 bootstrap resamples it stayed first in {top:.0%}. "
              + ("**Fewer than 30 breaches, so this is too little data to rank types.**" if b.breaches.sum() < 30
                 else "First place is firm." if top >= .95 else "**First place is not firm: the lead could be chance.**"), "",
              "| Issue type | Breaches | Share of breaches | 95% range | Share of tickets | Breach rate |", "|---|---|---|---|---|---|"]
        for r in b.itertuples():
            lo, hi = ci[r.issue_type]
            L.append(f"| {r.issue_type} | {r.breaches} | {r.share_of_breaches_pct:.2f}% | {lo:.1f} to {hi:.1f}% | "
                     f"{r.share_of_judged_tickets_pct:.2f}% | {r.breach_rate_pct:.2f}% |")
        tech = b[b.issue_type.str.contains("technical", case=False)]
        L += ["", f"## Check of the earlier {claim:g}% claim", ""]
        if len(tech):
            got = 100 * tech.breaches.sum() / b.breaches.sum()
            L += [f"Technical issues cause **{got:.2f}%** of breaches in this file; the earlier claim was {claim:g}%. "
                  + ("This file is synthetic, so it neither supports nor refutes the claim."
                     if info["is_synthetic"] else
                     ("The two agree to the nearest percent." if round(got) == round(claim) else
                      "**The claim is not supported by this file with these targets. Use the measured figure.**"))]
        else:
            L += ["No issue type in this file has 'technical' in its name, so the claim cannot be checked."]
        sens = res["q09_target_sensitivity"].pivot(index="target_factor", columns="issue_type", values="share_of_breaches_pct")
        L += ["", "## Share of breaches if every target is scaled", "",
              "| Target factor | " + " | ".join(sens.columns) + " |", "|---" * (len(sens.columns) + 1) + "|"]
        for f, row in sens.iterrows():
            L.append(f"| {f:g}x | " + " | ".join("n/a" if pd.isna(v) else f"{v:.2f}%" for v in row) + " |")
    L += ["", "## Targets used (calendar hours, illustrative)", "", "| Priority | Response | Resolution |", "|---|---|---|"]
    L += [f"| {p} | {t['response']} | {t['resolution']} |" for p, t in targets.items()]
    L += ["", "## Columns read", "", "| Field | Column in your file |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in cols.items()]
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def run(input_path, out_dir, cfg, as_of=None, dayfirst=False, claim=38.0):
    out = Path(out_dir)
    (out / "powerbi_data").mkdir(parents=True, exist_ok=True)
    df, log, basis, cols = clean(read_raw(input_path), cfg, dayfirst)
    # As-of: the latest timestamp in the file unless given. Today would inflate old backlogs.
    stamps = df[["created_at", "first_response_at", "resolved_at"]].stack()
    end = pd.Timestamp(as_of) if as_of else (stamps.max() if len(stamps) else pd.NaT)
    synthetic = df.ticket_id.str.startswith("SAMPLE-").mean() > .5
    grain, periods = ("", pd.DataFrame(columns=["period", "start_date", "end_date"]))
    if df.clock_start.notna().any():
        grain, periods = build_periods(df.clock_start.min(), end)
    info = {"as_of": None if pd.isna(end) else end.strftime("%Y-%m-%d %H:%M:%S"), "clock_basis": basis,
            "grain": grain, "source_file": Path(input_path).name, "is_synthetic": int(synthetic)}

    db = out / "tickets.db"
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript((ROOT / "sql" / "00_schema.sql").read_text())
    load = df.copy()
    for c in ("created_at", "first_response_at", "resolved_at", "clock_start"):
        load[c] = load[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    load.to_sql("tickets", con, if_exists="append", index=False)
    targets = cfg["sla_targets_hours"]
    pri = pd.DataFrame([(p, i, t["response"], t["resolution"]) for i, (p, t) in enumerate(targets.items(), 1)],
                       columns=["priority", "sort_order", "response_target_hours", "resolution_target_hours"])
    pri.to_sql("sla_targets", con, if_exists="append", index=False)
    pd.DataFrame({"factor": FACTORS}).to_sql("sla_scenarios", con, if_exists="append", index=False)
    periods.to_sql("periods", con, if_exists="append", index=False)
    pd.DataFrame([info]).to_sql("run_info", con, if_exists="append", index=False)
    log.to_sql("cleaning_log", con, if_exists="append", index=False)
    con.executescript((ROOT / "sql" / "01_views.sql").read_text())
    con.commit()

    res = {}
    for f in sorted((ROOT / "sql").glob("q*.sql")):
        res[f.stem] = pd.read_sql_query(f.read_text(), con)
        res[f.stem].to_csv(out / f"{f.stem}.csv", index=False)
    log.to_csv(out / "cleaning_log.csv", index=False)

    fact = pd.read_sql_query("""SELECT ticket_id, issue_type, priority, status, channel, is_open,
        date(clock_start) AS start_date, date(resolved_at) AS resolved_date, response_hours, resolution_hours,
        satisfaction, open_age_hours, response_sla, resolution_sla, ticket_sla,
        CASE WHEN clock_start IS NOT NULL AND (is_open = 1 OR resolved_at IS NOT NULL) THEN 1 ELSE 0 END AS in_backlog_trend
        FROM v_ticket_sla""", con)
    con.close()
    pbi = out / "powerbi_data"
    fact.to_csv(pbi / "fact_tickets.csv", index=False)
    if "Unknown" in set(df.priority):
        pri = pd.concat([pri, pd.DataFrame([{"priority": "Unknown", "sort_order": 99}])], ignore_index=True)
    pri.to_csv(pbi / "dim_priority.csv", index=False)
    pd.DataFrame({"issue_type": sorted(df.issue_type.unique())}).to_csv(pbi / "dim_issue_type.csv", index=False)
    days = pd.date_range(df.clock_start.min().normalize(), end.normalize()) if len(periods) else pd.DatetimeIndex([])
    pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "year": days.year,
                  "month_start": days.to_period("M").to_timestamp().strftime("%Y-%m-%d")}).to_csv(pbi / "dim_date.csv", index=False)
    write_findings(out / "findings.md", res, info, cols, targets, claim)
    return res, info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="CSV or Excel file; omit to use the synthetic sample")
    ap.add_argument("--as-of", help="time at which open tickets are aged, e.g. '2025-12-31 23:59'")
    ap.add_argument("--dayfirst", action="store_true", help="read 03/04/2025 as 3 April")
    a = ap.parse_args()
    if not a.input and not SAMPLE.exists():
        make_sample(SAMPLE)
    src = Path(a.input) if a.input else SAMPLE
    out = ROOT / "outputs" / ("SYNTHETIC_sample" if src.resolve() == SAMPLE.resolve() else src.stem)
    run(src, out, json.loads((ROOT / "config.json").read_text()), a.as_of, a.dayfirst)
    print((out / "findings.md").read_text(encoding="utf-8"))
    print(pd.read_csv(out / "cleaning_log.csv").to_string(index=False))
    print(f"\nAll results: {out}")

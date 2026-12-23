"""Run with: python -m unittest discover tests -v"""
import copy, hashlib, json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from make_sample import make_sample
from run_all import run

CFG = json.loads((ROOT / "config.json").read_text())
Q4, Q5 = "q04_sla_compliance_by_priority", "q05_breach_contribution_by_issue_type"


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name)
    def tearDown(self):
        self.t.cleanup()
    def go(self, df, cfg=CFG, name="in.csv", **k):
        p = self.d / name
        df.to_excel(p, index=False) if name.endswith("xlsx") else df.to_csv(p, index=False)
        res, info = run(p, self.d / "out", cfg, **k)
        fact = pd.read_csv(self.d / "out/powerbi_data/fact_tickets.csv").set_index("ticket_id")
        return res, info, fact


def tickets(rows):
    return pd.DataFrame(rows, columns=["Ticket ID", "Issue Type", "Priority", "Status",
                                       "Created At", "First Response At", "Resolved At"])


class TestRules(Base):
    def test_boundaries_and_open_tickets(self):
        c = "2025-01-01 00:00:00"
        _, _, f = self.go(tickets([
            ["on_target", "A", "Critical", "Closed", c, "2025-01-01 01:00:00", "2025-01-01 08:00:00"],
            ["resp_late", "A", "P1", "Closed", c, "2025-01-01 01:00:01", "2025-01-01 08:00:00"],
            ["res_late", "A", "urgent", "Resolved", c, "2025-01-01 00:30:00", "2025-01-01 08:00:01"],
            ["old_open", "A", "Critical", "Open", c, None, None],
            ["new_open", "A", "Low", "Open", "2025-01-01 12:00:00", None, None],
            ["bad_order", "A", "Low", "Closed", c, None, "2024-12-31 00:00:00"],
            ["no_priority", "A", None, "Closed", c, "2025-01-01 01:00:00", "2025-01-01 02:00:00"],
        ]), as_of="2025-01-01 20:00:00")
        self.assertEqual(f.ticket_sla.to_dict(), {
            "on_target": "Met", "resp_late": "Breached", "res_late": "Breached", "old_open": "Breached",
            "new_open": "Pending", "bad_order": "Not measurable", "no_priority": "Not measurable"})

    def test_kaggle_layout_does_not_invent_creation_time(self):
        df = pd.DataFrame({
            "Ticket ID": [1, 2, 3, 4], "Date of Purchase": ["2021-03-22"] * 4,
            "Ticket Type": ["Technical issue", "Refund request", "Technical issue", "Billing inquiry"],
            "Ticket Status": ["Closed", "Closed", "Open", "Pending Customer Response"],
            "Ticket Priority": ["Critical", "Low", "High", "Low"],
            "First Response Time": ["2023-06-01 00:00:00", "2023-06-01 12:00:00", None, "2023-06-01 10:00:00"],
            "Time to Resolution": ["2023-06-01 09:00:00", "2023-06-01 06:00:00", None, None],
            "Customer Satisfaction Rating": [3.0, 4.0, None, None]})
        res, info, f = self.go(df)
        self.assertEqual(info["clock_basis"], "first_response")
        self.assertTrue(f.response_hours.isna().all())
        self.assertTrue((f.response_sla == "Not measurable").all())
        self.assertEqual(f.ticket_sla.tolist(), ["Breached", "Not measurable", "Not measurable", "Pending"])

    def test_durations_only(self):
        res, info, f = self.go(pd.DataFrame({
            "id": [1, 2], "category": ["A", "B"], "priority": ["high", "high"],
            "response_time_hours": [1, 5], "resolution_time_hours": [2, 2]}))
        self.assertEqual(info["clock_basis"], "duration")
        self.assertEqual(f.ticket_sla.tolist(), ["Met", "Breached"])

    def test_unlabelled_numbers_are_refused(self):
        df = pd.DataFrame({"id": [1], "category": ["A"], "priority": ["high"], "resolved_at": [5]})
        with self.assertRaises(ValueError):
            self.go(df)

    def test_excel_and_dayfirst(self):
        df = tickets([["x", "A", "Low", "Closed", "03/04/2025 00:00", "03/04/2025 01:00", "04/04/2025 00:00"]])
        _, _, f = self.go(df, name="in.xlsx", dayfirst=True)
        self.assertEqual(f.resolution_hours.iloc[0], 24)
        self.assertEqual(f.start_date.iloc[0], "2025-04-03")


class TestSample(Base):
    def setUp(self):
        super().setUp()
        self.src = self.d / "s.csv"; make_sample(self.src)
        self.before = hashlib.sha256(self.src.read_bytes()).hexdigest()
        self.res, _ = run(self.src, self.d / "out", CFG)
        self.f = pd.read_csv(self.d / "out/powerbi_data/fact_tickets.csv")

    def test_input_is_never_changed(self):
        self.assertEqual(self.before, hashlib.sha256(self.src.read_bytes()).hexdigest())

    def test_sql_matches_separate_pandas_calculation(self):
        t = pd.DataFrame(CFG["sla_targets_hours"]).T
        f = self.f[self.f.priority != "Unknown"].copy()
        late_resp = f.response_hours > f.priority.map(t.response)
        late_res = f.resolution_hours.fillna(f.open_age_hours) > f.priority.map(t.resolution)
        # Open with no response at all: age counts against the response target.
        raw = pd.read_csv(self.src).drop_duplicates().set_index("Ticket ID")
        silent = f.ticket_id.map(raw["First Response At"]).isna() & (f.is_open == 1)
        late_resp |= silent & (f.open_age_hours > f.priority.map(t.response))
        want = f[late_resp | late_res].issue_type.value_counts().sort_index()
        got = self.res[Q5].set_index("issue_type").breaches.sort_index()
        self.assertEqual(want.to_dict(), got.to_dict())

    def test_medians_match_pandas(self):
        q = self.res["q01_performance_by_issue_type"].set_index("issue_type")
        want = self.f.groupby("issue_type")[["response_hours", "resolution_hours"]].median()
        np.testing.assert_allclose(q[["median_response_hours", "median_resolution_hours"]], want, atol=.0051)

    def test_totals_reconcile(self):
        a = self.res[Q4].query("priority == 'All'")
        self.assertTrue((a[["met", "breached", "pending", "not_measurable"]].sum(axis=1) == len(self.f)).all())
        self.assertAlmostEqual(self.res[Q5].share_of_breaches_pct.sum(), 100, delta=.05)
        one = self.res["q09_target_sensitivity"].query("target_factor == 1").set_index("issue_type").breaches
        self.assertEqual(one.to_dict(), self.res[Q5].set_index("issue_type").breaches.to_dict())
        self.assertEqual(self.res["q07_backlog_trend"].backlog_at_end.iloc[-1], self.f.is_open.sum())
        self.assertEqual(self.res["q08_resolution_and_sla_trend"].resolved_tickets.sum(), self.f.resolved_date.notna().sum())

    def test_dax_backlog_logic_matches_sql(self):
        """Repeats the DAX date filters in pandas. It does not run DAX itself."""
        f = self.f[self.f.in_backlog_trend == 1]
        d = pd.read_csv(self.d / "out/powerbi_data/dim_date.csv")
        for r, last in zip(self.res["q07_backlog_trend"].itertuples(), d.groupby("month_start").date.max()):
            n = ((f.start_date <= last) & (f.resolved_date.isna() | (f.resolved_date > last))).sum()
            self.assertEqual(n, r.backlog_at_end)


if __name__ == "__main__":
    unittest.main()

"""Create SYNTHETIC test data. It is not real support data.

Issue type is drawn independently of priority and of every duration, so no
issue type is built to breach more than another. Any ranking is random noise.
"""
from pathlib import Path
import numpy as np
import pandas as pd

TYPES = ["Technical issue", "Billing inquiry", "Refund request",
         "Product inquiry", "Cancellation request"]


def make_sample(path, n=3000, seed=42):
    rng = np.random.default_rng(seed)
    created = pd.Timestamp("2025-01-01") + pd.to_timedelta(
        np.sort(rng.integers(0, 365 * 24 * 60, n)), unit="min")
    priority = rng.choice(["Critical", "High", "Medium", "Low"], n, p=[.1, .25, .4, .25])
    median_resp = pd.Series(priority).map({"Critical": .6, "High": 2.2, "Medium": 4.5, "Low": 11}).to_numpy()
    median_work = pd.Series(priority).map({"Critical": 5, "High": 14, "Medium": 27, "Low": 38}).to_numpy()
    resp_h = median_resp * rng.lognormal(0, .7, n)
    responded = created + pd.to_timedelta((resp_h * 60).round(), unit="min")
    resolved = responded + pd.to_timedelta((median_work * rng.lognormal(0, .7, n) * 60).round(), unit="min")
    cutoff = pd.Timestamp("2026-01-01")
    abandoned = rng.random(n) < .03
    is_open = (resolved > cutoff) | abandoned
    df = pd.DataFrame({
        "Ticket ID": [f"SAMPLE-{i:05d}" for i in range(1, n + 1)],
        "Issue Type": rng.choice(TYPES, n),
        "Priority": priority,
        "Status": np.where(is_open, "Open", "Closed"),
        "Channel": rng.choice(["Email", "Chat", "Phone", "Social media"], n),
        "Created At": created,
        "First Response At": pd.Series(responded).where(responded <= cutoff),
        "Resolved At": pd.Series(resolved).where(~is_open),
        "Satisfaction": pd.Series(rng.integers(1, 6, n).astype(float)).where(
            ~is_open & (rng.random(n) < .7)),
    })
    for c in ("Created At", "First Response At", "Resolved At"):
        df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    # Deliberate dirt, so that every cleaning rule has something to catch.
    df["Issue Type"] = df["Issue Type"].astype(object)
    pick = rng.permutation(np.flatnonzero(~is_open))
    df.loc[pick[:40], "Issue Type"] = df.loc[pick[:40], "Issue Type"].str.upper() + "  "
    df.loc[pick[40:70], "Priority"] = df.loc[pick[40:70], "Priority"].str.lower()
    df.loc[pick[70:78], "Priority"] = None
    df.loc[pick[78:90], "Resolved At"] = "2024-12-01 00:00:00"   # before creation
    df.loc[pick[90:100], "Resolved At"] = None                   # closed, no time
    df.loc[pick[100:105], "First Response At"] = "not a date"
    df.loc[pick[105:110], "Satisfaction"] = 9
    df = pd.concat([df, df.iloc[pick[110:135]]], ignore_index=True)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


if __name__ == "__main__":
    make_sample(Path(__file__).parents[1] / "data" / "SYNTHETIC_sample_tickets.csv")

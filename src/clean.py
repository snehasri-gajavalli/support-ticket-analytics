"""Clean a raw ticket table. Nothing is imputed, and every rule logs its count."""
import re
import pandas as pd

TIMES = ["created_at", "first_response_at", "resolved_at"]
REQUIRED = ["ticket_id", "issue_type", "priority"]


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def read_raw(path):
    path = str(path)
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path, dtype=object)
    try:
        return pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, dtype=str, encoding="cp1252")


def map_columns(raw, cfg):
    """Return {standard name: source column}. config.json column_map wins."""
    by_snake = {}
    for c in raw.columns:
        by_snake.setdefault(snake(c), c)
    found = {}
    for std, aliases in cfg["column_aliases"].items():
        manual = cfg["column_map"].get(std)
        if manual is not None:
            if manual not in raw.columns:
                raise ValueError(f"column_map: '{manual}' is not in the file")
            found[std] = manual
        else:
            hit = next((by_snake[a] for a in aliases if a in by_snake), None)
            if hit is not None:
                found[std] = hit
    missing = [c for c in REQUIRED if c not in found]
    if missing:
        raise ValueError(f"Could not find {missing}. Columns are {list(raw.columns)}. "
                         "Set them in column_map in config.json.")
    if not {"resolved_at", "resolution_hours"} & set(found):
        raise ValueError("No resolution time column found. Set resolved_at or "
                         "resolution_hours in column_map in config.json.")
    return found


def clean(raw, cfg, dayfirst=False):
    log = []

    def note(rule, count, action):
        log.append({"rule": rule, "rows": int(count), "action": action})

    cols = map_columns(raw, cfg)
    df = pd.DataFrame({std: raw[src] for std, src in cols.items()})
    note("raw_rows", len(df), "read")
    for c in df.columns:
        if c not in TIMES:
            df[c] = df[c].map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else None)
            df[c] = df[c].replace("", None)

    dup = df.duplicated()
    df = df[~dup]
    note("exact_duplicates", dup.sum(), "removed")
    no_id = df["ticket_id"].isna()
    df = df[~no_id]
    note("missing_ticket_id", no_id.sum(), "removed")
    dup = df["ticket_id"].duplicated(keep="last")
    df = df[~dup].reset_index(drop=True)
    note("repeated_ticket_id", dup.sum(), "removed, last row kept")

    df["issue_type"] = df["issue_type"].str.capitalize()
    note("missing_issue_type", df["issue_type"].isna().sum(), "labelled Unknown")
    df["issue_type"] = df["issue_type"].fillna("Unknown")
    df["priority"] = df["priority"].str.lower().map(cfg["priority_map"])
    note("missing_or_unknown_priority", df["priority"].isna().sum(),
         "labelled Unknown, no SLA result")
    df["priority"] = df["priority"].fillna("Unknown")
    df["channel"] = df["channel"].fillna("Unknown") if "channel" in df else "Unknown"

    for c in TIMES:
        if c not in df:
            df[c] = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
            continue
        text = df[c].astype("string").str.strip().replace("", pd.NA)
        if len(text.dropna()) and text.dropna().str.fullmatch(r"\d+(\.\d+)?").mean() > .5:
            raise ValueError(f"'{cols[c]}' holds plain numbers, not timestamps. If it is a duration "
                             "in hours, map it to response_hours or resolution_hours in column_map.")
        parsed = pd.to_datetime(text, errors="coerce", format="mixed", dayfirst=dayfirst)
        note(f"unreadable_{c}", (parsed.isna() & text.notna()).sum(), "set to blank")
        note(f"slash_dates_{c}", text.str.contains("/", na=False).sum(),
             f"read as {'day' if dayfirst else 'month'} first; check this")
        df[c] = parsed.astype("datetime64[ns]")
        df[f"{c}_bad"] = parsed.isna() & text.notna()

    if "satisfaction" in df:
        score = pd.to_numeric(df["satisfaction"], errors="coerce")
        bad = df["satisfaction"].notna() & ~score.between(1, 5)
        note("satisfaction_outside_1_to_5", bad.sum(), "set to blank")
        df["satisfaction"] = score.where(score.between(1, 5))
    else:
        df["satisfaction"] = float("nan")

    # Which moment starts the clock? One rule for the whole file, never mixed.
    if "created_at" in cols:
        basis, start = "created", df["created_at"]
    elif "first_response_at" in cols and "resolved_at" in cols:
        basis, start = "first_response", df["first_response_at"]
    else:
        basis, start = "duration", df["created_at"]
    df["clock_start"] = start

    if "status" in df:
        closed = df["status"].str.lower().isin(cfg["closed_statuses"])
        note("missing_status", df["status"].isna().sum(), "treated as open")
        df["status"] = df["status"].str.capitalize().fillna("Unknown")
    else:
        done = df["resolved_at"].notna()
        if "resolution_hours" in df:
            done |= df["resolution_hours"].notna()
        closed = done
        df["status"] = closed.map({True: "Closed", False: "Open"})
    df["is_open"] = (~closed).astype(int)

    hours = lambda end: (end - start).dt.total_seconds() / 3600
    given = {}
    for c in ("response_hours", "resolution_hours"):
        given[c] = c in df
        if given[c]:
            v = pd.to_numeric(df[c], errors="coerce")
            note(f"invalid_{c}", (df[c].notna() & ~(v >= 0)).sum(), "excluded from this metric")
            df[c] = v.where(v >= 0)
    if not given["response_hours"]:
        df["response_hours"] = hours(df["first_response_at"]) if basis == "created" else float("nan")
        neg = df["response_hours"] < 0
        note("response_before_creation", neg.sum(), "excluded from response metrics")
        df["response_hours"] = df["response_hours"].mask(neg)
    df["response_unusable"] = (df["response_hours"].isna() & (
        df["first_response_at"].notna() | df.get("first_response_at_bad", False))).astype(int)
    if not given["resolution_hours"]:
        df["resolution_hours"] = hours(df["resolved_at"])
        neg = df["resolution_hours"] < 0
        note("resolved_before_clock_start", neg.sum(), "excluded from resolution metrics")
        df["resolution_hours"] = df["resolution_hours"].mask(neg)
    elif df["clock_start"].notna().any():
        df["resolved_at"] = df["resolved_at"].fillna(
            df["clock_start"] + pd.to_timedelta(df["resolution_hours"], unit="h"))
    reopened = (df["is_open"] == 1) & (df["resolved_at"].notna() | df["resolution_hours"].notna())
    note("open_but_has_resolution_time", reopened.sum(), "kept open, old resolution time ignored")
    df["resolution_hours"] = df["resolution_hours"].mask(reopened)
    # A resolution time that is not usable is blank here too, so trends agree.
    df["resolved_at"] = df["resolved_at"].where(df["resolution_hours"].notna())
    note("closed_without_usable_resolution_time",
         ((df["is_open"] == 0) & df["resolution_hours"].isna()).sum(),
         "no resolution result; left out of backlog trend")
    note("clean_rows", len(df), "loaded")

    keep = ["ticket_id", "issue_type", "priority", "status", "channel", "is_open",
            "created_at", "first_response_at", "resolved_at", "clock_start",
            "response_hours", "resolution_hours", "response_unusable", "satisfaction"]
    return df[keep], pd.DataFrame(log), basis, cols

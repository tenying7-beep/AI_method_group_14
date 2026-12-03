# =====================================================================
# match_sales_to_metacritic.py  -  adds the Metacritic url to the sales table
#
# Follows: data-cleaning-rules.md and the group decision of 1 Dec
#          (merge on the Metacritic url, Metaclean is the master table).
# Author of this file: Paulius (task: clean and match sales.xlsx)
# AI USE (required by the module guide): this script was drafted with
# Claude (LLM). Reviewed/adapted by: ______ (fill in your name).
#
# Steps (Caner's plan of 1 Dec):
#   1. standardise titles (same ascii_key as clean_sales.py)
#   2. release year from Metaclean (RelDate)
#   3. check duplicate title+year on both sides
#   4. match on title + year
#   5. check unmatched and ambiguous films
#   6. validate and resolve with runtime (tolerance below)
#   7. write the Metacritic url into the sales table
#
# Row-level rules only (no statistics learned from the data), so it is safe
# to run BEFORE the train/test split.
#
# Usage (run clean_sales.py first):
#   python src/match_sales_to_metacritic.py
# Reads:  data/clean/sales_clean.csv, data/raw/metaClean43Brightspace.xlsx
# Writes: data/clean/sales_matched.csv (all sales rows), data/clean/sales_for_merge.csv (matched only, key: url), data/clean/match_report.txt
# =====================================================================
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent  # project root, so the script runs from any folder
SALES = ROOT / "data" / "clean" / "sales_clean.csv"
META = ROOT / "data" / "raw" / "metaClean43Brightspace.xlsx"
OUT_DIR = ROOT / "data" / "clean"
RUNTIME_TOL = 5  # minutes. My own judgement (AI-assisted): sources round runtimes differently.

report = []


def log(msg):
    report.append(msg)
    print(msg)


def ascii_key(text):
    """Same function as in clean_sales.py: lowercase, no accents, letters and digits only."""
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower())


# ---------------------------------------------------------------------
# 1-2. Load and build keys
# ---------------------------------------------------------------------
sales = pd.read_csv(SALES)
sales["sales_row"] = np.arange(len(sales))
sales["key"] = sales["title"].map(ascii_key)

meta = pd.read_excel(META, usecols=["url", "title", "runtime", "RelDate", "metascore", "userscore"])
meta["key"] = meta["title"].map(ascii_key)
meta["meta_year"] = meta["RelDate"].dt.year
log(f"[load] sales rows={len(sales)}, Metacritic films={len(meta)}")

# ---------------------------------------------------------------------
# 3. Duplicate title+year on both sides
# ---------------------------------------------------------------------
dup_meta = int(meta.duplicated(["key", "meta_year"], keep=False).sum())
dup_sales = int(sales.duplicated(["key", "year"], keep=False).sum())
log(f"[duplicates] Metacritic rows sharing title+year: {dup_meta}; sales rows sharing title+year: {dup_sales}")

# ---------------------------------------------------------------------
# 4-6. Matching. Pass 1: same title and same year. Pass 2: year differs by 1.
# ---------------------------------------------------------------------
meta_small = meta[["url", "key", "meta_year", "runtime"]].rename(columns={"runtime": "rt_meta"})
sales_small = sales[["sales_row", "key", "year", "runtime"]].rename(columns={"runtime": "rt_sales"})


def candidate_pairs(meta_df, sales_df, year_offset):
    left = meta_df.assign(year=meta_df["meta_year"] + year_offset)
    pairs = left.merge(sales_df, on=["key", "year"], how="inner")
    pairs["rt_diff"] = (pairs["rt_meta"] - pairs["rt_sales"]).abs()
    return pairs


def accept_unique(pairs, require_runtime):
    """Keep a pair only if the film and the sales row each have exactly one candidate."""
    if require_runtime:
        pairs = pairs[pairs["rt_diff"] <= RUNTIME_TOL]
    n_by_url = pairs.groupby("url")["sales_row"].transform("nunique")
    n_by_row = pairs.groupby("sales_row")["url"].transform("nunique")
    return pairs[(n_by_url == 1) & (n_by_row == 1)]


accepted = []

# pass 1a: exact title+year, one-to-one, no runtime needed
p1 = candidate_pairs(meta_small, sales_small, 0)
a1 = accept_unique(p1, require_runtime=False).assign(match_method="title_year_unique")
accepted.append(a1)

# pass 1b: ambiguous exact matches, resolve with runtime
left_meta = meta_small[~meta_small["url"].isin(a1["url"])]
left_sales = sales_small[~sales_small["sales_row"].isin(a1["sales_row"])]
p1b = candidate_pairs(left_meta, left_sales, 0)
a1b = accept_unique(p1b, require_runtime=True).assign(match_method="title_year_runtime")
accepted.append(a1b)

# pass 2: year differs by one (release years differ between sources), runtime must agree
done_urls = pd.concat(accepted)["url"]
done_rows = pd.concat(accepted)["sales_row"]
left_meta = meta_small[~meta_small["url"].isin(done_urls)]
left_sales = sales_small[~sales_small["sales_row"].isin(done_rows)]
p2 = pd.concat([candidate_pairs(left_meta, left_sales, -1), candidate_pairs(left_meta, left_sales, 1)])
a2 = accept_unique(p2, require_runtime=True).assign(match_method="year_pm1_runtime")
accepted.append(a2)

matches = pd.concat(accepted)[["url", "sales_row", "match_method", "rt_diff"]]
matches = matches.rename(columns={"url": "metacritic_url", "rt_diff": "runtime_diff"})
assert matches["metacritic_url"].is_unique and matches["sales_row"].is_unique

log(f"[match] title+year, unique: {len(a1)} films")
log(f"[match] title+year, ambiguous but resolved by runtime (<= {RUNTIME_TOL} min): {len(a1b)} films")
log(f"[match] year +-1 and runtime within {RUNTIME_TOL} min: {len(a2)} films (flag: match_method)")
log(f"[match] total matched: {len(matches)} of {len(meta)} Metacritic films")

# unmatched / ambiguous report (step 5)
ambig_urls = set(p1["url"]) - set(matches["metacritic_url"])
log(f"[check] films with a same-year title candidate but no accepted match (ambiguous or runtime mismatch): {len(ambig_urls)}")
log(f"[check] Metacritic films with no match at all: {len(meta) - len(matches)}")

# validation (step 6): runtime agreement among title+year unique matches
v = a1.dropna(subset=["rt_diff"])
log(f"[validate] unique title+year matches with both runtimes known: {len(v)}; "
    f"runtime differs by more than 10 min: {int((v['rt_diff'] > 10).sum())} (kept, flagged by runtime_diff)")

# ---------------------------------------------------------------------
# 7. Write the url into the sales table
# ---------------------------------------------------------------------
out = sales.merge(matches, on="sales_row", how="left").drop(columns=["sales_row", "key"])
out.to_csv(OUT_DIR / "sales_matched.csv", index=False, encoding="utf-8")
log(f"[save] sales_matched.csv: rows={len(out)}, with metacritic_url={int(out['metacritic_url'].notna().sum())}")

# Merge-ready file for the group (matched films only). Key column is called `url`
# like in Metaclean, so the group can run:
#   meta.merge(sales, on="url", how="left", validate="one_to_one")
# Columns that also exist in Metaclean (title, genre, runtime, url) get a sales_ prefix.
ready = out[out["metacritic_url"].notna()].copy()
ready = ready.rename(columns={"url": "sales_url", "title": "sales_title",
                              "genre": "sales_genre", "runtime": "sales_runtime",
                              "metacritic_url": "url"})
assert ready["url"].is_unique, "metacritic url must be unique in the merge-ready file"
ready.to_csv(OUT_DIR / "sales_for_merge.csv", index=False, encoding="utf-8")
log(f"[save] sales_for_merge.csv: rows={len(ready)} (matched films only, key column: url)")

# ---------------------------------------------------------------------
# Coverage of money columns among matched films (needed to choose the SQ1 target)
# ---------------------------------------------------------------------
m = meta.merge(matches, left_on="url", right_on="metacritic_url", how="inner").merge(
    sales[["sales_row", "worldwide_box_office", "domestic_box_office", "international_box_office",
           "production_budget", "opening_weekend", "theatre_count", "release_status"]],
    on="sales_row", how="left")
log("")
log(f"[coverage] matched films: {len(m)}")
for c in ["worldwide_box_office", "domestic_box_office", "international_box_office",
          "opening_weekend", "theatre_count", "production_budget"]:
    log(f"[coverage] {c}: {int(m[c].notna().sum())} films have a value")
log(f"[coverage] worldwide > 0: {int((m['worldwide_box_office'] > 0).sum())}; "
    f"domestic > 0: {int((m['domestic_box_office'] > 0).sum())}")
log(f"[coverage] matched films with worldwide revenue AND a user score: "
    f"{int((m['worldwide_box_office'].notna() & m['userscore'].notna()).sum())}")
log(f"[coverage] matched films with worldwide revenue but NO user score: "
    f"{int((m['worldwide_box_office'].notna() & m['userscore'].isna()).sum())}")
w = m["worldwide_box_office"].dropna()
w = w[w > 0]
log(f"[distribution] worldwide revenue (USD): median={w.median():,.0f}; mean={w.mean():,.0f}; "
    f"max={w.max():,.0f}; skew={w.skew():.1f}  -> a log transform of the target is advisable")
(OUT_DIR / "match_report.txt").write_text("\n".join(report), encoding="utf-8")

# =====================================================================
# clean_sales.py  -  cleaning of sales.xlsx (the-numbers.com box office data)
#
# Follows: data-cleaning-rules.md (group rules)
# Author of this file: Paulius (task: clean sales.xlsx)
# AI USE (required by the module guide): this script was drafted with
# Claude (LLM). Reviewed/adapted by: ______ (fill in your name).
#
# What this script does:
#   - reads the RAW file and never changes it
#   - applies only row-level, rule-based fixes (no statistics learned from
#     the data), so it is safe to run BEFORE the train/test split
#   - writes sales_clean.csv and cleaning_report.txt
#
# Usage:  python clean_sales.py <raw_sales.xlsx> <metacritic_films.xlsx> <out_dir>
# =====================================================================
import datetime
import re
import sys
import unicodedata
from pathlib import Path

try:
    import ftfy  # AI-assisted (Claude): library that repairs broken text encoding
except ImportError:  # the script still runs without it, with a weaker title repair
    ftfy = None  # type: ignore[assignment]
    print("WARNING: ftfy is not installed (pip install ftfy). Title repair will be weaker.")
import numpy as np
import pandas as pd

raw_path, meta_path, out_dir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out_dir.mkdir(parents=True, exist_ok=True)
report = []  # every decision ends up here, so the group can see what changed


def log(msg):
    report.append(msg)
    print(msg)


# ---------------------------------------------------------------------
# 1. Load raw data
# ---------------------------------------------------------------------
df = pd.read_excel(raw_path)
log(f"[load] rows={len(df)}, columns={df.shape[1]}")

# ---------------------------------------------------------------------
# 2. Column names: snake_case, drop the empty column
# ---------------------------------------------------------------------
empty_cols = [c for c in df.columns if df[c].isna().all()]
df = df.drop(columns=empty_cols)
log(f"[columns] dropped completely empty columns: {empty_cols}")

df = df.rename(columns={"avg run per theatre": "avg_run_per_theatre"})
df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

# ---------------------------------------------------------------------
# 3. Unique key: the url is the film id (title+year is NOT unique)
# ---------------------------------------------------------------------
assert df["url"].is_unique, "url should be unique"
n_dup_title_year = int(df.duplicated(["title", "year"], keep=False).sum())
log(f"[keys] url is unique. {n_dup_title_year} rows share title+year with another "
    f"row: these are DIFFERENT films (country tags in the url), so nothing is dropped.")


# ---------------------------------------------------------------------
# 4. Titles: repair encoding errors, strip spaces, fill from url if missing
# ---------------------------------------------------------------------
FTFY_CONFIG = ftfy.TextFixerConfig(uncurl_quotes=False) if ftfy else None  # keep curly quotes


def fix_mojibake(text):
    """Repair text that was UTF-8 but got decoded as cp1252/latin-1 (once or more).
    Step 1: our own round trip (works for the common cases, incl. Turkish letters).
    Step 2: AI-assisted (Claude): the ftfy library repairs what step 1 cannot.
    Neither step alone was enough: step 1 missed some multi-step damage, ftfy left
    some single-step damage (e.g. Turkish s-cedilla) alone."""
    if not isinstance(text, str):
        return text
    for _ in range(3):
        if not re.search(r"[ÃÂÅÄâ]", text):
            break
        fixed = None
        for enc in ("cp1252", "latin-1"):
            try:
                fixed = text.encode(enc).decode("utf-8")
                break
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
        if fixed is None or fixed == text:
            break
        text = fixed
    if ftfy is not None:
        text = ftfy.fix_text(text, FTFY_CONFIG)
    # a final 'a with grave' lost its second byte (a no-break space that got trimmed):
    # 'cittÃ' -> 'città'. Rule written by Claude after seeing 11 such titles.
    return re.sub(r"Ã$", "à", text)


def title_from_url(url):
    """'.../movie/Christmas-Carol-A-(UK)(2018)' -> 'Christmas Carol A'"""
    last = url.rsplit("/", 1)[-1]
    cleaned = re.sub(r"\([^)]*\)", "", last).strip("-")
    if not cleaned:  # e.g. '(Untitled)': the whole slug is a tag, so keep its text
        cleaned = last.strip("()-")
    return cleaned.replace("-", " ").strip()


def ascii_key(text):
    """lowercase, accents removed, only letters and digits. Used for matching."""
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower())


df["title_raw"] = df["title"]


def clean_title_type(value, url):
    """Excel turned some titles into numbers or dates (e.g. the film '1985', or a title
    that looked like a date). Numbers are real titles. Dates are damaged: use the url."""
    if pd.isna(value):
        return title_from_url(url)
    if isinstance(value, (pd.Timestamp, datetime.datetime)):
        return title_from_url(url)
    return str(int(value)) if isinstance(value, (int, float, np.integer, np.floating)) and float(value).is_integer() else str(value)


df["title_from_url"] = [pd.isna(v) or isinstance(v, datetime.datetime) for v in df["title"]]
df["title"] = [clean_title_type(v, u) for v, u in zip(df["title"], df["url"])]
log(f"[title] {int(df['title_from_url'].sum())} missing or Excel-damaged (date) titles rebuilt from the url slug (flag: title_from_url)")

before = df["title"].copy()
df["title"] = df["title"].map(fix_mojibake)
log(f"[title] repaired broken text encoding in {int((df['title'] != before).sum())} titles")

df["title"] = df["title"].str.replace(r"\s+", " ", regex=True).str.strip()

# titles that still look broken (the original characters are lost, cannot be repaired)
df["title_garbled"] = df["title"].str.contains(r"[ÃÂÅÄ�]|â€", regex=True)
log(f"[title] {int(df['title_garbled'].sum())} titles are still garbled (flag: title_garbled). "
    f"Left as is. They will not match Metacritic.")

# titles that were cut off (the title is a clear prefix of the url slug)
tk = df["title"].map(ascii_key)
sk = df["url"].map(title_from_url).map(ascii_key)
df["title_truncated"] = [(len(a) < len(b) - 3) and b.startswith(a) for a, b in zip(tk, sk)]
log(f"[title] {int(df['title_truncated'].sum())} titles look cut off (flag: title_truncated)")

# ---------------------------------------------------------------------
# 5. Release date: build a real date from the text and the year column
# ---------------------------------------------------------------------
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], start=1)}


def parse_release(row):
    text = str(row["release_date"])
    low = text.lower()
    status = ("canceled" if "cancel" in low else
              "limited" if "limited" in low else
              "wide" if "wide" in low else "unspecified")
    m = re.search(r"(january|february|march|april|may|june|july|august|september|"
                  r"october|november|december)(?:\s+(\d{1,2}))?", low)
    month = MONTHS[m.group(1)] if m else np.nan
    day = int(m.group(2)) if (m and m.group(2)) else np.nan
    date = pd.NaT
    if m and m.group(2):
        try:
            date = pd.Timestamp(year=int(row["year"]), month=int(month), day=int(day))
        except ValueError:
            date = pd.NaT
    return pd.Series({"release_status": status, "release_month": month, "release_day": day,
                      "release_date_clean": date})


parsed = df.apply(parse_release, axis=1)
df = pd.concat([df, parsed], axis=1)
log(f"[date] full date parsed for {int(df['release_date_clean'].notna().sum())} rows; "
    f"month only for {int((df['release_month'].notna() & df['release_date_clean'].isna()).sum())}; "
    f"canceled releases flagged: {int((df['release_status'] == 'canceled').sum())}")

# ---------------------------------------------------------------------
# 6. Numbers: impossible values -> NaN. Real extremes are KEPT.
# ---------------------------------------------------------------------
money = ["international_box_office", "domestic_box_office", "worldwide_box_office",
         "production_budget", "opening_weekend"]
for c in money + ["theatre_count", "avg_run_per_theatre", "runtime"]:
    bad = int((df[c] < 0).sum())
    df.loc[df[c] < 0, c] = np.nan
    if bad:
        log(f"[numbers] {c}: {bad} negative values set to NaN")

# consistency check: worldwide must equal international + domestic
both = df["worldwide_box_office"].notna()
mismatch = int(((df["international_box_office"].fillna(0) + df["domestic_box_office"].fillna(0)
                 - df["worldwide_box_office"]).abs()[both] > 1).sum())
log(f"[numbers] worldwide = international + domestic holds for all rows: mismatches = {mismatch}")

# runtime: more than 400 minutes (6h40) is treated as a data error
long_rt = df["runtime"] > 400
log(f"[numbers] runtime > 400 min set to NaN in {int(long_rt.sum())} rows "
    f"(values: {sorted(df.loc[long_rt, 'runtime'].astype(int).tolist())})")
df.loc[long_rt, "runtime"] = np.nan
df["runtime_very_short"] = df["runtime"] < 40  # flag only, shorts may be real

# budget below 10,000 USD is suspicious but possible: flag only
df["budget_suspect"] = df["production_budget"] < 10000
log(f"[numbers] budget < 10,000 USD flagged (kept): {int(df['budget_suspect'].sum())} rows")

# missing money is structural (film not released in that market), so NO imputation.
# Instead, flags tell the model/analyst which values exist.
for c in ["domestic_box_office", "international_box_office", "production_budget",
          "opening_weekend", "theatre_count"]:
    df[f"has_{c}"] = df[c].notna()
log("[missing] money/theatre columns are NOT imputed. has_<column> flags added.")

# ---------------------------------------------------------------------
# 7. Categorical columns: strip, and label missing as 'Unknown'
#    ('Unknown' is a fixed label, not a statistic, so it is safe before the split)
# ---------------------------------------------------------------------
for c in ["genre", "creative_type"]:
    df[c] = df[c].astype("string").str.strip()
    n = int(df[c].isna().sum())
    df[c] = df[c].fillna("Unknown")
    log(f"[missing] {c}: {n} missing values labelled 'Unknown'")
df["keywords"] = df["keywords"].astype("string").str.strip()
log(f"[missing] keywords: {int(df['keywords'].isna().sum())} missing, left as NaN")

# ---------------------------------------------------------------------
# 8. Join helpers for Metacritic (join is done in a separate step)
# ---------------------------------------------------------------------
df["title_key"] = df["title"].map(ascii_key)
df["join_key"] = df["title_key"] + "_" + df["year"].astype(str)

meta = pd.read_excel(meta_path, usecols=["url", "title", "RelDate"])
meta["join_key"] = meta["title"].map(ascii_key) + "_" + meta["RelDate"].dt.year.astype(str)
counts = df.groupby("join_key").size()
n_per_film = meta["join_key"].map(counts).fillna(0).astype(int)
log(f"[join check] Metacritic films: {len(meta)}. matched to exactly 1 sales row: "
    f"{int((n_per_film == 1).sum())}; to 2 or more sales rows (ambiguous): {int((n_per_film > 1).sum())}; "
    f"no match: {int((n_per_film == 0).sum())}")

# ---------------------------------------------------------------------
# 9. Save
# ---------------------------------------------------------------------
df = df.drop(columns=["release_date"]).rename(columns={"release_date_clean": "release_date"})
df.to_csv(out_dir / "sales_clean.csv", index=False, encoding="utf-8")
log(f"[save] sales_clean.csv: rows={len(df)}, columns={df.shape[1]}")
(out_dir / "cleaning_report.txt").write_text("\n".join(report), encoding="utf-8")

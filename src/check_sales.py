# check_sales.py - quick check of data/clean/sales_clean.csv without Jupyter.
# Run from anywhere:  python src/check_sales.py
# AI-assisted (Claude): drafted with Claude.
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parent.parent
df = pd.read_csv(root / "data" / "clean" / "sales_clean.csv")

print("rows, columns:", df.shape, "(expect 30612, 31)")
print("\nTop 10 columns by missing values (money columns are not filled on purpose):")
print(df.isna().sum().sort_values(ascending=False).head(10))

changed = df[df["title_raw"].astype(str) != df["title"]]
print(f"\nTitles changed by the cleaning: {len(changed)}")
print(changed[["title_raw", "title"]].head(20).to_string())

print(f"\nTitles still garbled (original characters lost): {int(df['title_garbled'].sum())}")
print(df[df["title_garbled"]][["title", "url"]].head(10).to_string())

print(f"\nTitles that look cut off: {int(df['title_truncated'].sum())}")

print("\nRule checks:")
print("url unique:", df["url"].is_unique)
print("runtime > 400:", int((df["runtime"] > 400).sum()), "(expect 0)")
print("missing genre:", int(df["genre"].isna().sum()), "(expect 0)")
print("missing creative_type:", int(df["creative_type"].isna().sum()), "(expect 0)")

# Sales cleaning and matching (Paulius) - how to run

## Folders
- data/raw     original files, never edit (not in Git)
- data/clean   output of the scripts
- src          scripts: one cleaning script per raw file, plus the matching script
- notebooks    EDA, features, models
- docs         group rules and decision log

## Set up (once)
1. Open this folder in VS Code (File > Open Folder).
2. Install the Python and Jupyter extensions.
3. In the VS Code terminal run:
   pip install -r requirements.txt
4. Put sales.xlsx and metaClean43Brightspace.xlsx in data/raw/.

## Run (from the project root, in this order)
1. Clean the sales file:
   python src/clean_sales.py data/raw/sales.xlsx data/raw/metaClean43Brightspace.xlsx data/clean
   Writes data/clean/sales_clean.csv and cleaning_report.txt
2. Match sales to Metacritic films:
   python src/match_sales_to_metacritic.py
   Writes data/clean/sales_matched.csv (all sales rows), data/clean/sales_for_merge.csv (matched films only, key column url) and match_report.txt

## Check the result
   python src/check_sales.py
Expected: 30612 rows, 31 columns for sales_clean.csv. match_report.txt should say 8,710 matched films.

## Not in this folder
ExpertReviews.xlsx and UserReviews.xlsx (too big). Put them in data/raw/ yourself.
Only sales.xlsx is cleaned so far.

## Merge with Metaclean (group)
   meta.merge(sales, on="url", how="left", validate="one_to_one")
where sales = pd.read_csv("data/clean/sales_for_merge.csv"). Sales columns that clash with Metaclean are prefixed sales_ (sales_title, sales_genre, sales_runtime, sales_url).

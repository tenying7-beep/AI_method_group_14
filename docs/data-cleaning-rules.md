# Data cleaning rules (group)

AI Methods for Business, Metacritic assignment. Every group member follows these rules for every file. If you want to change a rule, tell the group first and edit this file. Do not make private exceptions.

Cleaning is graded (EDA and feature engineering: 20 points, code quality: 10 points). The lecturers read the code, so the rules also protect our grade.

---

## 1. The 7 golden rules

1. **Never edit the raw files.** Keep the original Excel files untouched in `data/raw/`. All changes happen in code.
2. **One script per raw file.** Example: `clean_sales.py`. It reads the raw file and writes a clean file. Anyone can re-run it and get the same result.
3. **Cleaning only does rule-based, row-level fixes.** Statistical steps that learn from the data wait until after the train/test split (see section 3).
4. **Every decision is logged.** The script prints and saves a `cleaning_report.txt` with counts. Example: "runtime above 400 set to NaN in 7 rows."
5. **Flag, do not silently delete.** If a value looks suspicious but may be real, keep it and add a True/False flag column.
6. **Do not delete real extreme values.** A film that earned 2.8 billion is not an error. Delete or blank a value only if it is impossible (negative, or clearly broken).
7. **Mark who wrote what.** See section 8. Missing markings cost us points and can count as plagiarism.

---

## 2. Folders and names

```
data/raw/        original files, never changed
data/clean/      output of the cleaning scripts (csv, UTF-8)
src/             cleaning scripts, one per raw file
notebooks/       EDA, features, models
docs/            this file, notes, decision log
```

- File names: lowercase, underscores, no spaces. Example: `sales_clean.csv`.
- Save clean data as **CSV with UTF-8 encoding**. Excel breaks special characters.
- Python 3, pandas. Fix a random seed (`random_state=42`) everywhere.

---

## 3. What goes where (this prevents data leakage)

Leakage means information from the test set leaks into training. It makes results look better than they are. Lecture 3 says the test set must stay unseen.

**Allowed in the cleaning step (before the split):**
- renaming columns, fixing text encoding, fixing dates and data types
- removing impossible values
- labelling missing categories as `Unknown` (a fixed label, not a statistic)
- adding flag columns

**NOT allowed in the cleaning step. Do it after the split, using the training set only:**
- filling missing numbers with the mean or median
- scaling or standardising
- choosing which features to keep based on the target
- SVD / NMF fitting
- any outlier rule based on the data distribution (for example "remove values above the 99th percentile")

Fit these on the training data, then apply them to validation and test. Put them in a scikit-learn `Pipeline`.

---

## 4. Column names

- snake_case, lowercase: `production_budget`, not `Production Budget`.
- Same name for the same thing in every file. The film link key is `url` (Metacritic) and `join_key` (see section 7).
- Money is in US dollars, runtime in minutes, scores keep their original scale. Metascore is 0 to 100. Userscore is 0 to 10, so multiply by 10 before comparing.

---

## 5. Missing values

1. Count missing values per column first. Write the numbers in the report.
2. **Missing categories** (genre, creative type): label `Unknown`.
3. **Missing money columns** (box office, budget, opening weekend): do **not** fill them. In sales.xlsx a missing value mostly means "not reported" or "not released in that market", not a lucky zero. Add a `has_<column>` flag instead.
4. **Missing numbers that a model needs** (runtime, userscore): decide after the split, with the training set. Write the choice in `docs/decisions.md`.
5. **Missing target**: if the target is missing (for example userscore), drop those rows from modelling and report how many.
6. Never fill missing values with 0 unless 0 is the real meaning.

---

## 6. Text and encoding

- Titles in sales.xlsx contain broken characters (for example `SaÃƒÂ­ram`). Repair them with the function in `clean_sales.py`. Do not copy your own version.
- Titles that stay broken get `title_garbled = True`. They cannot be matched.
- Trim spaces and collapse double spaces.
- Excel turned a few titles into numbers or dates. Numbers are real titles (for example the film "1985"). Dates are damaged: rebuild the title from the url.

---

## 7. Keys and joining files

- **Film id inside a file:** `url`. Title plus year is not unique: different films share it.
- Metacritic files link to each other by `url` (all 11,364 films are in the film, expert review and user review files).
- **sales.xlsx has its own url (the-numbers.com), so it cannot join by url.** Join by `join_key` = cleaned title (lowercase, no accents, letters and digits only) + year.
- Check the result of every join and write it down:
  - how many films matched exactly once
  - how many matched more than once (ambiguous)
  - how many did not match
- Ambiguous matches: do not guess. Keep the one with the most filled fields and flag it, or drop it. Write down what you did.
- After a join, check the row count. If it grew, you created duplicates.

---

## 8. Code rules (graded)

- Every script starts with a header: purpose, author, date, and AI use.
- **Mark your own lines.** The module guide requires clear markings of who wrote which lines. Use a comment at the start of your part: `# Author: Name`.
- **Mark LLM output.** Code written or changed by Claude, ChatGPT, or similar must be marked in a comment: `# AI-assisted (Claude): <what it did>`. If not, it counts as plagiarism. This also applies to code adapted from the web: add the source in a comment.
- Never copy code from other students or from another group.
- You must understand your code. The lecturers can grade individuals on understanding.
- Comments explain the why, not the obvious. Example: `# runtime above 400 min treated as data error`.
- No hard-coded paths like `C:\Users\...`. Use relative paths.
- A script must run top to bottom on a fresh machine.

---

## 9. Before you share your work (checklist)

1. The script runs from start to finish without errors.
2. Raw file untouched.
3. `cleaning_report.txt` updated.
4. Row count before and after is written down, with the reason for any difference.
5. New decisions added to `docs/decisions.md`.
6. Your name and AI-use comments are in the script.
7. The clean CSV opens with correct characters.

---

## 10. Decision log

Keep `docs/decisions.md` with one line per decision: date, who, file, what, why. Example:

- 19 Nov, Paulius, sales: runtime above 400 minutes set to NaN. Reason: 7 rows with 480 to 2020 minutes, probably entry errors.

---

## 11. Decided (2 Dec)

1. **Target:** SQ1 predicts box office revenue (domestic vs worldwide still to confirm, log scale). Missing target rows are dropped from modelling and counted.
2. **Sales table:** used. It is matched to the Metacritic master table by cleaned title plus year (see `src/match_sales_to_metacritic.py`). Metacritic `url` is the master key.
3. **Owners:** one owner per raw file. Paulius owns `sales.xlsx`.
4. **Storage:** GitHub repository `AI_method_group_14`. Raw data is not pushed (see `.gitignore`).

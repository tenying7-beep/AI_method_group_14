# AI_method_group_14
# EDA and Data Engineering: Film re-release case
**AI Methods for Business, AUAS 2025-26**
*Based on Tutorial 0 (EDA and Data Engineering), applied to four film datasets*

## Business case

Film distributors want to re-release older films but have limited marketing budgets and cannot rely on scores alone to predict revenue. Using machine learning on Metacritic reviews, film characteristics and box-office data, we aim to predict revenue and audience/critic preferences to help distributors select films with better commercial potential, with features selected through EDA and feature selection.

### The dataset

| File | Rows | Description |
|---|---|---|
| `metaClean43Brightspace.xlsx` | ~11,400 | One row per film: info, metascore, userscore, release date |
| `ExpertReviews.xlsx` | ~239,000 | One row per critic review (score 0-100, text) |
| `UserReviews.xlsx` | ~320,000 | One row per user review (score 0-10, text, thumbs) |
| `sales.xlsx` | ~30,600 | One row per film: box office, budget, genre |

Features are not chosen in advance: the selection follows from this EDA.


### What we are predicting

| SQ | Target | Type | Business question |
|---|---|---|---|
| SQ1 | `box_office_revenue` | Regression | How much revenue will this film earn? |
| SQ2 | `user_score` | Regression (0-10) | How much will audiences like this film? |
| SQ3 | `liked_by_both` | Binary classification | Will both critics (Metascore ≥ 61) and users (user score ≥ 6.1) like this film? |
| SQ4 | `film_segment` | Clustering (unsupervised) | Can film segments help identify which films are worth relaeasing based on their characteristics, ratings, reviews and box-office performance? (safe pick, hidden gem, crowd-pleaser or one to skip) |

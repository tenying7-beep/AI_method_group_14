# AI_method_group_14
# EDA and Data Engineering: Film re-release
**AI Methods for Business, AUAS 2025-26**
*Based on Tutorial 0 (EDA and Data Engineering), applied to four film datasets*

## Business case

A film studio wants to know what makes a film successful. We answer four sub-questions:

| SQ | Target | Type | Business question |
|---|---|---|---|
| SQ1 | `box_office_revenue` | Regression | How much revenue will this film earn? |
| SQ2 | `user_score` | Regression (0-10) | How much will audiences like this film? |
| SQ3 | `liked_by_both` | Binary classification | Will both critics (Metascore ≥ 61) and users (user score ≥ 6.1) like this film? |
| SQ4 | `film_segment` | Clustering (unsupervised) | Is this film a safe pick, hidden gem, crowd-pleaser or one to skip, and does picking by segment beat picking by Metascore alone? |

### The dataset

| File | Rows | Description |
|---|---|---|
| `metaClean43Brightspace.xlsx` | ~11,400 | One row per film: info, metascore, userscore, release date |
| `ExpertReviews.xlsx` | ~239,000 | One row per critic review (score 0-100, text) |
| `UserReviews.xlsx` | ~320,000 | One row per user review (score 0-10, text, thumbs) |
| `sales.xlsx` | ~30,600 | One row per film: box office, budget, genre |

Features are not chosen in advance: the selection follows from this EDA.

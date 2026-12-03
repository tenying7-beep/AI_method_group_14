# Decision log

One line per decision: date, who, file, what, why.

- 19 Nov, Paulius (AI-assisted, Claude), sales: runtime above 400 minutes set to NaN. Reason: 7 rows with 480 to 2020 minutes, probably entry errors. Group to confirm.
- 19 Nov, Paulius (AI-assisted, Claude), sales: missing genre and creative_type labelled "Unknown". Reason: fixed label, not a statistic, safe before the split. Group to confirm.
- 19 Nov, Paulius (AI-assisted, Claude), sales: extreme box office values kept. Reason: they look like real films, not errors. Group to confirm.
- 20 Nov, Paulius (AI-assisted, Claude), sales: title repair now uses our own repair plus the ftfy library, plus a rule for a lost final "à". Reason: the first version missed Turkish, Czech and Lithuanian letters. About 80 more titles fixed. The remaining garbled titles have lost their original characters (flagged title_garbled).
- 2 Dec, Paulius (AI-assisted, Claude), sales: sales rows matched to Metacritic films on cleaned title plus release year (group decision 1 Dec: merge on the Metacritic url, Metaclean is the master table). 8,328 unique matches, 10 ambiguous ones resolved with runtime (tolerance 5 minutes), 372 matches where the year differs by one and the runtime agrees (flag: match_method = year_pm1_runtime). Total 8,710 of 11,364 films. 6 films stay ambiguous and unmatched. The 5-minute tolerance is my own judgement. Group to confirm.
- 2 Dec, Paulius (AI-assisted, Claude), sales: 195 of 6,524 unique matches differ by more than 10 minutes in runtime. Checked a sample: the titles and url slugs agree, so they are the same films with different runtime data (for example extended cuts). Kept, flagged by runtime_diff.
- 2 Dec, Paulius (AI-assisted, Claude), SQ1: revenue coverage among matched films: domestic 7,361, worldwide 5,616 (worldwide is only filled when international is filled). Target choice for the group to confirm. Revenue is very skewed (skew 5.1), so use a log transform of the target.
- 2 Dec, Paulius (AI-assisted, Claude), sales: added sales_for_merge.csv (8,710 matched films, key column url) so the group can merge with validate=one_to_one. Reason: unmatched rows have no url and break a one-to-one merge.

# How to interpret Phase 5C

The official checker weights application recall at its 2% false-positive target by 50 and ring precision and recall by 25 each. It uses a strict score comparison, so ties can lower the realised false-positive rate. A ring match needs at least 0.5 Jaccard overlap. Several predicted groups may match the same true group.

On the submitted synthetic cases the score is 79.74. The checker identifies 171 of 250 members. Of 46 proposed groups, 41 match a true ring and 40 of 43 true rings have a match. At the console cutoff of strictly above 0.54 there are 140 member alerts and zero legitimate alerts, yet 13 legitimate applications appear in review groups.

## Harder internal tests

Seeds 55201–55208 comprise eight 5,000-row simulations. The mean file score is 62.94. Across 37,485 legitimate rows there are 234 fixed-cutoff alerts and 2,113 legitimate rows grouped for review. The strict variant grouped 1,950 and recovered 37 burst rings. The faster variant grouped 2,148 and recovered 62. Sustained turnover recovered 53. We chose the sustained variant for a compromise between finding bursts and analyst workload. The faster variant scored slightly higher overall at 63.02.

| Family | Members | Above checker cutoff | Above 0.54 | True rings matched |
| --- | ---: | ---: | ---: | ---: |
| Identity aliases | 311 | 136 | 114 | 57/72 |
| Alternating chains | 850 | 432 | 432 | 152/152 |
| Shared payouts | 340 | 264 | 264 | 72/72 |
| Device farms | 337 | 197 | 197 | 49/72 |
| SIM reuse | 343 | 217 | 199 | 72/72 |
| Rapid bursts | 334 | 72 | 0 | 53/72 |

The first application in a ring may lack earlier evidence. Four distinct profiles, SIMs and payouts in fifteen minutes on a phone, with gaps of five minutes or less and corroborating amount or channel evidence, can justify investigation. This additional signal scores 0.53. A legitimate assisted queue can look identical. On paired lookalikes, 59 of 88 legitimate applications were grouped. No automatic decline is justified.

See [file results](phase5/final-comparison.csv) and [family counts](phase5/final-families.csv). Select sustained and numeric seeds for the table above. Submission and V1–V5 are separate development cases. The [earlier family omission study](phase4-omissions.csv) refitted a logistic component after removing related training examples. Its graph rules were unchanged and its evaluation files already observed. Phase 5C uses graph rules without learned weights. These internal experiments supply no independent confirmation of performance on unseen families, peers or real loans.

## Fresh family omission test

See [Phase 8 counts and cutoffs](phase8-holdout.csv) and page 3 of the [memo](memo.pdf). Refit the earlier logistic model six times, each time excluding one family from training. Test each fit on one fresh file from the same simulator, with only that family among positives. Compare the frozen Phase 5C on exactly the same applications. Neither the learned features nor the graph rules were redesigned for this test. Only the fitted weights exclude the target examples. These files are internal diagnostics and each has only one attack type, so they are unsuitable as submission cases.

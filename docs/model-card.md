# ReturnLens model card

## Intended use

Estimate a recorded return for a single unit in a complete fashion basket at checkout. Use aggregated estimates for planning and optional assistance. Scores cannot establish abuse, customer intent or the causal effect of a pricing change.

## Model and evaluation

CatBoost with 160 iterations and seed 42, using numerical inputs and fixed one-hot levels for group and payment. Unknown levels in historical evaluation map to all zeros. Interactive scoring rejects unsupported codes. The 200,000-item benchmark used the same input vocabulary as the full fit. Dates, selection and assumptions are documented in the [experiment record](ReturnLens-V2.md).

| Evaluation | Result |
|---|---:|
| Sample validation Brier | 0.21867 |
| Full training validation Brier | 0.21833 |
| Test ROC-AUC | 0.6967 |
| Test PR-AUC | 0.6981 |
| Test Brier | 0.2204 |
| Precision at 0.50 | 64.98% |
| Recall at 0.50 | 68.13% |

The June 27 to September 30, 2015 period was previously examined during V2 development. Treat this as a historical benchmark. Seek a fresh time period before operational use. The classifier missed 54,493 returns and flagged 62,786 kept items at the illustrative cutoff.

## Reliability and monitoring

Run `python -m ml.monitor` after training. The dashboard compares each test month to March 23 through May 31. PSI uses reference decile boundaries with repeated edges collapsed and 0.5 added to bin counts. KS is the maximum empirical cumulative distribution gap. These are descriptive distances without automatic alert thresholds. Examine changes in mix, missing data and outcome maturity before retraining. Monthly test ROC-AUC ranged from 0.6945 to 0.7064. June covers four days. September mean predicted risk was 52.35% against 53.41% observed.

Monitor category and first-day versus repeat cohorts separately. Small groups have uncertain estimates. Payment, product mix and purchase history may encode socioeconomic differences. No protected attributes or current retailer outcomes were available for fairness or external validation. Product rankings and review queues require human judgment. Keep all data and trained artifacts local.

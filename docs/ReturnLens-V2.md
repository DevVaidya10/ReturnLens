# ReturnLens V2 · case study and technical guide

## Executive summary

A retailer wants to prioritize product guidance while protecting the right to return. Predict one outcome per eligible line at checkout. Sum probabilities to estimate returned units, and weight by price to estimate returned merchandise. Aggregation by expectation remains valid even when decisions within an order are correlated. A high-risk basket has at least one item above or equal to 50%. That rule does not estimate the chance of any return.

The DMC 2016 file contains 738,698 orders. Whole-basket checks retain 681,688 orders and 2,047,814 items. The 57,010 excluded orders include zero quantities, repeated units on a line, invalid labels and incomplete inputs. Outcomes are recorded returns. There is no verified motive, event date or cost ledger. For the test period, 51.97% of 329,004 lines across 107,893 orders returned. All modules use the same basket population and model. The full-data model estimated 171,532 returned units. The earlier sampled experiment remains in the validation table.

## Architecture

```mermaid
flowchart LR
  D[DMC archive] --> A[Checksum and extraction]
  A --> B[DuckDB basket windows]
  B --> C[Parquet]
  C --> T[Temporal training and Optuna]
  T --> M[Joblib and report JSON]
  T --> S[Scored test Parquet]
  M --> F[FastAPI]
  S --> F
  U[Local CSV] --> F
  F --> R[React and Plotly]
```

## Data dictionary and scoring contract

Use Bulk predictions to download the header. Supply UTF-8 CSV with anonymous alphanumeric codes. One distinct row per single-unit line. All items in each order must be present. The server checks schema, types, ranges, history consistency, duplicates and shared order fields. It cannot verify that omitted items were supplied or history is truthful. No upload is persisted by the API.

| Field | Meaning |
|---|---|
| orderID, articleID | Basket and product grouping keys, excluded from model |
| sizeCode, colorCode | Variant codes used to count distinct choices for each product within a basket |
| category, payment | Product group and payment method one-hot encoded using training levels |
| price, rrp | Line price and positive recommended price in common units. Discount equals 100 times one minus price divided by RRP |
| voucher, season | Voucher indicator and month 1–12 |
| prior, avgSpend | Eligible orders before purchase day and mean earlier order total |
| recency, tenure | Days since last and first earlier eligible order. New customers use prior 0, avgSpend 0, recency -1, tenure 0 |
| popularity | Count of earlier eligible article lines across shoppers |
| items, total, diversity | Computed basket size, gross price sum and distinct product groups |
| returned | Training label only, binary returnQuantity |
| risk, returnedValue | Estimated probability and expected returned merchandise |
| exposure, orderExposure | Item and repeated basket exposure at 2 handling plus 47% of returned value. Sum item exposure only |

## Experiment record

DuckDB constructs features across all eligible transactions with windows ending one day before checkout. No historical return outcomes enter features. Historical purchases from the evaluation period can update later purchase histories. Complete source labels are assumed available at training time. Return reporting delays cannot be reconstructed. In production impose a label maturity gap derived from actual event logs.

For a shared local compute budget, fit on 200,000 deterministic hash-sampled lines before March 23, 2015. Six seeded Optuna XGBoost trials minimize mean Brier over expanding windows starting September 1, November 1 and January 1. Training ends before each window. Validation runs March 23 through May 31. Compare dummy, logistic, forest and three boosting methods. Select minimum validation Brier among tree models for TreeSHAP. Sampled CatBoost scored 0.21867 vs 0.21888 for XGBoost. A second fit of the winning tree model on all 1,355,666 training items scored 0.21833 and was selected. This small gap does not establish statistical superiority.

The XGBoost removal study raised Brier from 0.21888 to 0.23316 without basket features, 0.21954 without history, and 0.22127 without payment. Basket information mattered most. Top CatBoost mean absolute SHAP factors included basket total, number of sizes and payment. SHAP measures associations on raw log odds before calibration, using a 400-line validation sample for global summaries. Payment may proxy for customer circumstances. Check subgroup performance before any intervention.

Fit a logistic mapping on June 1–13. Compare June 14–26 Brier (raw 0.21775, mapped 0.21788). Retain raw probabilities. Threshold scenarios reuse this latter period for exploration. Final test June 27–September 30 yielded ROC-AUC 0.6967, trapezoidal PR-AUC 0.6981, Brier 0.2204, precision 0.6498, recall 0.6813 and F1 0.6651 at 50%. Full metrics and parameters are in reports/basket.json.

## Business interpretation

The optimizer evaluates one optional outreach per basket. Expected avoided costs equal assumed relative reduction times expected handling, depreciation and lost margin. Subtract cost per contact and assumed lost demand times gross contribution. For equal contact costs, ranking positive net values maximizes projected net benefit under budget. No shared shipping savings are assumed. Category filters restrict economics to selected lines. Inputs are scenarios. Validate through randomized optional fit guidance with return costs as outcome and conversion, complaints and repeat purchases as guardrails. No automatic penalties.

Customer comparisons and product drill-downs use two-sided differences of item means with customer-clustered normal intervals. The Wilson ranking assumes independent items and can understate uncertainty. Comparisons after selection are exploratory, with no multiplicity adjustment. RFM summarizes only the selected test period. A short range can hide inactivity. First purchase means first observed eligible day. Month patterns can confound mix, campaigns and partial periods.

## Interview practice

- **Why Brier?** Expected cost calculations depend on probability quality. Ranking alone cannot establish that.
- **What changed most?** Basket feature removal worsened validation Brier by about 0.0143 in a matched experiment. Changing the cohort also changed prevalence.
- **Why avoid prior return rate?** Purchase timestamps cannot establish when outcomes became known.
- **Why keep a baseline?** The dummy and logistic models quantify the incremental value of complexity on the same sample.
- **What would you test next?** Measure reporting lag, validate on a later season and run a controlled intervention before claiming savings.

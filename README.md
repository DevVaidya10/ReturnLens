# ReturnLens
E-Commerce Return Risk & Loss Optimization

ReturnLens estimates item return risk at checkout and evaluates voluntary outreach under a fixed budget. All modules share one CatBoost model, basket population and chronological evaluation. On 329,004 historical test items it reached ROC-AUC 0.6967 and Brier 0.2204. Financial projections use assumptions.

[Case study and architecture](docs/ReturnLens-V2.md) | [Model card](docs/model-card.md) | [CSV template](docs/ReturnLens-template.csv)

## Public calculator

[Deployment, release checks and data rights](docs/deployment.md)

A clean checkout can run the return policy calculator without downloading data or loading trained models. It accepts aggregate totals and compares costs under two policies. The full historical dashboard remains a separate local application.

With Python 3.14 and Node 26 installed, run from the repository root on Linux.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-public.txt
npm --prefix frontend ci
npm --prefix frontend run build:public
.venv/bin/python -m backend.app.public
```

Open http://127.0.0.1:8000. See the deployment guide for Windows, Docker and tests.

A local decision-support application for historical fashion retail. React and Plotly call FastAPI on the same origin. DuckDB audits the labelled file. SQL windows build chronological features. Joblib stores complete estimation pipelines. The server loads pre-scored test Parquet and caches recent selections in memory.

## Full dashboard for authorized local research

Only proceed if authorized to use the source data. Skip setup when local artifacts already exist. On a fresh research machine run `./setup.ps1` once to install dependencies, download data, train and build. Launch with `./start.ps1`. Stop the server before retraining. The individual steps below are equivalent.

Use Windows PowerShell from the ReturnLens root. Tested with Python 3.14 and Node 26. Keep the server bound to localhost. Only load trusted local Joblib files.

```powershell
py -3.14 -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
.venv/Scripts/python -m ml.acquire_data
.venv/Scripts/python -m ml.baskets
.venv/Scripts/python -m ml.v2
.venv/Scripts/python -m ml.monitor
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.venv/Scripts/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

With existing artifacts only the last command is needed. Open http://127.0.0.1:8000 or /docs for OpenAPI. Restart after retraining. For development use `npm.cmd --prefix frontend run dev` alongside the API. No credentials required.

In a second terminal with the built app running and Microsoft Edge installed, run both checks.

```powershell
.venv/Scripts/python -m pytest -q
npm.cmd --prefix frontend test
```

The Python suite validates and executes notebook cells. To explore interactively, select the virtual environment in a Jupyter editor with an IPython kernel. Generated reports/results.json contains evaluation curves, quality checks and the local review queue. Keep reports, models and data private. Browser review status persists in local storage only.

## Data provenance and scope

- [Kaggle DMC 2016 mirror](https://www.kaggle.com/datasets/oscarm524/predicting-returns-of-discounted-articles-sales) version 3. The acquisition script checks the archive fingerprint and extracts orders_train.txt and the competition PDFs. The task and feature guide describe historical order positions and returned quantities. The fingerprint identifies the inspected mirror, with no independent chain of custody from the retailer.
- [myBytesResearch](https://github.com/myBytesResearch/fashion-returns-analysis/blob/main/DATA.md) describes the same source and warns against redistribution. The project previously recorded a CC0 label on the mirror. This does not establish the uploader's authority. Original redistribution and commercial rights remain unresolved. Keep this local research copy private. The CSV control exports derived group statistics only.
- [AnFrBo](https://github.com/AnFrBo/order_returns_prediction) describes a balanced competition sample with uncertain reuse rights. [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) uses cancellation codes. Both were screened from documentation and excluded.
- Whole-basket validation retained 681,688 orders and 2,047,814 items. See the case study for exclusions. No raw records are exported. The downloadable upload report covers user-supplied data.

## Interpreting results

Use Model performance for historical drift and subgroup reliability, Model lab for tuning and thresholds, and Risk predictor for what-if comparisons. Print the current dashboard to PDF with the header printer button. The first three notebooks now use the same V2 artifacts as the fourth. Earlier single-unit training code is retained for historical reproducibility only.

Outbound cost is allocated across every item in a basket. Pickup, handling and eligible fees are per returned unit. The simulator reduces predicted units and value by the assumed relative reduction, then scales all flows by retained demand. Profit parity occurs at one minus current profit divided by alternative profit at unchanged demand when defined and feasible. The optimizer compares basket outreach strategies without shared shipping savings. Never use scores to deny legitimate returns.

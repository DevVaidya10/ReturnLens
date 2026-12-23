# ReturnLens
E-Commerce Return Risk & Loss Optimization

## Public portfolio | Synthetic retail simulation

Explore all 12 dashboard pages on fictional orders. The demo trains its own model, calculates SHAP contributions, flags unusual simulated customer profiles and compares policy costs. Its metrics describe generated outcomes only. No customer records, fitted models or statistics from the private study are used to create it.

[Deployment guide and release checks](docs/deployment.md) | [Synthetic generator](ml/demo.py) | [CSV header](docs/ReturnLens-template.csv)

### Run on Windows with the existing research environment

```powershell
.venv/Scripts/python -m ml.demo
npm.cmd --prefix frontend run build:demo
.venv/Scripts/python -m backend.app.demo
```

After the first build, only the last command is required. Open http://127.0.0.1:8197. The Docker build generates its own assets from source. A clean checkout needs no research setup.

Try **Risk predictor**, set a comparison baseline, then change basket units to 3, other items total to 80 and sizes to 3. Recalculate and inspect the SHAP bars. **Bulk predictions** includes a fictional basket button. **Pattern review** stores review status in this browser. **Policy simulator** shows how assumed changes affect contribution.

## Standalone calculator (optional)

A clean checkout can run the return policy calculator without downloading data or loading trained models. It accepts aggregate totals and compares costs under two policies. The full historical dashboard remains a separate local application.

With Python 3.14 and Node 26 installed, run from the repository root on Linux.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-public.txt
npm --prefix frontend ci
npm --prefix frontend run build:public
.venv/bin/python -m backend.app.public
```

Open http://127.0.0.1:8000. Stop the research server first or select a free PORT. On Windows with the research environment installed, run `npm.cmd --prefix frontend run build:public` then `.venv/Scripts/python -m backend.app.public`. Use `python scripts/smoke_public.py` for calculator checks.

## Private research version

React and Plotly call FastAPI on the same origin. DuckDB audits the labelled file. SQL windows build chronological features. Joblib stores complete estimation pipelines. The server loads pre-scored test Parquet and caches recent selections in memory.

ReturnLens estimates item return risk at checkout and evaluates voluntary outreach under a fixed budget. All research modules share one CatBoost model, basket population and chronological evaluation. On 329,004 historical test items it reached ROC-AUC 0.6967 and Brier 0.2204. Financial projections use assumptions.

[Case study and architecture](docs/ReturnLens-V2.md) | [Model card](docs/model-card.md) | [CSV template](docs/ReturnLens-template.csv)

### Authorized local research setup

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

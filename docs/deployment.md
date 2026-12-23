# Publishing ReturnLens

## Release boundary

The public container trains a separate model from generated transactions and serves all 12 React pages and the FastAPI endpoints on one origin. Start it with `python -m backend.app.demo`. The private application uses `start.ps1` on loopback. Never expose the private entry point, mount research storage into the container or run research setup in a demo build.

### Synthetic data and evaluation

[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) has a CC BY 4.0 license. It identifies cancellations and lacks the required item return labels and variant history. No external records are used. The generator in ml/demo.py uses seed 48192, 24,000 orders, 125 fictional articles and a pool of 5,500 simulated shoppers. Shopper and product effects, multiple sizes, month, group, price, discount and payment affect generated return probabilities. These relationships are invented for the demonstration. The simulated calendar matches the pipeline's chronological windows. Dates do not identify historical transactions.

The generator runs in a new temporary directory. Basket features, training, validation, calibration, held-out evaluation and Isolation Forest review all use the generated population. A tree is selected by validation Brier score for SHAP support. On this small population the full refit uses the same training rows in a different order. The test period spans simulated June 27 through September 30, 2015. Compare models within this simulation only. No external validity, fraud determination or causal savings claim follows from these scores.

Only the fitted model, scored test rows and two synthetic reports plus their manifest go to .demo/. The launcher checks file hashes, report labels and identifier prefixes and uses a separate process working directory. Missing files stop startup. Checksums catch mismatches but cannot authenticate arbitrary Joblib files. Build from trusted source. The frontend displays a persistent disclosure, uses a separate review key and labels exports. API responses carry X-ReturnLens-Data. Demo uploads are processed in memory on the server. Use only fictional data.

### Private study publication audit

| Material reviewed | Publication decision |
| --- | --- |
| Project source, tests, configuration, Markdown and header-only CSV | Candidates for release under the owner's authority. Markdown includes aggregate historical metrics and methodology. Review any contractual limits on reporting those results. No open-source license has been selected for the project. |
| Four notebooks | Source only. Clear cell outputs, execution counts, attachments and widget state after running. Review code and Markdown for pasted records. |
| Source ZIP, training text, competition PDFs | Keep private. The archive also contains classification records and labels. Source fields include order, customer, device and voucher identifiers. |
| Four processed Parquet tables | Keep private. Features and scores still relate to individual orders and customers. |
| Six Joblib files including the trained basket pipeline | Keep private. Rights to distribute or serve derived models remain unverified. Never load an untrusted serialized model. |
| Three JSON reports | Keep private. Monitor and results include customer queues. Basket includes learned levels and dependence data. |
| Executive PDF, five PNG previews including docs/overview.png, future notebook exports and group CSVs | Withhold pending content, metadata, privacy and rights review. Generate new public screenshots only from the labelled synthetic demo or with authorized inputs. |
| Logs, local environments, caches, build output and browser results | Exclude. Build assets afresh. The public build emits dependency notices at /assets/licenses.md. |

The [Kaggle mirror](https://www.kaggle.com/datasets/oscarm524/predicting-returns-of-discounted-articles-sales) is a secondary source. [CC0](https://creativecommons.org/publicdomain/zero/1.0/) covers rights the person making the dedication can waive. [Another research project's assessment](https://github.com/myBytesResearch/fashion-returns-analysis/blob/main/LICENSES.md) advises against redistribution. Neither establishes permission from the original rights holders. This is a conservative release decision, not legal clearance.

Before hosting the historical product, obtain documented permission covering processing, hosting, derived models, outputs and intended users, or retrain and regenerate every artifact on appropriately licensed data. Review access controls, minimization, retention, uploads and reidentification risk separately. Never publish the current research entry point as-is.

## Single Linux service

Build for Linux x86-64 from the repository root. The context allowlist excludes all prebuilt data, reports, models, notebooks, local environments and build output. The CPU-only XGBoost wheel and native OpenMP runtime are installed in the image. Training runs during the build. Only the generated serving files cross from the training stage. A non-root worker serves the app with writable temporary storage for library caches.

```sh
docker build -t returnlens-demo .
docker run --rm --read-only --tmpfs /tmp:rw,size=128m -p 127.0.0.1:8197:8197 -e PORT=8197 returnlens-demo
```

Without Docker, use Python 3.14, Node 26 and libgomp1 on Linux x86-64.

```sh
python3.14 -m venv .public-venv
. .public-venv/bin/activate
python -m pip install --only-binary=:all: -r backend/requirements-demo.txt
python -m pip check
npm --prefix frontend ci
npm --prefix frontend run build:demo
python -m ml.demo
python -m backend.app.demo
```

HOST defaults to 127.0.0.1 outside Docker. Use 0.0.0.0 inside the service and the host-provided PORT (default 8197). Set process variables directly. Serve at the origin root and configure /healthz. Use TLS, rate limiting, request limits at ingress (1 MB for CSV, 16 KiB for prediction and policy JSON), no request body capture and no public mounts. Measure memory and latency on the target host before sharing. Do not expose the development server.

## Windows clean checkout

Use Python 3.14, Node 26 and Edge. The Windows research dependency list includes the standard XGBoost wheel. Installing dependencies does not acquire research data.

```powershell
py -3.14 -m venv .public-venv
.public-venv/Scripts/python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build:demo
.public-venv/Scripts/python -m ml.demo
.public-venv/Scripts/python -m backend.app.demo
```

## Verify the running demo

In a second PowerShell terminal run the following. Use the same PORT as the server.

```powershell
$env:PORT = '8197'
$env:RETURNLENS_TEST_DEMO = '1'
.public-venv/Scripts/python scripts/smoke_demo.py
npm.cmd --prefix frontend test
```

On Linux set the same variables with export. Run `python3 scripts/smoke_demo.py`, then in frontend run `npm ci`, `npx playwright install --with-deps chromium` and `npm test`. The GitHub workflow builds a local image, runs these checks and does not publish or deploy. Stop the local process with Ctrl+C. The independent calculator remains available using the README instructions and its own scripts/smoke_public.py check.

## Before the first push

Review the complete candidate list with `git status --short --untracked-files=all`. Stage only reviewed files. Run `python scripts/check_release.py` and inspect `git diff --cached`. The check reads the Git index, enforces a source allowlist and screens for common credential formats, output cells and accidental records. It cannot establish ownership or catch every secret. Inspect any earlier commits independently. CI runs after transfer, so run the check locally first. Confirm the owner approves the code and aggregate write-up for publication. Choose a code license separately if granting reuse rights. Keep third-party notices with the built application.

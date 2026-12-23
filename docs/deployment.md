# Publishing ReturnLens

## Release boundary

The public service compares current costs and proposed policy outcomes for visitor-entered period totals. It shares the local scenario formula and React charts. It never trains, fetches or loads the historical dataset. No model predictions, order search, profile queues or uploads are available from this entry point. All twelve local pages remain in the research build. Keep the local API on loopback. A private disk attached to a public research API would still expose records through its routes.

| Material reviewed | Publication decision |
| --- | --- |
| Project source, tests, configuration, Markdown and header-only CSV | Candidates for release under the owner's authority. Markdown includes aggregate historical metrics and methodology. Review any contractual limits on reporting those results. No open-source license has been selected for the project. |
| Four notebooks | Source only. Clear cell outputs, execution counts, attachments and widget state after running. Review code and Markdown for pasted records. |
| Source ZIP, training text, competition PDFs | Keep private. The archive also contains classification records and labels. Source fields include order, customer, device and voucher identifiers. |
| Four processed Parquet tables | Keep private. Features and scores still relate to individual orders and customers. |
| Six Joblib files including the trained basket pipeline | Keep private. Rights to distribute or serve derived models remain unverified. Never load an untrusted serialized model. |
| Three JSON reports | Keep private. Monitor and results include customer queues. Basket includes learned levels and dependence data. |
| Executive PDF, five PNG previews including docs/overview.png, future notebook exports and group CSVs | Withhold pending content, metadata, privacy and rights review. Generate new public screenshots only from the empty calculator or with authorized inputs. |
| Logs, local environments, caches, build output and browser results | Exclude. Build assets afresh. The public build emits dependency notices at /assets/licenses.md. |

The [Kaggle mirror](https://www.kaggle.com/datasets/oscarm524/predicting-returns-of-discounted-articles-sales) is a secondary source. [CC0](https://creativecommons.org/publicdomain/zero/1.0/) covers rights the person making the dedication can waive. [Another research project's assessment](https://github.com/myBytesResearch/fashion-returns-analysis/blob/main/LICENSES.md) advises against redistribution. Neither establishes permission from the original rights holders. This is a conservative release decision, not legal clearance.

Before hosting the historical product, obtain documented permission covering processing, hosting, derived models, outputs and intended users, or retrain and regenerate every artifact on appropriately licensed data. Review access controls, minimization, retention, uploads and reidentification risk separately. Never publish the current research entry point as-is.

## Single Linux service

Build from the repository root. The Docker build context allowlist excludes private folders. The runtime contains only the public Python service, finance function, dependencies and calculator build. No credentials, persistent disk or separate frontend host are required.

```sh
docker build -t returnlens-public .
docker run --rm --read-only -p 127.0.0.1:8197:8197 -e PORT=8197 returnlens-public
```

In another terminal run `PORT=8197 python3 scripts/smoke_public.py`. The GitHub workflow builds and checks a local container on a Linux runner without publishing an image or deploying. Run it only in an authorized repository.

For a Linux host without Docker, use the README install steps. The start command is `.venv/bin/python -m backend.app.public`. Set HOST to 0.0.0.0 inside the service and pass the host-provided PORT (default 8000). Outside Docker the default bind address is 127.0.0.1. Environment variables are read directly from the process. No dotenv loader is needed. Configure HTTP health checks at /healthz. Serve at the origin root. Provision TLS, rate limiting and a small request body limit such as 8 KiB at ingress. Disable request body capture in proxy logs and monitoring. Accept only non-sensitive aggregates.

## Windows clean checkout

Use Python 3.14 and Node 26 from the repository root. Keep the public environment separate from the research environment.

```powershell
py -3.14 -m venv .public-venv
.public-venv/Scripts/python -m pip install -r backend/requirements-public.txt
.public-venv/Scripts/python -m pip check
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build:public
$env:PORT = '8197'
.public-venv/Scripts/python -m backend.app.public
```

In a second terminal with Edge installed run the following.

```powershell
$env:PORT = '8197'
.public-venv/Scripts/python scripts/smoke_public.py
node frontend/tests/public.mjs
```

Use Ctrl+C to stop. The public build writes frontend/dist-public. The research build uses frontend/dist and start.ps1. Avoid running setup.ps1 on a public host or on a machine where you want to preserve existing fitted artifacts.

## Before the first push

Review the complete candidate list with `git status --short --untracked-files=all`. Stage only reviewed files. Run `python scripts/check_release.py` and inspect `git diff --cached`. The check reads the Git index, enforces a source allowlist and screens for common credential formats, output cells and accidental records. It cannot establish ownership or catch every secret. Inspect any earlier commits independently. CI runs after transfer, so run the check locally first. Confirm the owner approves the code and aggregate write-up for publication. Choose a code license separately if granting reuse rights. Keep third-party notices with the built application.

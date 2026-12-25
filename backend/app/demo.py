"""Launch the standalone synthetic portfolio. Run as python -m backend.app.demo."""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]


def verify(folder):
    expected = (
        "models/basket.joblib",
        "data/processed/basket_test.parquet",
        "reports/monitor.json",
        "reports/basket.json",
    )
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest.get("source") != "synthetic" or folder.resolve() != folder:
        raise RuntimeError("Expected a synthetic build")
    for name in expected:
        path = folder / name
        if (
            path.resolve() != path
            or hashlib.sha256(path.read_bytes()).hexdigest() != manifest["files"][name]
        ):
            raise RuntimeError(f"Invalid synthetic artifact: {name}")
        if (
            name.endswith(".json")
            and json.loads(path.read_text()).get("synthetic") is not True
        ):
            raise RuntimeError("Unmarked demo report")


def serve():
    started = time.monotonic()
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8197"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid PORT")
    print(f"Preparing synthetic demo for {host}:{port}", flush=True)
    folder = ROOT / ".demo"
    verify(folder)
    print("Verified synthetic artifacts. Loading model and test rows.", flush=True)
    if any(k in sys.modules for k in ("backend.app.main", "backend.app.basket")):
        raise RuntimeError("Start the demo in a separate Python process")
    # All relative research loaders run inside the verified demo directory.
    os.chdir(folder)
    if Path("frontend").exists():
        raise RuntimeError("Unexpected frontend in demo storage")
    from backend.app.main import app, orders

    for key, prefix in (
        ("orderID", "DemoO"),
        ("customerID", "DemoC"),
        ("articleID", "DemoA"),
    ):
        if not orders[key].str.startswith(prefix).all():
            raise RuntimeError("Unexpected identifiers in demo data")

    @app.get("/healthz")
    def health():
        return {"status": "ok", "synthetic": True}

    @app.middleware("http")
    async def demo_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-ReturnLens-Data"] = "synthetic"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    dist = ROOT / "frontend" / "dist-demo"
    if not (dist / "index.html").is_file():
        raise RuntimeError("Run npm --prefix frontend run build:demo")
    app.mount("/", StaticFiles(directory=dist, html=True))
    print(f"Loaded {len(orders)} synthetic rows in {time.monotonic() - started:.2f}s", flush=True)
    uvicorn.run(
        app,
        host=host,
        port=port,
        proxy_headers=False,
        access_log=False,
        limit_concurrency=32,
    )


if __name__ == "__main__":
    serve()

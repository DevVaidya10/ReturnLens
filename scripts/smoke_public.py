"""Run against the public service, using only the Python standard library."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:" + os.getenv("PORT", "8000")


def check(path, data=None, status=200):
    req = Request(
        base + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as exc:
        response = exc
    with response:
        if response.status != status:
            raise RuntimeError(f"{path} returned {response.status}, expected {status}")
        return response.read()


if __name__ == "__main__":
    assert json.loads(check("/healthz")) == {"status": "ok"}
    assert b"calculator-" in check("/")
    assert b"plotly" in check("/assets/licenses.md")
    for path in (
        "/api/report",
        "/api/orders",
        "/api/v2/model",
        "/api/v2/insights",
        "/reports/monitor.json",
        "/models/basket.joblib",
        "/data/raw/orders_train.txt",
    ):
        check(path, status=404)
    for path in ("/api/predict", "/api/v2/batch"):
        check(path, {"orders": 1}, 404)
    # Arithmetic test inputs only. No sample records are shipped.
    inputs = {
        "orders": 1,
        "sales": 100,
        "returns": 1,
        "returned_sales": 20,
        "margin": 50,
        "depreciation": 10,
        "outbound": 2,
        "pickup": 1,
        "inspection": 1,
        "fee": 0,
        "eligible": 0,
        "reduction": 50,
        "demand": 0,
    }
    result = json.loads(check("/api/scenario", inputs))
    assert result["current"]["profit"] == 34
    assert result["alt"]["profit"] == 41
    for invalid in (
        {"orders": 0},
        {"returned_sales": 101},
        {"demand": 101},
        {"customerID": 1},
        {"returns": 0},
    ):
        check("/api/scenario", inputs | invalid, 422)
    print("Public smoke checks passed")

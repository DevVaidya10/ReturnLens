"""Exercise the deployed synthetic interface from a local test runner."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:" + os.getenv("PORT", "8197")


def call(path, data=None, status=200):
    body = json.dumps(data).encode() if isinstance(data, dict) else data
    req = Request(
        base + path,
        data=body,
        headers={
            "Content-Type": "text/csv"
            if isinstance(body, bytes) and isinstance(data, bytes)
            else "application/json"
        },
    )
    try:
        response = urlopen(req, timeout=60)
    except HTTPError as exc:
        response = exc
    with response:
        assert response.status == status, (path, response.status)
        assert response.headers["X-ReturnLens-Data"] == "synthetic"
        if status == 200 and path.startswith("/api/"):
            return json.load(response)
        return response.read()


if __name__ == "__main__":
    assert json.loads(call("/healthz"))["synthetic"]
    assert b"/assets/" in call("/")
    assert b"plotly" in call("/assets/licenses.md")
    for path in (
        "/models/basket.joblib",
        "/reports/monitor.json",
        "/.demo/manifest.json",
        "/data/processed/basket_test.parquet",
        "/data/raw/orders_train.txt",
        "/.env",
        "/reports/ReturnLens-executive.pdf",
    ):
        call(path, status=404)
    r = call("/api/report")
    m = call("/api/v2/model")
    assert r["synthetic"] and m["synthetic"] and m["test"] == r["test"]
    assert r["queue"] and all(x["customerID"].startswith("DemoC") for x in r["queue"])
    start, end = r["splits"][2]
    period = f"?start={start}&end={end}"
    rows = call("/api/orders" + period)
    assert rows["count"] == r["quality"]["Test items"]
    assert all(x["orderID"].startswith("DemoO") for x in rows["rows"])
    summary = call("/api/summary" + period, {})
    assert summary["count"] == r["quality"]["Test orders"]
    assert call("/api/summary" + period, {"demand": 100})["alt"]["profit"] == 0
    assert call("/api/v2/insights" + period)["products"]
    assert call("/api/v2/optimize" + period)["choices"]
    data = {
        "category": "PG1",
        "payment": "Card",
        "price": 35,
        "discount": 12.5,
        "prior": 0,
        "avgSpend": 0,
        "recency": -1,
        "tenure": 0,
        "items": 1,
        "total": 35,
        "sizes": 1,
        "colors": 1,
        "diversity": 1,
        "popularity": 0,
        "voucher": 0,
        "season": 1,
    }
    result = call("/api/predict", data)
    assert 0 <= result["risk"] <= 1 and set(result["contributions"]) == set(m["fields"])
    call("/api/predict", data | {"total": 0}, 422)
    csv = (
        ",".join(call("/api/v2/schema"))
        + "\nDemo1,DemoA,M,Blue,PG1,Card,35,40,0,1,0,0,-1,0,0"
    )
    batch = call("/api/v2/batch", csv.encode())
    assert abs(batch["rows"][0]["risk"] - result["risk"]) < 1e-6
    assert batch["shap"] == result["contributions"]
    call("/api/v2/batch", b"invalid", 422)
    print("Synthetic API, single/batch agreement, isolation and policy checks passed")

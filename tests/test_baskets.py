import duckdb
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.basket import assets, columns, test_data as load_data
from ml.v2 import predict

client = TestClient(app)
period = {"start": "2015-06-27", "end": "2015-09-30"}


def test_history_excludes_today():
    db = duckdb.connect()
    db.execute("create view d as from 'data/processed/baskets.parquet'")
    # A repeated shopper with multiple same-day baskets
    row = db.execute("""select customerID,orderDate,min(prior),max(prior) from d
    group by customerID,orderDate having count(distinct orderID)>1 and min(prior)>0 limit 1""").fetchone()
    n = db.execute(
        "select count(distinct orderID) from d where customerID=? and orderDate<?",
        row[:2],
    ).fetchone()[0]
    assert row[2] == row[3] == n


def test_batch():
    d = load_data()
    df = d[
        d.orderID == d.loc[(d["items"] == 2) & (d.prior == 0), "orderID"].iloc[0]
    ].copy()
    df["rrp"] = (df.price / (1 - df.discount / 100)).round(2)
    text = df[columns].to_csv(index=False)
    res = client.post("/api/v2/batch", content=text)
    assert res.status_code == 200, res.text
    rows = res.json()["rows"]
    assert len(rows) == 2
    assert np.allclose(df.risk, [r["risk"] for r in rows])
    assert np.isclose(sum(r["exposure"] for r in rows), rows[0]["orderExposure"])
    for bad in [
        "",
        "invalid",
        text.replace(df.orderID.iloc[0], "=formula"),
        text + text.splitlines()[-1],
    ]:
        assert client.post("/api/v2/batch", content=bad).status_code == 422
    assert client.post("/api/v2/batch", content="x" * 1000001).status_code == 413


def test_analytics():
    report, bundle = assets()
    d = load_data()
    assert np.allclose(predict(bundle, d.iloc[:10]), d.risk.iloc[:10])
    assert len(report["thresholds"]) == 100
    r = client.get("/api/v2/insights", params=period).json()
    assert sum(g["Items"] for g in r["segment"]) == len(d)
    assert sum(g["Customers"] for g in r["rfm"]) == d.customerID.nunique()
    assert r["products"]
    assert client.get(
        "/api/v2/insights", params={**period, "category": "none"}
    ).json() == {"count": 0}
    for effect in [0, 25]:
        data = client.get(
            "/api/v2/optimize", params={**period, "budget": 50, "effect": effect}
        ).json()
        assert all(r["Spend"] <= 50 for r in data["choices"])
        assert data["choices"][0]["Net"] >= 0
        if effect == 0:
            assert data["choices"][0]["Contacts"] == 0

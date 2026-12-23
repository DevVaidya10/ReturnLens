from pathlib import Path
import nbformat
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app, report, orders
from backend.app.services.finance import scenario
from ml.v2 import fields
from ml.feature_engineering import engineer

client = TestClient(app)
start, end, *_ = report["splits"][2]
period = dict(start=start, end=end)


def test_history():
    df = pd.DataFrame(
        dict(
            customerID=["a", "a", "a", "b"],
            orderDate=[1, 1, 2, 3],
            price=[10] * 4,
            rrp=[20] * 4,
        )
    )
    out = engineer(df)
    assert out.prior.tolist() == [0, 0, 2, 0]
    assert out.discount.eq(50).all()
    a, b, c = report["splits"]
    assert a[1] < b[0] and b[1] < c[0]


def test_prediction():
    row = orders[
        orders.payment.isin(report["payment"])
        & orders.category.isin(report["category"])
    ].iloc[0]
    payload = row[fields].to_dict()
    data = client.post("/api/predict", json=payload).json()
    assert data["risk"] == pytest.approx(row.risk)
    assert len(data["contributions"]) == len(fields)
    assert client.post("/api/predict", json={**payload, "price": -1}).status_code == 422


def test_financial():
    base = scenario(10, 1000, 2, 200, 40, 10, 4, 5, 2)
    assert base["profit"] == 400 - 40 - 14 - 20 - 80
    alt = scenario(10, 1000, 2, 200, 40, 10, 4, 5, 2, 4, 50, 50, 10)
    assert alt["returns"] == 0.9
    assert alt["profit"] == pytest.approx(0.9 * (400 - 40 - 7 - 10 - 40 + 2))


def test_summary():
    d = client.post("/api/summary", params=period, json={}).json()
    assert d["count"] == orders.orderID.nunique()
    assert d["current"]["returns"] == pytest.approx(orders.risk.sum())
    assert sum(x["Items"] for x in d["groups"]) == len(orders)
    assert (
        client.post("/api/summary", params=period, json={"eligible": 101}).status_code
        == 422
    )
    assert (
        client.get("/api/orders", params={**period, "sort": "invalid"}).status_code
        == 422
    )
    assert client.post(
        "/api/summary", params={**period, "category": "absent"}, json={}
    ).json() == {"count": 0}


def test_notebooks():
    for path in Path("notebooks").glob("*.ipynb"):
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        scope = {}
        for cell in book.cells:
            if cell.cell_type == "code":
                exec(cell.source, scope)

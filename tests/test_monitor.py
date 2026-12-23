import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app, report, orders
from ml.monitor import drift

client = TestClient(app)
period = {"start": "2015-06-27", "end": "2015-09-30"}


def test_stability():
    ref = np.repeat([1, 2, 3], 50)
    assert drift(ref, ref) == (0, 0)
    psi, ks = drift(ref, ref + 10)
    assert psi > 0 and ks == 1
    for group in ["Customer", "Month", "Category"]:
        assert sum(
            r["Items"] for r in report["stability"] if r["Group"] == group
        ) == len(orders)
    assert np.sum(report["matrix"]) == len(orders)
    assert all(
        x["Returns"] <= x["Items"] and x["Orders"] <= x["Items"]
        for x in report["queue"]
    )


def test_no_double_charging():
    def costs(category):
        data = client.post(
            "/api/summary", params={**period, "category": category}, json={}
        ).json()
        return data["current"]["costs"]["Outbound shipping"]

    assert costs("") == pytest.approx(4 * orders.orderID.nunique())
    assert sum(costs(k) for k in orders.category.unique()) == pytest.approx(costs(""))


def test_universal_strategy():
    response = client.get(
        "/api/v2/optimize", params={**period, "budget": 1000000}
    ).json()
    universal = next(r for r in response["choices"] if r["Strategy"] == "Universal")
    assert universal["Contacts"] == orders.orderID.nunique()
    assert universal["Net"] <= response["choices"][0]["Net"]

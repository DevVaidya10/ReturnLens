from datetime import date
from pathlib import Path
from functools import lru_cache
import json

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from ml.v2 import predict as estimate, contributions, fields
from backend.app.services.finance import scenario
from backend.app.basket import router, assets, selected, test_data

app = FastAPI(title="ReturnLens")
app.include_router(router)
report = json.loads(Path("reports/monitor.json").read_text())
meta, bundle = assets()
if report["best"] != meta["best"]:
    raise RuntimeError("Regenerate monitoring with python -m ml.monitor")
report.update(meta["levels"])
orders = test_data()


@app.get("/api/report")
def metadata():
    return {
        **report,
        "groups": sorted(orders.category.unique()),
        "importance": meta["importance"],
        "reliability": meta["reliability"],
        "test": meta["test"],
    }


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    price: float = Field(gt=0, le=1e6)
    discount: float = Field(ge=-1000, lt=100)
    category: str
    payment: str
    prior: int = Field(ge=0, le=1000000)
    avgSpend: float = Field(ge=0, le=1e7)
    recency: int = Field(ge=-1, le=100000)
    tenure: int = Field(ge=0, le=100000)
    items: int = Field(ge=1, le=5000)
    total: float = Field(gt=0, le=5e9)
    sizes: int = Field(ge=1)
    colors: int = Field(ge=1)
    diversity: int = Field(ge=1)
    popularity: int = Field(ge=0, le=1e8)
    voucher: int = Field(ge=0, le=1)
    season: int = Field(ge=1, le=12)


@app.post("/api/predict")
def predict(payload: Prediction):
    p = payload
    if p.category not in report["category"] or p.payment not in report["payment"]:
        raise HTTPException(422, "Unsupported category or payment")
    if (
        (p.items == 1 and p.total != p.price)
        or (p.items > 1 and p.total <= p.price)
        or max(p.sizes, p.colors) + p.diversity - 1 > p.items
    ):
        raise HTTPException(422, "Check basket total, variants and group count")
    if (not p.prior and (p.avgSpend or p.tenure or p.recency != -1)) or (
        p.prior and (p.recency < 1 or p.tenure < p.recency or not p.avgSpend)
    ):
        raise HTTPException(422, "Check purchase history")
    x = pd.DataFrame([p.model_dump()])[fields]
    return dict(
        risk=float(estimate(bundle, x)[0]),
        contributions=contributions(bundle, x).iloc[0].to_dict(),
    )


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    margin: float = Field(default=35, ge=0, le=100)
    depreciation: float = Field(default=12, ge=0, le=100)
    outbound: float = Field(default=4, ge=0, le=1000)
    pickup: float = Field(default=5, ge=0, le=1000)
    inspection: float = Field(default=2, ge=0, le=1000)
    fee: float = Field(default=3, ge=0, le=1000)
    eligible: float = Field(default=50, ge=0, le=100)
    reduction: float = Field(default=10, ge=0, le=100)
    demand: float = Field(default=2, ge=0, le=100)


@app.post("/api/summary")
def summary(start: date, end: date, settings: Settings, category: str = ""):
    df = selected(start, end, category)
    if df.empty:
        return {"count": 0}

    def grouped(key):
        return (
            df.groupby(key)
            .agg(
                Items=("risk", "size"),
                Observed=("returned", "mean"),
                Predicted=("risk", "mean"),
            )
            .reset_index()
            .to_dict("records")
        )

    base = settings.model_dump(exclude={"fee", "eligible", "reduction", "demand"})
    totals = (
        int(df.orderID.nunique()),
        float(df.price.sum()),
        float(df.risk.sum()),
        float(df.merchandise.sum()),
    )
    shipping_units = float((1 / df["items"]).sum())
    base["shipping_units"] = shipping_units
    current = scenario(*totals, **base)
    alt = scenario(*totals, shipping_units=shipping_units, **settings.model_dump())
    full = scenario(
        *totals, shipping_units=shipping_units, **{**settings.model_dump(), "demand": 0}
    )["profit"]
    return dict(
        count=totals[0],
        items=len(df),
        rate=float(df.returned.mean()),
        high=int((df.groupby("orderID").risk.max() >= 0.5).sum()),
        months=grouped("month"),
        groups=sorted(grouped("category"), key=lambda x: -x["Observed"]),
        current=current,
        alt=alt,
        full=full,
    )


@app.get("/api/orders")
def browse(
    start: date,
    end: date,
    category: str = "",
    q: str = "",
    sort: str = "risk",
    desc: bool = True,
    page: int = 0,
):
    cols = [
        "orderID",
        "orderDate",
        "articleID",
        "items",
        "category",
        "price",
        "discount",
        "prior",
        "payment",
        "returned",
        "risk",
    ]
    if sort not in cols or page < 0:
        raise HTTPException(422, "Invalid sort or page")
    df = selected(start, end, category)[cols]
    if q:
        df = df[df.orderID.str.contains(q, case=False, regex=False)]
    rows = (
        df.sort_values(sort, ascending=not desc).iloc[page * 25 : page * 25 + 25].copy()
    )
    rows.orderDate = rows.orderDate.dt.strftime("%Y-%m-%d")
    return dict(count=len(df), rows=rows.round(4).to_dict("records"))


if Path("frontend/dist").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))

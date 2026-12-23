from datetime import date
from functools import lru_cache
import csv, io, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy.stats import norm
from fastapi import APIRouter, HTTPException, Request, Query
from ml.v2 import predict, contributions

router = APIRouter(prefix="/api/v2")


@lru_cache(maxsize=1)
def assets():
    return json.loads(Path("reports/basket.json").read_text()), joblib.load(
        "models/basket.joblib"
    )


@router.get("/model")
def details():
    return assets()[0]


@lru_cache(maxsize=1)
def test_data():
    df = pd.read_parquet("data/processed/basket_test.parquet")
    df["merchandise"] = df.price * df.risk
    df["cohort"] = df.firstDate.dt.strftime("%Y-%m")
    df["month"] = df.orderDate.dt.strftime("%Y-%m")
    df["segment"] = np.where(df.prior > 0, "Repeat", "First day")
    df["discountBand"] = pd.cut(
        df.discount,
        [-np.inf, 0, 20, 40, 60, np.inf],
        labels=["No discount", "0–20%", "20–40%", "40–60%", "Above 60%"],
    )
    return df


def summarize(df, key):
    return (
        df.groupby(key, observed=True)
        .agg(
            Items=("risk", "size"),
            Returns=("returned", "sum"),
            Rate=("returned", "mean"),
            Expected=("risk", "sum"),
            Value=("merchandise", "sum"),
        )
        .reset_index()
    )


def compare(df, flag):
    # Cluster-robust influence-function SE for the difference of two means.
    if min(flag.sum(), (~flag).sum()) < 30:
        return None
    y = df.returned
    a, b = y[flag].mean(), y[~flag].mean()
    influence = np.where(flag, (y - a) / flag.sum(), -(y - b) / (~flag).sum())
    clustered = pd.Series(influence, index=df.index).groupby(df.customerID).sum()
    se = np.linalg.norm(clustered)
    if len(clustered) < 30 or se == 0:
        return None
    return dict(
        gap=a - b,
        low=a - b - 1.96 * se,
        high=a - b + 1.96 * se,
        p=float(2 * norm.sf(abs(a - b) / se)),
    )


def products(df):
    stats = summarize(df, "articleID")
    stats = stats[stats.Items >= 30].copy()
    n = stats.Items
    r = stats.Rate
    stats["Wilson low"] = (
        r + 1.96**2 / (2 * n) - 1.96 * np.sqrt(r * (1 - r) / n + 1.96**2 / (4 * n * n))
    ) / (1 + 1.96**2 / n)
    return stats.sort_values("Wilson low", ascending=False)


def rfm(df, end):
    customers = df.groupby("customerID").agg(
        last=("orderDate", "max"),
        Frequency=("orderID", "nunique"),
        Monetary=("price", "sum"),
        Returns=("returned", "sum"),
    )
    customers["Recency"] = (pd.Timestamp(end) - customers["last"]).dt.days
    customers["Group"] = np.select(
        [
            customers.Recency > 30,
            (customers.Frequency >= 2)
            & (customers.Monetary >= customers.Monetary.median()),
            customers.Frequency >= 2,
        ],
        ["Inactive >30d", "Active repeat · upper spend", "Active repeat · lower spend"],
        "Active one-time",
    )
    return (
        customers.groupby("Group")
        .agg(
            Customers=("last", "size"),
            Days=("Recency", "mean"),
            Orders=("Frequency", "mean"),
            Spend=("Monetary", "mean"),
            Returns=("Returns", "mean"),
        )
        .reset_index()
    )


@lru_cache(maxsize=4)
def selected(start, end, category):
    df = test_data()
    f = df.orderDate.between(pd.Timestamp(start), pd.Timestamp(end))
    if category:
        f &= df.category == category
    return df.loc[f]


@router.get("/insights")
def insights(start: date, end: date, category: str = "", article: str = ""):
    df = selected(start, end, category)
    if df.empty:
        return {"count": 0}

    def rows(data):
        return data.to_dict("records")

    top = products(df)
    target = df[df.articleID == article] if article else df
    return dict(
        count=len(df),
        orders=df.orderID.nunique(),
        rate=df.returned.mean(),
        expected=df.risk.sum(),
        value=df.merchandise.sum(),
        groups=sorted(test_data().category.unique()),
        rfm=rows(rfm(df, end)),
        products=rows(top.head(60)),
        volume=rows(top.nlargest(15, "Returns")),
        discountTest=compare(df, df.discount > 20),
        repeatTest=compare(df, df.prior > 0),
        articleTest=compare(df, df.articleID == article) if article else None,
        categories=rows(summarize(df, "category")),
        high=int((df.groupby("orderID").risk.max() >= 0.5).sum()),
        **{
            k: rows(
                summarize(target if k in ("sizeCode", "colorCode") else df, k).nlargest(
                    30, "Items"
                )
            )
            for k in [
                "segment",
                "cohort",
                "month",
                "discountBand",
                "sizeCode",
                "colorCode",
            ]
        },
    )


@router.get("/optimize")
def optimize(
    start: date,
    end: date,
    category: str = "",
    budget: float = Query(500, ge=0, le=1e7),
    cost: float = Query(1, ge=0.01, le=1000),
    effect: float = Query(10, ge=0, le=100),
    friction: float = Query(0, ge=0, le=100),
    threshold: int = Query(50, ge=0, le=100),
    damage: float = Query(12, ge=0, le=100),
    margin: float = Query(35, ge=0, le=100),
    handling: float = Query(2, ge=0, le=1000),
):
    df = selected(start, end, category)
    if df.empty:
        return {"count": 0}
    groups = df.groupby("orderID").agg(
        units=("risk", "sum"),
        value=("merchandise", "sum"),
        sales=("price", "sum"),
        peak=("risk", "max"),
    )
    groups["benefit"] = (
        (groups.units * handling + groups.value * (margin + damage) / 100)
        * effect
        / 100
    )
    groups["drag"] = groups.sales * margin / 100 * friction / 100
    groups["net"] = groups.benefit - groups.drag - cost
    choices = []
    for strategy, ranked in [
        ("Net value", groups[groups.net > 0].sort_values("net", ascending=False)),
        (
            "Highest risk",
            groups[groups.peak >= threshold / 100].sort_values("peak", ascending=False),
        ),
        ("Universal", groups),
        ("No outreach", groups.iloc[:0]),
    ]:
        if strategy == "Universal" and len(groups) * cost > budget:
            choices.append(
                dict(
                    Strategy="Universal (over budget)",
                    Contacts=0,
                    Spend=0,
                    Prevented=0,
                    BreakEvenCost=None,
                    Net=0,
                )
            )
            continue
        part = ranked.head(int(budget / cost))
        choices.append(
            dict(
                Strategy=strategy,
                Contacts=len(part),
                Spend=cost * len(part),
                Prevented=part.units.sum() * effect / 100,
                BreakEvenCost=(part.benefit.sum() - part.drag.sum()) / len(part)
                if len(part)
                else None,
                Net=part.net.sum(),
            )
        )
    return dict(count=len(groups), choices=choices)


columns = [
    "orderID",
    "articleID",
    "sizeCode",
    "colorCode",
    "category",
    "payment",
    "price",
    "rrp",
    "voucher",
    "season",
    "prior",
    "avgSpend",
    "recency",
    "tenure",
    "popularity",
]


@router.get("/schema")
def schema():
    return columns


def parse(text, levels):
    reader = csv.reader(io.StringIO(text), strict=True)
    if next(reader, None) != columns:
        raise ValueError("Use the exact CSV header supplied.")
    records = []
    for n, row in enumerate(reader, 2):
        if n > 5001:
            raise ValueError("Limit 5,000 items.")
        if len(row) != len(columns):
            raise ValueError(f"Row {n} has the wrong number of columns.")
        for v in row[:6]:
            if not v or len(v) > 64 or not v.isascii() or not v.isalnum():
                raise ValueError(f"Row {n} requires alphanumeric codes.")
        if any(row[columns.index(k)] not in levels[k] for k in levels):
            raise ValueError(f"Row {n} has an unknown category or payment.")
        for j, v in enumerate(row[6:]):
            try:
                num = float(v)
            except ValueError:
                raise ValueError(f"Row {n} contains a missing or invalid number.")
            lo, hi = [
                (0.01, 1e6),
                (0.01, 1e6),
                (0, 1),
                (1, 12),
                (0, 1e6),
                (0, 1e7),
                (-1, 1e5),
                (0, 1e5),
                (0, 1e8),
            ][j]
            if not lo <= num <= hi or (j not in (0, 1, 5) and not num.is_integer()):
                raise ValueError(f"Row {n} has invalid {columns[j + 6]}.")
            row[j + 6] = num
        records.append(row)
    if not records:
        raise ValueError("Include at least one item.")
    d = pd.DataFrame(records, columns=columns)
    if d.duplicated().any():
        raise ValueError("Duplicate rows detected. Supply one distinct row per item.")
    g = d.groupby("orderID")
    if (
        (
            g[["payment", "season", "prior", "avgSpend", "recency", "tenure"]].nunique()
            > 1
        )
        .any()
        .any()
    ):
        raise ValueError("Conflicting order details.")
    if (
        (d.prior == 0) & ((d.recency != -1) | (d.tenure != 0) | (d.avgSpend != 0))
        | (
            (d.prior > 0)
            & ((d.recency < 1) | (d.tenure < d.recency) | (d.avgSpend <= 0))
        )
    ).any():
        raise ValueError(
            "Inconsistent history. First purchases require prior 0, avgSpend 0, recency -1 and tenure 0."
        )
    d["items"] = g.price.transform("size")
    d["total"] = g.price.transform("sum")
    d["diversity"] = g.category.transform("nunique")
    d["discount"] = 100 * (1 - d.price / d.rrp)
    a = d.groupby(["orderID", "articleID"])
    d["sizes"] = a.sizeCode.transform("nunique")
    d["colors"] = a.colorCode.transform("nunique")
    return d


@router.post("/batch")
async def batch(request: Request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 1000000:
            raise HTTPException(413, "Limit 1 MB.")
        body.extend(chunk)
    report, bundle = assets()
    try:
        d = parse(body.decode("utf-8-sig"), report["levels"])
    except (ValueError, csv.Error) as e:
        raise HTTPException(422, str(e))
    d["risk"] = predict(bundle, d)
    d["returnedValue"] = d.risk * d.price
    d["exposure"] = d.risk * 2 + d.returnedValue * 0.47
    d["orderExposure"] = d.groupby("orderID").exposure.transform("sum")
    sv = contributions(bundle, d.iloc[:1]).iloc[0]
    return dict(
        rows=d[
            [
                "orderID",
                "articleID",
                "sizeCode",
                "colorCode",
                "risk",
                "returnedValue",
                "exposure",
                "orderExposure",
            ]
        ].to_dict("records"),
        shap=sv.to_dict(),
    )

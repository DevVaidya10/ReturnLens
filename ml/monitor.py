"""Historical monitoring and dashboard metadata for the selected V2 model."""

import json
from pathlib import Path
import duckdb
import joblib
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import (
    roc_auc_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve,
)
from ml.v2 import predict, path
from ml.anomaly_detection import review


def drift(ref, cur):
    edges = np.unique(np.quantile(ref, np.arange(0.1, 1, 0.1)))

    def shares(values):
        bins = (
            np.bincount(np.searchsorted(edges, values), minlength=len(edges) + 1) + 0.5
        )
        return bins / bins.sum()

    p, q = shares(ref), shares(cur)
    return float(((q - p) * np.log(q / p)).sum()), float(
        ks_2samp(ref, cur, method="asymp").statistic
    )


def performance(d):
    y = d.returned
    return dict(
        Items=len(d),
        Observed=float(y.mean()),
        Predicted=float(d.risk.mean()),
        Brier=float(((y - d.risk) ** 2).mean()),
        ROC=float(roc_auc_score(y, d.risk)) if y.nunique() > 1 else None,
    )


def monitor():
    model = joblib.load("models/basket.joblib")
    report = json.loads(Path("reports/basket.json").read_text())
    test = pd.read_parquet(path / "basket_test.parquet")
    source = duckdb.read_parquet(str(path / "baskets.parquet"))
    ref = source.filter("orderDate between '2015-03-23' and '2015-05-31'").df()
    ref["risk"] = predict(model, ref)
    stability = []
    changes = []
    for key, groups in [
        ("Month", test.orderDate.dt.strftime("%Y-%m")),
        ("Category", test.category),
        ("Customer", np.where(test.prior > 0, "Repeat", "First day")),
    ]:
        for segment, d in test.groupby(groups):
            stability.append(dict(Group=key, Segment=segment, **performance(d)))
            if key == "Month":
                for field in [
                    "risk",
                    "items",
                    "price",
                    "discount",
                    "prior",
                    "total",
                    "sizes",
                ]:
                    psi, ks = drift(ref[field], d[field])
                    changes.append(dict(Month=segment, Feature=field, PSI=psi, KS=ks))

    def curve(x, y):
        i = np.linspace(0, len(x) - 1, 200, dtype=int)
        return [x[i].tolist(), y[i].tolist()]

    curves = {}
    for label, d in [("Validation", ref), ("Test", test)]:
        p, r, _ = precision_recall_curve(d.returned, d.risk)
        curves[label] = dict(
            roc=curve(*roc_curve(d.returned, d.risk)[:2]), pr=curve(r, p)
        )
    total, orders = source.aggregate("count(*),count(distinct orderID)").fetchall()[0]
    out = dict(
        best=report["best"],
        reference=performance(ref),
        stability=stability,
        changes=changes,
        curves=curves,
        matrix=confusion_matrix(test.returned, test.risk >= 0.5).tolist(),
        queue=review(test),
        quality={
            "Eligible items": total,
            "Eligible orders": orders,
            "Test items": len(test),
            "Test orders": int(test.orderID.nunique()),
        },
        splits=[
            ["2014-01-01", "2015-03-22"],
            ["2015-03-23", "2015-05-31"],
            ["2015-06-27", "2015-09-30"],
        ],
    )
    Path("reports/monitor.json").write_text(json.dumps(out, allow_nan=False))


if __name__ == "__main__":
    monitor()

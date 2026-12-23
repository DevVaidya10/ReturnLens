"""ReturnLens basket-aware item return experiment."""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    brier_score_loss,
    roc_auc_score,
    precision_recall_curve,
    auc,
    confusion_matrix,
)
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

base = ["price", "discount", "prior", "category", "payment"]
basket = ["items", "total", "sizes", "colors", "diversity"]
history = ["avgSpend", "recency", "tenure", "popularity"]
fields = base + basket + history + ["voucher", "season"]
path = Path("data/processed")


def encode(df, levels):
    x = df[fields].copy()
    for k in levels:
        x[k] = pd.Categorical(
            x[k].where(x[k].isin(levels[k])), categories=levels[k]
        ).codes
    return (
        pd.get_dummies(x, columns=list(levels), dtype=float)
        .reindex(
            columns=[c for c in fields if c not in levels]
            + [f"{k}_{i}" for k in levels for i in range(len(levels[k]))],
            fill_value=0,
        )
        .astype("float32")
    )


def metrics(y, p):
    pre, rec, _ = precision_recall_curve(y, p)
    tn, fp, fn, tp = confusion_matrix(y, p >= 0.5, labels=[0, 1]).ravel()
    return dict(
        ROC=float(roc_auc_score(y, p)),
        Brier=float(brier_score_loss(y, p)),
        PR=float(auc(rec, pre)),
        Precision=float(tp / max(tp + fp, 1)),
        Recall=float(tp / max(tp + fn, 1)),
        F1=float(2 * tp / max(2 * tp + fp + fn, 1)),
    )


def predict(bundle, df):
    model, levels, cal = bundle
    p = model.predict_proba(encode(df, levels))[:, 1]
    return cal.predict_proba(p.reshape(-1, 1))[:, 1] if cal else p


def contributions(bundle, df):
    import shap

    model, levels, _ = bundle
    x = encode(df, levels)
    sv = shap.TreeExplainer(model)(x, check_additivity=False)
    values = sv.values
    if values.ndim == 3:
        values = values[:, :, 1]
    v = pd.DataFrame(values, columns=x.columns)
    return pd.DataFrame(
        {
            k: v.filter(regex="^" + k + "_").sum(axis=1) if k in levels else v[k]
            for k in fields
        }
    )


def train():
    import optuna
    from lightgbm import LGBMClassifier
    from catboost import CatBoostClassifier
    import duckdb

    db = duckdb.connect(config={"threads": 2})
    db.execute("create view d as select * from 'data/processed/baskets.parquet'")

    def subset(where, sample=""):
        return db.execute(
            f"select * from d where {where} order by hash(orderID,articleID,sizeCode,colorCode),orderID,articleID,sizeCode,colorCode {sample}"
        ).df()

    # deterministic training sample for equal compute budgets
    tr = subset("orderDate<'2015-03-23'", "limit 200000")
    va = subset("orderDate between '2015-03-23' and '2015-05-31'")
    ca = subset("orderDate between '2015-06-01' and '2015-06-26'")
    levels = {k: sorted(tr[k].unique().tolist()) for k in ["category", "payment"]}
    x, y = encode(tr, levels), tr.returned
    vx = encode(va, levels)
    folds = []
    for a, b in [
        ("2014-09-01", "2014-11-01"),
        ("2014-11-01", "2015-01-01"),
        ("2015-01-01", "2015-03-23"),
    ]:
        folds.append((tr.orderDate < a, tr.orderDate.between(a, b, inclusive="left")))

    def boost(params):
        return XGBClassifier(
            n_jobs=3, random_state=42, n_estimators=100, tree_method="hist", **params
        )

    def objective(t):
        params = dict(
            max_depth=t.suggest_int("max_depth", 3, 7),
            learning_rate=t.suggest_float("learning_rate", 0.05, 0.18),
            min_child_weight=t.suggest_int("min_child_weight", 5, 60),
        )
        losses = []
        for i, j in folds:
            clf = boost(params).fit(x[i], y[i])
            losses.append(float(brier_score_loss(y[j], clf.predict_proba(x[j])[:, 1])))
        t.set_user_attr("folds", losses)
        return np.mean(losses)

    study = optuna.create_study(
        sampler=optuna.samplers.TPESampler(seed=42, n_startup_trials=3)
    )
    study.optimize(objective, n_trials=6)
    candidates = {
        "Logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=300)),
        "Forest": RandomForestClassifier(
            n_estimators=50,
            max_depth=10,
            min_samples_leaf=40,
            n_jobs=3,
            random_state=42,
        ),
        "XGBoost": boost(study.best_params),
        "LightGBM": LGBMClassifier(
            random_state=42, n_jobs=3, verbosity=-1, n_estimators=120
        ),
        "CatBoost": CatBoostClassifier(
            iterations=160,
            learning_rate=0.1,
            verbose=False,
            random_seed=42,
            thread_count=3,
            allow_writing_files=False,
        ),
    }
    results = {"Dummy": metrics(va.returned, np.full(len(va), y.mean()))}
    for name, m in candidates.items():
        m.fit(x, y)
        results[name] = metrics(va.returned, m.predict_proba(vx)[:, 1])
        print(name, results[name], flush=True)
    best = min(
        ["Forest", "XGBoost", "LightGBM", "CatBoost"], key=lambda k: results[k]["Brier"]
    )
    from sklearn.base import clone

    full = db.execute(
        "select "
        + ",".join(fields)
        + ",returned from d where orderDate<'2015-03-23' order by orderDate,orderID,articleID,sizeCode,colorCode"
    ).df()
    full_count = len(full)
    challenger = clone(candidates[best]).fit(encode(full, levels), full.returned)
    del full
    label = best + " full"
    candidates[label] = challenger
    results[label] = metrics(va.returned, challenger.predict_proba(vx)[:, 1])
    if results[label]["Brier"] < results[best]["Brier"]:
        best = label
    model = candidates[best]
    ablation = {}
    for name, omit in [
        ("Basket", basket),
        ("History", history + ["prior"]),
        ("Payment", ["payment"]),
    ]:
        cols = [k for k in x if k.split("_")[0] not in omit]
        ablation[name] = metrics(
            va.returned,
            boost(study.best_params).fit(x[cols], y).predict_proba(vx[cols])[:, 1],
        )["Brier"]
    raw = model.predict_proba(encode(ca, levels))[:, 1]
    # reserve latter half of calibration dates to compare mapping
    i = ca.orderDate < "2015-06-14"
    cal = LogisticRegression().fit(raw[i, None], ca.returned[i])
    mapped = cal.predict_proba(raw[~i, None])[:, 1]
    losses = [float(brier_score_loss(ca.returned[~i], v)) for v in (raw[~i], mapped)]
    if losses[1] >= losses[0]:
        cal = None
    bundle = (model, levels, cal)
    joblib.dump(bundle, "models/basket.joblib")
    sample = va.iloc[:400].reset_index(drop=True)
    sv = contributions(bundle, sample)
    te = subset("orderDate>='2015-06-27'")
    te["risk"] = predict(bundle, te).astype(float)
    te.to_parquet(path / "basket_test.parquet", index=False)
    observed, estimated = calibration_curve(
        te.returned, te.risk, n_bins=10, strategy="uniform"
    )
    audit = ca.loc[~i]
    prob = predict(bundle, audit)
    thresholds = []
    for t in range(1, 101):
        hit = prob >= t / 100
        tp = int(audit.returned[hit].sum())
        thresholds.append(
            dict(
                cutoff=t,
                precision=tp / max(1, int(hit.sum())),
                recall=tp / int(audit.returned.sum()),
                contacts=int(hit.sum()),
                returns=tp,
            )
        )
    report = dict(
        full_count=full_count,
        best=best,
        thresholds=thresholds,
        hist=np.histogram(te.risk, bins=np.linspace(0, 1, 21))[0].tolist(),
        validation=results,
        ablation=ablation,
        calibration=losses,
        levels=levels,
        fields=fields,
        folds=study.best_trial.user_attrs["folds"],
        params=study.best_params,
        test=metrics(te.returned, te.risk),
        reliability=[estimated.tolist(), observed.tolist()],
        importance=sv.abs().mean().to_dict(),
        dependence={
            k: [sample[k].tolist(), sv[k].tolist()]
            for k in ["price", "items", "prior", "discount"]
        },
        correlation=tr[["price", "discount", "items", "prior", "recency", "returned"]]
        .corr()
        .round(3)
        .to_dict(),
        trials=[dict(t.params, loss=t.value) for t in study.trials],
    )
    Path("reports/basket.json").write_text(json.dumps(report, allow_nan=False))
    print(best, report["test"])


if __name__ == "__main__":
    train()

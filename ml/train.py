import json
from pathlib import Path
import joblib
import numpy as np
import shap
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.base import clone
from xgboost import XGBClassifier
from ml.preprocessing import clean
from ml.feature_engineering import engineer, split
from ml.evaluate import evaluate
from ml.anomaly_detection import review

numeric = ["price", "discount", "prior"]
categorical = ["category", "payment"]
fields = numeric + categorical


def explain(model, frame):
    prep, clf = model.steps[0][1], model.steps[1][1]
    x = prep.transform(frame)
    if isinstance(clf, DummyClassifier):
        return np.zeros((len(frame), len(fields)))
    if isinstance(clf, LogisticRegression):
        values = shap.LinearExplainer(clf, (joblib.load("models/mean.joblib"), None))(
            x
        ).values
    else:
        values = shap.TreeExplainer(clf)(x, check_additivity=False).values
        if values.ndim == 3:
            values = values[:, :, 1]
    cut = len(numeric) + len(prep.named_transformers_["cat"].categories_[0])
    return np.column_stack(
        [values[:, :3], values[:, 3:cut].sum(1), values[:, cut:].sum(1)]
    )


def train():
    for d in ("models", "data/processed", "reports"):
        Path(d).mkdir(parents=True, exist_ok=True)
    raw, quality = clean()
    print(quality, flush=True)
    data = engineer(raw)
    tr, va, te = split(data)
    prep = ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical,
            ),
        ]
    )
    classifiers = {
        "Dummy": DummyClassifier(),
        "Logistic": LogisticRegression(max_iter=500),
        "Random forest": RandomForestClassifier(
            n_estimators=80,
            max_depth=10,
            min_samples_leaf=30,
            n_jobs=3,
            random_state=42,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=140, max_depth=4, learning_rate=0.07, n_jobs=3, random_state=42
        ),
    }
    results = {}
    for name, clf in classifiers.items():
        model = Pipeline([("prepare", clone(prep)), ("classifier", clf)]).fit(
            tr[fields], tr.returned
        )
        results[name] = evaluate(model, va[fields], va.returned)
        print(name, results[name]["Brier"], flush=True)
        joblib.dump(model, "models/" + name + ".joblib")
    best = min(results, key=lambda n: results[n]["Brier"])
    model = joblib.load("models/" + best + ".joblib")
    joblib.dump(model[0].transform(tr[fields]).mean(axis=0), "models/mean.joblib")
    test = evaluate(model, te[fields], te.returned)
    importance = np.abs(
        explain(model, va.sample(min(len(va), 300), random_state=42))
    ).mean(axis=0)
    scored = te.copy()
    scored["risk"] = model.predict_proba(te[fields])[:, 1]
    scored.to_parquet("data/processed/test.parquet", index=False)
    data.to_parquet("data/processed/orders.parquet", index=False)
    report = dict(
        quality=quality,
        validation=results,
        test=test,
        best=best,
        importance=dict(zip(fields, importance)),
        queue=review(te),
        splits=[
            [
                str(x.orderDate.min().date()),
                str(x.orderDate.max().date()),
                len(x),
                x.returned.mean(),
            ]
            for x in (tr, va, te)
        ],
        **{k: sorted(tr[k].unique().tolist()) for k in categorical},
    )
    Path("reports/results.json").write_text(json.dumps(report, allow_nan=False))
    print(best, test["ROC"])


if __name__ == "__main__":
    train()

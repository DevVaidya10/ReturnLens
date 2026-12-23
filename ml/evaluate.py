import numpy as np
from sklearn import metrics as m
from sklearn.calibration import calibration_curve


def evaluate(model, x, y):
    p = model.predict_proba(x)[:, 1]
    predicted = p >= 0.5

    def points(a, b):
        i = np.linspace(0, len(a) - 1, min(250, len(a)), dtype=int)
        return [a[i].tolist(), b[i].tolist()]

    precision, recall, _ = m.precision_recall_curve(y, p)
    observed, mean = calibration_curve(y, p, n_bins=10)
    return dict(
        Precision=m.precision_score(y, predicted, zero_division=0),
        Recall=m.recall_score(y, predicted, zero_division=0),
        F1=m.f1_score(y, predicted, zero_division=0),
        ROC=m.roc_auc_score(y, p),
        PR=m.auc(recall, precision),
        Brier=m.brier_score_loss(y, p),
        matrix=m.confusion_matrix(y, predicted).tolist(),
        roc=points(*m.roc_curve(y, p)[:2]),
        pr=points(recall, precision),
        calibration=points(mean, observed),
    )

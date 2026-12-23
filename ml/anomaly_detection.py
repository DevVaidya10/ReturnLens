import numpy as np
from sklearn.ensemble import IsolationForest


def review(df):
    customers = df.groupby("customerID").agg(
        Orders=("orderID", "nunique"),
        Items=("returned", "size"),
        Returns=("returned", "sum"),
        Spend=("price", "sum"),
    )
    rate = df.returned.mean()
    customers["Rate"] = customers.Returns / customers.Items
    customers["Z"] = (customers.Returns - customers.Items * rate) / np.sqrt(
        customers.Items * rate * (1 - rate)
    )
    detector = IsolationForest(random_state=42, contamination=0.01)
    features = customers[["Orders", "Items", "Returns", "Spend", "Z"]]
    customers["Score"] = -detector.fit(features).score_samples(features)
    flagged = customers[customers.Score > -detector.offset_].nlargest(100, "Score")
    return flagged.round(4).reset_index().to_dict("records")

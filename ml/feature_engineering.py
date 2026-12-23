def engineer(data):
    data = data.copy()
    data["discount"] = (1 - data.price / data.rrp) * 100
    daily = (
        data.groupby(["customerID", "orderDate"]).size().rename("prior").reset_index()
    )
    daily["prior"] = daily.groupby("customerID").prior.cumsum() - daily.prior
    return data.merge(daily, on=["customerID", "orderDate"], validate="many_to_one")


def split(data):
    dates = sorted(data.orderDate.unique())
    a, b = [dates[int(len(dates) * f)] for f in (0.7, 0.85)]
    return (
        data[data.orderDate < a],
        data[data.orderDate.between(a, b, inclusive="left")],
        data[data.orderDate >= b],
    )

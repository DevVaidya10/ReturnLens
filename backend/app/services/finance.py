def scenario(
    n,
    sales,
    returns,
    returned_sales,
    margin,
    depreciation,
    outbound,
    pickup,
    inspection,
    fee=0,
    eligible=0,
    reduction=0,
    demand=0,
    shipping_units=None,
):
    keep = 1 - demand / 100
    volume = returns * (1 - reduction / 100)
    value = returned_sales * (1 - reduction / 100)
    costs = {
        "Outbound shipping": (n if shipping_units is None else shipping_units)
        * outbound,
        "Return pickup": volume * pickup,
        "Inspection & repacking": volume * inspection,
        "Depreciation": value * depreciation / 100,
        "Lost margin": value * margin / 100,
    }
    recovery = volume * fee * eligible / 100
    profit = sales * margin / 100 - sum(costs.values()) + recovery
    return dict(
        costs={k: v * keep for k, v in costs.items()},
        profit=profit * keep,
        returns=volume * keep,
        orders=n * keep,
        recovery=recovery * keep,
        exposure=sum(costs.values()) * keep,
    )

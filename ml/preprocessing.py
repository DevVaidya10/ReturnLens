import duckdb
import pandas as pd


def clean():
    db = duckdb.connect(config={"threads": 3, "memory_limit": "1500MB"})
    db.execute(
        """create table raw as select * from read_csv('data/raw/orders_train.txt',delim=';',header=true,nullstr=['NA',''],sample_size=-1)"""
    )
    quality = (
        db.sql("""select count(*) as "Source lines", count(distinct orderID) as "Source orders",
        countif(quantity=0) as "Zero units",
        countif(returnQuantity is null or returnQuantity<0 or returnQuantity>quantity) as "Invalid labels",
        countif(price is null or rrp is null or customerID is null or productGroup is null or paymentMethod is null or orderDate is null) as "Missing inputs"
        from raw""")
        .df()
        .iloc[0]
        .to_dict()
    )
    quality["Repeated lines"] = db.sql(
        "select count(*)-count(distinct r) from raw r"
    ).fetchall()[0][0]
    # Exclude entire ambiguous baskets before filtering inputs.
    data = (
        db.sql("""with singles as (select orderID from raw group by orderID
        having count(*)=1 and sum(quantity)=1)
        select orderID, orderDate, customerID, 'PG'||productGroup as category,
        paymentMethod as payment, price::double as price, rrp::double as rrp,
        returnQuantity::int as returned from raw join singles using(orderID)
        where price>0 and rrp>0 and returnQuantity in (0,1)
        order by orderDate,orderID""")
        .df()
        .dropna()
    )
    data.orderDate = pd.to_datetime(data.orderDate)
    quality["Eligible orders"] = len(data)
    assert data.orderID.is_unique and data.returned.nunique() == 2
    return data, quality

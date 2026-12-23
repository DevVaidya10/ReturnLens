"""Build V2 at line grain. Never include a partial basket."""

import duckdb
from pathlib import Path


def build():
    Path("data/processed").mkdir(exist_ok=True, parents=True)
    db = duckdb.connect(
        config={
            "threads": 2,
            "memory_limit": "1200MB",
            "preserve_insertion_order": False,
        }
    )
    db.execute("""
    create temp table source as select orderID,orderDate,customerID,articleID,sizeCode,colorCode,
    'PG'||productGroup as category,paymentMethod as payment,quantity,returnQuantity,price,rrp,
    (voucherID!='0')::int as voucher
    from read_csv('data/raw/orders_train.txt',delim=';',header=true,nullstr=['NA',''],sample_size=-1);
    create temp table baskets as
    select orderID, min(customerID) customerID,min(orderDate) orderDate,count(*) as items,
    sum(price) as total,count(distinct category) as diversity
    from source group by orderID having countif(coalesce(quantity=1 and returnQuantity in (0,1)
    and price>0 and rrp>0 and category is not null and payment is not null
    and customerID is not null and orderDate is not null and articleID is not null,false))=count(*)
    and count(distinct customerID)=1 and count(distinct orderDate)=1;
    create temp table history as
    select *,count(*) over w as prior, coalesce(avg(total) over w,0) as avgSpend,
    coalesce(orderDate-max(orderDate) over w,-1) as recency,
    coalesce(orderDate-min(orderDate) over w,0) as tenure,
    min(orderDate) over(partition by customerID) as firstDate
    from baskets window w as (partition by customerID order by orderDate range between unbounded preceding and interval 1 day preceding);
    create temp table lines as select b.*,s.articleID,s.sizeCode,s.colorCode,category,payment,price,
    (1-price/rrp)*100 as discount,coalesce(voucher,0) as voucher,
    month(b.orderDate) as season,returnQuantity::int as returned,
    count(distinct sizeCode) over w as sizes,count(distinct colorCode) over w as colors
    from history b join source s using(orderID)
    window w as (partition by b.orderID,s.articleID);
    copy (select *,count(*) over(partition by articleID order by orderDate range between unbounded preceding and interval 1 day preceding) as popularity
    from lines) to 'data/processed/baskets.parquet' (format parquet);
    """)
    print(
        db.execute(
            "select count(*),count(distinct orderID),avg(returned) from lines"
        ).fetchall()
    )


if __name__ == "__main__":
    build()

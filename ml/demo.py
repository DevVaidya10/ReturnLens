"""Generate and fit an independent, fictional retail population."""

import csv
import hashlib
import json
import math
import random
import shutil
from contextlib import chdir
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from ml import baskets, monitor, v2

SEED = 48192
OUTPUTS = (
    "models/basket.joblib",
    "reports/basket.json",
    "reports/monitor.json",
    "data/processed/basket_test.parquet",
)


def generate():
    rng = random.Random(SEED)
    shoppers = [rng.gauss(0, 0.65) for _ in range(5500)]
    products = [
        (rng.randint(1, 6), rng.randrange(15, 160), rng.gauss(0, 0.4))
        for _ in range(125)
    ]
    start = date(2014, 1, 1)
    days = (date(2015, 9, 30) - start).days + 1
    with Path("data/raw/orders_train.txt").open("w", newline="", encoding="utf8") as f:
        write = csv.writer(f, delimiter=";").writerow
        write(
            [
                "orderID",
                "orderDate",
                "customerID",
                "articleID",
                "sizeCode",
                "colorCode",
                "productGroup",
                "paymentMethod",
                "quantity",
                "returnQuantity",
                "price",
                "rrp",
                "voucherID",
            ]
        )
        for n in range(24000):
            day = start + timedelta(days=rng.randrange(days))
            customer = int(len(shoppers) * rng.random() ** 1.7)
            payment = rng.choice(("Card", "Wallet", "Invoice"))
            voucher = int(rng.random() < 0.23)
            articles = rng.sample(range(len(products)), rng.choice((1, 1, 1, 2, 2, 3)))
            for article in articles:
                group, rrp, fit = products[article]
                discount = rng.choice((0, 0, 10, 20, 30, 40))
                variants = rng.choices((1, 2, 3), weights=(75, 20, 5))[0]
                sizes = rng.sample(("XS", "S", "M", "L", "XL"), variants)
                for size in sizes:
                    # These are invented simulation rules, never estimated from research.
                    logit = (
                        -2.1
                        + shoppers[customer]
                        + fit
                        + 0.85 * (variants - 1)
                        + 0.45 * (payment == "Invoice")
                        + 0.25 * (day.month == 7)
                        + 0.65 * (group in (1, 3))
                        + 0.004 * rrp
                        + 0.008 * discount
                    )
                    returned = int(rng.random() < 1 / (1 + math.exp(-logit)))
                    write(
                        [
                            f"DemoO{n}",
                            day,
                            f"DemoC{customer}",
                            f"DemoA{article}",
                            size,
                            rng.choice(("Blue", "Black", "Green")),
                            group,
                            payment,
                            1,
                            returned,
                            round(rrp * (1 - discount / 100), 2),
                            rrp,
                            voucher,
                        ]
                    )


def build():
    destination = Path(".demo").resolve()
    if destination != Path.cwd() / ".demo":
        raise RuntimeError("Refusing a redirected demo directory")
    with TemporaryDirectory(dir=Path.cwd(), prefix=".demo-build-") as tmp, chdir(tmp):
        for folder in ("data/raw", "models", "reports"):
            Path(folder).mkdir(parents=True)
        generate()
        baskets.build()
        v2.train()
        monitor.monitor()
        for name in ("reports/monitor.json", "reports/basket.json"):
            p = Path(name)
            p.write_text(json.dumps({**json.loads(p.read_text()), "synthetic": True}))
        hashes = {
            name: hashlib.sha256(Path(name).read_bytes()).hexdigest()
            for name in OUTPUTS
        }
        for name in OUTPUTS:
            target = destination / name
            if target.resolve() != target:
                raise RuntimeError("Refusing a redirected demo output")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(name, target)
        (destination / "manifest.json").write_text(
            json.dumps({"source": "synthetic", "seed": SEED, "files": hashes})
        )


if __name__ == "__main__":
    build()

"""Run from the ReturnLens root."""

import hashlib
from pathlib import Path
import shutil
import urllib.request
import zipfile

url = "https://www.kaggle.com/api/v1/datasets/download/oscarm524/predicting-returns-of-discounted-articles-sales?datasetVersionNumber=3"
raw = Path("data/raw")


def acquire():
    raw.mkdir(parents=True, exist_ok=True)
    archive = raw / "dmc.zip"
    if not archive.exists():
        tmp = archive.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        if not zipfile.is_zipfile(tmp):
            raise ValueError("Expected a Kaggle ZIP. Check dataset access.")
        tmp.replace(archive)
    with archive.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest != "8c39d02dcefca48f343981505759cc0c196b77c4153d8531cf1d133184ba9b50":
            raise ValueError(
                "Archive differs from verified Kaggle v3. Inspect before training."
            )
    with zipfile.ZipFile(archive) as z:
        for name in [
            "orders_train.txt",
            "features.pdf",
            "Data_Mining_Cup_2016_task.pdf",
        ]:
            (member,) = [p for p in z.namelist() if Path(p).name == name]
            with z.open(member) as src, (raw / name).open("wb") as dst:
                shutil.copyfileobj(src, dst)


if __name__ == "__main__":
    acquire()

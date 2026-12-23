"""Data-independent ASGI entry point. Never import the research application."""

import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from backend.app.services.finance import scenario

dist = Path(__file__).resolve().parents[2] / "frontend" / "dist-public"
page = dist / "calculator.html"
if not page.is_file():
    raise RuntimeError("Run npm --prefix frontend run build:public first")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/assets", StaticFiles(directory=dist / "assets"))


@app.get("/")
def index():
    return FileResponse(page)


@app.get("/healthz")
def health():
    return {"status": "ok"}


class Totals(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    orders: int = Field(gt=0, le=10**9)
    sales: float = Field(gt=0, le=10**12)
    returns: int = Field(ge=0, le=10**10)
    returned_sales: float = Field(ge=0, le=10**12)
    margin: float = Field(ge=0, le=100)
    depreciation: float = Field(ge=0, le=100)
    outbound: float = Field(ge=0, le=1000)
    pickup: float = Field(ge=0, le=1000)
    inspection: float = Field(ge=0, le=1000)
    fee: float = Field(ge=0, le=1000)
    eligible: float = Field(ge=0, le=100)
    reduction: float = Field(ge=0, le=100)
    demand: float = Field(ge=0, le=100)


@app.post("/api/scenario")
def calculate(t: Totals):
    if t.returned_sales > t.sales or (not t.returns and t.returned_sales):
        raise HTTPException(422, "Inconsistent returned merchandise value")
    inputs = t.model_dump(exclude={"orders", "demand"})
    base = {
        k: v for k, v in inputs.items() if k not in {"fee", "eligible", "reduction"}
    }
    return {
        "count": t.orders,
        "current": scenario(t.orders, **base),
        "alt": scenario(t.orders, demand=t.demand, **inputs),
        "full": scenario(t.orders, **inputs)["profit"],
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535")
    uvicorn.run(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=port,
        access_log=False,
        proxy_headers=False,
    )

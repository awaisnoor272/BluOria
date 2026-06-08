"""BluOria Fashion Intelligence Platform — API entry point.

This API is the ONLY access point for BluOria applications. Apps never connect to
the database or external sources directly.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import ingestion.adapters  # noqa: F401  (self-registers adapters)

from .db import query_one
from .routers import ingest, outfits, prices, products, search

app = FastAPI(
    title="BluOria Fashion Intelligence Platform",
    version="1.0.0",
    description="Centralized fashion knowledge base, graph, pricing, and discovery API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# NOTE: search router included before products so /products/search is matched
# by the static route before /{product_id} can capture it.
app.include_router(search.router)
app.include_router(products.router)
app.include_router(prices.router)
app.include_router(outfits.router)
app.include_router(ingest.router)


@app.get("/health", tags=["meta"])
def health():
    row = query_one("SELECT count(*) AS products FROM core.products")
    return {"status": "ok", "products": row["products"] if row else 0}


@app.get("/stats", tags=["meta"])
def stats():
    """Aggregate counts used by the frontend dashboard."""
    p = query_one("SELECT count(*) AS c FROM core.products")
    b = query_one("SELECT count(*) AS c FROM core.brands")
    r = query_one("SELECT count(*) AS c FROM core.retailers")
    styles = query_one("SELECT count(*) AS c FROM core.style_tags")
    return {
        "products": int(p["c"]) if p else 0,
        "brands": int(b["c"]) if b else 0,
        "retailers": int(r["c"]) if r else 0,
        "style_tags": int(styles["c"]) if styles else 0,
    }


@app.get("/", tags=["meta"])
def root():
    return {
        "service": "BluOria Fashion Intelligence Platform",
        "docs": "/docs",
        "health": "/health",
    }

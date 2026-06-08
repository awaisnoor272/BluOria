"""Price intelligence endpoints: history + best available price."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..db import query, query_one
from ..schemas import BestPrice, PricePoint

router = APIRouter(prefix="/products", tags=["prices"])


@router.get("/{product_id}/price-history", response_model=list[PricePoint])
def price_history(product_id: str, limit: int = Query(200, ge=1, le=2000)):
    """Full observation history across every retailer listing for this product."""
    rows = query(
        "SELECT ph.captured_at, r.name AS retailer, ph.price, ph.sale_price, "
        "       ph.currency, ph.availability "
        "FROM price.price_history ph "
        "JOIN core.product_listings l ON l.id = ph.listing_id "
        "JOIN core.retailers r ON r.id = l.retailer_id "
        "WHERE l.product_id = %s "
        "ORDER BY ph.captured_at DESC LIMIT %s",
        (product_id, limit),
    )
    return [
        PricePoint(
            captured_at=r["captured_at"], retailer=r["retailer"],
            price=float(r["price"]) if r["price"] is not None else None,
            sale_price=float(r["sale_price"]) if r["sale_price"] is not None else None,
            currency=r["currency"], availability=r["availability"],
        )
        for r in rows
    ]


@router.get("/{product_id}/best-price", response_model=BestPrice)
def best_price(product_id: str):
    """Cheapest CURRENT effective price (sale price if present, else current) across
    all retailer listings — the core price-comparison query."""
    r = query_one(
        "SELECT r.name AS retailer, "
        "       COALESCE(l.sale_price, l.current_price) AS effective_price, "
        "       l.currency, l.product_url "
        "FROM core.product_listings l JOIN core.retailers r ON r.id = l.retailer_id "
        "WHERE l.product_id = %s AND COALESCE(l.sale_price, l.current_price) IS NOT NULL "
        "AND l.availability = 'in_stock' "
        "ORDER BY COALESCE(l.sale_price, l.current_price) ASC LIMIT 1",
        (product_id,),
    )
    if not r:
        raise HTTPException(404, "No priced, in-stock listing for this product")
    return BestPrice(
        product_id=product_id, retailer=r["retailer"],
        effective_price=float(r["effective_price"]), currency=r["currency"],
        product_url=r["product_url"],
    )

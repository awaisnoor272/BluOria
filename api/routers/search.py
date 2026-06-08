"""Hybrid product search (full-text + trigram), with optional tag filters."""
from __future__ import annotations

from fastapi import APIRouter, Query

from ..db import query
from ..schemas import ProductSummary

router = APIRouter(prefix="/products", tags=["search"])


@router.get("/search", response_model=list[ProductSummary])
def search_products(
    q: str = Query(..., min_length=1, description="Free-text query"),
    style: str | None = Query(None, description="Filter by style slug"),
    color: str | None = Query(None, description="Filter by color slug"),
    limit: int = Query(20, ge=1, le=100),
):
    """Lexical hybrid: blends full-text rank (tsvector) with trigram similarity via
    the core.search_products() SQL function, then applies optional facet filters.
    Semantic/vector ranking is available via GET /products/{id}/similar."""
    rows = query(
        "WITH hits AS (SELECT * FROM core.search_products(%s, %s)) "
        "SELECT s.product_id AS id, s.name, b.name AS brand, c.name AS category, "
        "       p.gender, s.score "
        "FROM hits s "
        "JOIN core.products p ON p.id = s.product_id "
        "LEFT JOIN core.brands b ON b.id = p.brand_id "
        "LEFT JOIN core.categories c ON c.id = p.category_id "
        "WHERE (%s::text IS NULL OR EXISTS ("
        "    SELECT 1 FROM core.product_style_tags j JOIN core.style_tags v ON v.id=j.style_tag_id "
        "    WHERE j.product_id = s.product_id AND v.slug = %s)) "
        "AND (%s::text IS NULL OR EXISTS ("
        "    SELECT 1 FROM core.product_colors j JOIN core.colors v ON v.id=j.color_id "
        "    WHERE j.product_id = s.product_id AND v.slug = %s)) "
        "ORDER BY s.score DESC",
        (q, limit, style, style, color, color),
    )
    return [
        ProductSummary(id=str(r["id"]), name=r["name"], brand=r["brand"],
                       category=r["category"], gender=r["gender"],
                       score=float(r["score"]) if r["score"] is not None else None)
        for r in rows
    ]

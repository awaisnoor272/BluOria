"""Product detail, similarity, retailer comparison, and tag-filtered listings."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..db import query, query_one
from ..schemas import ListingOut, ProductDetail, ProductSummary

router = APIRouter(prefix="/products", tags=["products"])


def _tags(product_id: str, junction: str, vocab: str, fk: str) -> list[str]:
    rows = query(
        f"SELECT v.name FROM core.{junction} j JOIN core.{vocab} v ON v.id = j.{fk} "
        f"WHERE j.product_id = %s ORDER BY v.name",
        (product_id,),
    )
    return [r["name"] for r in rows]


@router.get("/{product_id}", response_model=ProductDetail)
def get_product(product_id: str):
    p = query_one(
        "SELECT p.id, p.name, p.description, p.gender, b.name AS brand, c.name AS category "
        "FROM core.products p "
        "LEFT JOIN core.brands b ON b.id = p.brand_id "
        "LEFT JOIN core.categories c ON c.id = p.category_id "
        "WHERE p.id = %s",
        (product_id,),
    )
    if not p:
        raise HTTPException(404, "Product not found")

    listings = [
        ListingOut(
            id=str(r["id"]), retailer=r["retailer"], product_url=r["product_url"],
            availability=r["availability"],
            current_price=float(r["current_price"]) if r["current_price"] is not None else None,
            sale_price=float(r["sale_price"]) if r["sale_price"] is not None else None,
            currency=r["currency"],
        )
        for r in query(
            "SELECT l.id, r.name AS retailer, l.product_url, l.availability, "
            "       l.current_price, l.sale_price, l.currency "
            "FROM core.product_listings l JOIN core.retailers r ON r.id = l.retailer_id "
            "WHERE l.product_id = %s ORDER BY r.name",
            (product_id,),
        )
    ]

    return ProductDetail(
        id=str(p["id"]), name=p["name"], description=p["description"],
        brand=p["brand"], category=p["category"], gender=p["gender"],
        colors=_tags(product_id, "product_colors", "colors", "color_id"),
        materials=_tags(product_id, "product_materials", "materials", "material_id"),
        style_tags=_tags(product_id, "product_style_tags", "style_tags", "style_tag_id"),
        seasons=_tags(product_id, "product_seasons", "seasons", "season_id"),
        occasions=_tags(product_id, "product_occasions", "occasions", "occasion_id"),
        listings=listings,
    )


@router.get("/{product_id}/similar", response_model=list[ProductSummary])
def similar_products(product_id: str, limit: int = Query(10, ge=1, le=50)):
    """Vector ANN over ai.embeddings (cosine). Falls back to same-category if the
    product has no embedding yet."""
    has_emb = query_one(
        "SELECT 1 FROM ai.embeddings WHERE product_id = %s AND embedding_type='text' LIMIT 1",
        (product_id,),
    )
    if has_emb:
        rows = query(
            "WITH target AS ("
            "  SELECT vector FROM ai.embeddings WHERE product_id=%s AND embedding_type='text' LIMIT 1)"
            "SELECT p.id, p.name, b.name AS brand, c.name AS category, p.gender, "
            "       1 - (e.vector <=> (SELECT vector FROM target)) AS score "
            "FROM ai.embeddings e JOIN core.products p ON p.id = e.product_id "
            "LEFT JOIN core.brands b ON b.id = p.brand_id "
            "LEFT JOIN core.categories c ON c.id = p.category_id "
            "WHERE e.embedding_type='text' AND e.product_id <> %s "
            "ORDER BY e.vector <=> (SELECT vector FROM target) ASC LIMIT %s",
            (product_id, product_id, limit),
        )
    else:
        rows = query(
            "SELECT p.id, p.name, b.name AS brand, c.name AS category, p.gender, NULL AS score "
            "FROM core.products p "
            "LEFT JOIN core.brands b ON b.id = p.brand_id "
            "LEFT JOIN core.categories c ON c.id = p.category_id "
            "WHERE p.category_id = (SELECT category_id FROM core.products WHERE id=%s) "
            "AND p.id <> %s LIMIT %s",
            (product_id, product_id, limit),
        )
    return [
        ProductSummary(
            id=str(r["id"]), name=r["name"], brand=r["brand"], category=r["category"],
            gender=r["gender"], score=float(r["score"]) if r["score"] is not None else None,
        )
        for r in rows
    ]


@router.get("/{product_id}/retailers", response_model=list[ListingOut])
def retailer_comparison(product_id: str):
    """Per-retailer comparison for one canonical product (the dedup payoff)."""
    rows = query(
        "SELECT l.id, r.name AS retailer, l.product_url, l.availability, "
        "       l.current_price, l.sale_price, l.currency "
        "FROM core.product_listings l JOIN core.retailers r ON r.id = l.retailer_id "
        "WHERE l.product_id = %s "
        "ORDER BY COALESCE(l.sale_price, l.current_price) NULLS LAST",
        (product_id,),
    )
    return [
        ListingOut(
            id=str(r["id"]), retailer=r["retailer"], product_url=r["product_url"],
            availability=r["availability"],
            current_price=float(r["current_price"]) if r["current_price"] is not None else None,
            sale_price=float(r["sale_price"]) if r["sale_price"] is not None else None,
            currency=r["currency"],
        )
        for r in rows
    ]


@router.get("/by-style/{style_slug}", response_model=list[ProductSummary])
def by_style(style_slug: str, limit: int = Query(20, ge=1, le=100)):
    return _by_tag("product_style_tags", "style_tags", "style_tag_id", style_slug, limit)


@router.get("/by-color/{color_slug}", response_model=list[ProductSummary])
def by_color(color_slug: str, limit: int = Query(20, ge=1, le=100)):
    return _by_tag("product_colors", "colors", "color_id", color_slug, limit)


def _by_tag(junction: str, vocab: str, fk: str, slug: str, limit: int):
    rows = query(
        f"SELECT p.id, p.name, b.name AS brand, c.name AS category, p.gender, NULL AS score "
        f"FROM core.{junction} j "
        f"JOIN core.{vocab} v ON v.id = j.{fk} AND v.slug = %s "
        f"JOIN core.products p ON p.id = j.product_id "
        f"LEFT JOIN core.brands b ON b.id = p.brand_id "
        f"LEFT JOIN core.categories c ON c.id = p.category_id "
        f"ORDER BY p.name LIMIT %s",
        (slug, limit),
    )
    return [
        ProductSummary(id=str(r["id"]), name=r["name"], brand=r["brand"],
                       category=r["category"], gender=r["gender"], score=None)
        for r in rows
    ]

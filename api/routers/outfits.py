"""Outfit recommendations via the Fashion Knowledge Graph."""
from __future__ import annotations

from fastapi import APIRouter, Query

from ..db import query
from ..schemas import OutfitItem

router = APIRouter(prefix="/products", tags=["outfits"])


@router.get("/{product_id}/outfits", response_model=list[OutfitItem])
def outfits(product_id: str, depth: int = Query(1, ge=1, le=2)):
    """Products that go with this one.

    depth=1: direct MATCHES_WITH / COMPLEMENTS edges (e.g. White Shirt -> Navy
    Blazer, Grey Trousers, Brown Loafers). depth=2: a recursive traversal that also
    pulls in items matching those matches (deduplicated, excluding the origin),
    demonstrating the graph's multi-hop capability."""
    if depth == 1:
        rows = query(
            "SELECT oe.matched_product_id AS product_id, p.name, oe.rel_type, "
            "       oe.weight, oe.confidence "
            "FROM graph.outfit_edges oe JOIN core.products p ON p.id = oe.matched_product_id "
            "WHERE oe.product_id = %s "
            "ORDER BY oe.weight DESC",
            (product_id,),
        )
    else:
        rows = query(
            "WITH RECURSIVE walk(product_id, rel_type, weight, confidence, hop) AS ("
            "  SELECT to_id, rel_type, weight, confidence, 1 "
            "  FROM graph.relationships "
            "  WHERE from_type='product' AND to_type='product' "
            "    AND rel_type IN ('MATCHES_WITH','COMPLEMENTS') AND from_id = %s "
            "  UNION "
            "  SELECT g.to_id, g.rel_type, g.weight, g.confidence, w.hop + 1 "
            "  FROM graph.relationships g JOIN walk w ON g.from_id = w.product_id "
            "  WHERE g.from_type='product' AND g.to_type='product' "
            "    AND g.rel_type IN ('MATCHES_WITH','COMPLEMENTS') AND w.hop < 2)"
            "SELECT DISTINCT ON (w.product_id) w.product_id, p.name, w.rel_type, "
            "       w.weight, w.confidence "
            "FROM walk w JOIN core.products p ON p.id = w.product_id "
            "WHERE w.product_id <> %s "
            "ORDER BY w.product_id, w.weight DESC",
            (product_id, product_id),
        )
    return [
        OutfitItem(
            product_id=str(r["product_id"]), name=r["name"], rel_type=r["rel_type"],
            weight=float(r["weight"]), confidence=float(r["confidence"]),
        )
        for r in rows
    ]

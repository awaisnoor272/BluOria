"""CSV ingestion adapter (WORKING).

Reads a flat CSV export and maps each row to a CanonicalProduct. List-valued
columns (colors, materials, style_tags, seasons, occasions, sizes, image_urls) are
pipe-delimited, e.g. ``colors = "navy|white"``.

Run via the API: ``POST /ingest/run/csv``  (path comes from INGEST_CSV_PATH env).
"""
from __future__ import annotations

import csv
import os
from typing import Iterable, Optional

from ..base import CanonicalProduct, RawRecord
from ..registry import register

DEFAULT_CSV = os.getenv("INGEST_CSV_PATH", "/app/samples/products.csv")


def _split(value: str) -> list[str]:
    return [v.strip() for v in (value or "").split("|") if v.strip()]


def _num(value: str) -> Optional[float]:
    value = (value or "").strip()
    return float(value) if value else None


@register("csv")
class CSVAdapter:
    source_name = "csv"

    def __init__(self, path: str = DEFAULT_CSV):
        self.path = path

    def fetch(self) -> Iterable[RawRecord]:
        with open(self.path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                yield RawRecord(
                    source=self.source_name,
                    payload=dict(row),
                    source_id=row.get("source_product_id") or None,
                )

    def normalize(self, record: RawRecord) -> Optional[CanonicalProduct]:
        r = record.payload
        if not r.get("name") or not r.get("retailer_slug") or not r.get("source_product_id"):
            return None  # skip incomplete rows
        return CanonicalProduct(
            name=r["name"],
            retailer_slug=r["retailer_slug"],
            source_product_id=r["source_product_id"],
            description=r.get("description") or None,
            brand=r.get("brand") or None,
            category_slug=r.get("category_slug") or None,
            gender=r.get("gender") or None,
            gtin=r.get("gtin") or None,
            product_url=r.get("product_url") or None,
            availability=r.get("availability") or "unknown",
            current_price=_num(r.get("current_price")),
            sale_price=_num(r.get("sale_price")),
            currency=r.get("currency") or "USD",
            colors=_split(r.get("colors")),
            materials=_split(r.get("materials")),
            style_tags=_split(r.get("style_tags")),
            seasons=_split(r.get("seasons")),
            occasions=_split(r.get("occasions")),
            sizes=_split(r.get("sizes")),
            image_urls=_split(r.get("image_urls")),
        )

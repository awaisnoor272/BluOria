"""Mock API adapter (WORKING).

Simulates pulling JSON from a retailer's product API — without any network call —
so the full ingestion + dedup path can be exercised offline. Crucially it lists the
SAME White Oxford Shirt as the seed data under a DIFFERENT retailer, demonstrating
cross-retailer deduplication: ingesting this yields a NEW listing on the EXISTING
canonical product, not a new product.

Run via the API: ``POST /ingest/run/mock_api``.
"""
from __future__ import annotations

from typing import Iterable, Optional

from ..base import CanonicalProduct, RawRecord
from ..registry import register

# Pretend this came back from GET https://api.example-retailer.com/products
_FAKE_API_RESPONSE = [
    {
        "id": "ZAL-OX-WHT",
        "title": "White Oxford Shirt",
        "brand": "Atelier Bleu",
        "category": "shirts",
        "gender": "men",
        "gtin": "0712345000019",          # same GTIN as the seed -> dedup match
        "price": 168.00,
        "currency": "EUR",
        "url": "https://www.example-retailer.com/p/white-oxford-shirt",
        "in_stock": True,
        "colors": ["white"],
        "materials": ["cotton"],
        "styles": ["Old Money", "Smart Casual"],
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "id": "ZAL-TIE-NVY",
        "title": "Navy Silk Tie",
        "brand": "Atelier Bleu",
        "category": "accessories",
        "gender": "men",
        "gtin": None,
        "price": 95.00,
        "currency": "EUR",
        "url": "https://www.example-retailer.com/p/navy-silk-tie",
        "in_stock": True,
        "colors": ["navy"],
        "materials": ["silk"],
        "styles": ["Old Money", "Formal"],
        "sizes": [],
    },
]


@register("mock_api")
class MockApiAdapter:
    source_name = "mock_api"

    def fetch(self) -> Iterable[RawRecord]:
        for item in _FAKE_API_RESPONSE:
            yield RawRecord(source=self.source_name, payload=item, source_id=item["id"])

    def normalize(self, record: RawRecord) -> Optional[CanonicalProduct]:
        r = record.payload
        return CanonicalProduct(
            name=r["title"],
            retailer_slug="example-retailer",
            source_product_id=r["id"],
            brand=r.get("brand"),
            category_slug=r.get("category"),
            gender=r.get("gender"),
            gtin=r.get("gtin"),
            product_url=r.get("url"),
            availability="in_stock" if r.get("in_stock") else "out_of_stock",
            current_price=r.get("price"),
            currency=r.get("currency", "USD"),
            colors=r.get("colors", []),
            materials=r.get("materials", []),
            style_tags=r.get("styles", []),
            sizes=r.get("sizes", []),
        )

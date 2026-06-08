"""Template for a REAL retailer adapter — copy, rename, implement, register.

⚠️ LEGAL / ToS NOTE
-------------------
Do NOT scrape retailer sites (SHEIN, Zara, Farfetch, Net-a-Porter, SSENSE,
Pinterest, Vestiaire, ...). Scraping generally violates their Terms of Service and
may breach local law, and the markup changes constantly. Ingest only via sources you
have the right to use:
  * the retailer's OFFICIAL product API (with an API key / partner agreement),
  * an AFFILIATE network product feed (e.g. Rakuten, AWIN, Impact, CJ),
  * a LICENSED dataset, or
  * a direct partner CSV/feed.

This file is intentionally not registered (no @register). Implement `fetch` against
your authorized source, map fields in `normalize`, add `@register("<retailer>")`,
and it becomes runnable via POST /ingest/run/<retailer> with no core changes.
"""
from __future__ import annotations

from typing import Iterable, Optional

from ..base import CanonicalProduct, RawRecord

# from ..registry import register  # uncomment + decorate once implemented


# @register("acme")
class RetailerTemplateAdapter:
    source_name = "acme"

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        # Pull credentials from env / secrets — never hard-code or commit them.
        self.api_key = api_key
        self.base_url = base_url

    def fetch(self) -> Iterable[RawRecord]:
        # Example shape (pseudo-code) for an OFFICIAL paginated API:
        #
        #   page = 1
        #   while True:
        #       resp = httpx.get(f"{self.base_url}/products",
        #                        params={"page": page},
        #                        headers={"Authorization": f"Bearer {self.api_key}"})
        #       items = resp.json()["items"]
        #       if not items:
        #           break
        #       for item in items:
        #           yield RawRecord(self.source_name, item, source_id=item["id"])
        #       page += 1
        raise NotImplementedError("Implement fetch() against your authorized source.")

    def normalize(self, record: RawRecord) -> Optional[CanonicalProduct]:
        # Map the source's field names onto CanonicalProduct. Return None to skip.
        raise NotImplementedError("Map source fields to CanonicalProduct here.")

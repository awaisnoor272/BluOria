"""Core ingestion contracts.

A new data source is added by implementing ``SourceAdapter`` and registering it
(see ``registry.py``). The core never imports concrete adapters — it only iterates
the registry — so adding SHEIN, Zara, a marketplace feed, etc. requires *zero*
changes to the rest of the platform.
"""
from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional


@dataclass
class RawRecord:
    """One untouched record as pulled from a source.

    ``payload`` is stored verbatim in ``raw.source_records`` (JSONB). ``raw_hash``
    gives idempotency: re-ingesting identical content is a no-op.
    """

    source: str
    payload: dict[str, Any]
    source_id: Optional[str] = None

    @property
    def raw_hash(self) -> str:
        encoded = json.dumps(self.payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


@dataclass
class CanonicalProduct:
    """A source record normalized to the platform's canonical shape.

    Field names map directly onto the core schema. ``retailer_slug`` +
    ``source_product_id`` identify the per-retailer *listing*; the rest describe
    the canonical *product*. The dedup engine decides whether this becomes a new
    ``core.products`` row or another listing on an existing one.
    """

    name: str
    retailer_slug: str
    source_product_id: str
    description: Optional[str] = None
    brand: Optional[str] = None
    category_slug: Optional[str] = None
    gender: Optional[str] = None
    gtin: Optional[str] = None
    product_url: Optional[str] = None
    availability: str = "unknown"
    current_price: Optional[float] = None
    sale_price: Optional[float] = None
    currency: str = "USD"
    colors: list[str] = field(default_factory=list)
    materials: list[str] = field(default_factory=list)
    style_tags: list[str] = field(default_factory=list)
    seasons: list[str] = field(default_factory=list)
    occasions: list[str] = field(default_factory=list)
    sizes: list[str] = field(default_factory=list)
    image_urls: list[str] = field(default_factory=list)


class SourceAdapter(ABC):
    """Interface every data source implements.

    ``key`` is the unique adapter name used to trigger a run
    (e.g. ``POST /ingest/run/csv``).
    """

    key: str = "base"
    source_name: str = "base"

    @abstractmethod
    def fetch(self) -> Iterable[RawRecord]:
        """Yield raw records from the source (file, API, feed, ...)."""

    @abstractmethod
    def normalize(self, record: RawRecord) -> Optional[CanonicalProduct]:
        """Map one raw record to a canonical product, or return None to skip."""

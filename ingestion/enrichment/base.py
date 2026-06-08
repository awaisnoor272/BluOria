"""AI enrichment interfaces + worker skeleton.

Enrichment runs ASYNCHRONOUSLY and writes only to the ``ai`` schema, never
overwriting source data. The scaffold ships the contracts + a worker loop but no
heavyweight models, so the stack stays light and runs offline. Swap in real models
(CLIP for images, a text embedding model, an LLM tagger) behind ``Enricher``.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from psycopg.connection import Connection


@dataclass
class EnrichmentResult:
    """What an enricher produces for one product."""

    attributes: list[dict] = field(default_factory=list)  # {attribute_type, value, confidence}
    embedding: Optional[list[float]] = None               # vector for ai.embeddings
    embedding_type: str = "text"
    model: str = "unknown"
    model_version: Optional[str] = None


class Enricher(ABC):
    """One enrichment capability (tagging, color detection, embeddings, ...)."""

    model: str = "base"

    @abstractmethod
    def enrich(self, product: dict) -> EnrichmentResult:
        """Given a product row (as dict), return inferred attributes/embedding."""


class EnrichmentWorker:
    """Persists EnrichmentResults into the ai schema with full provenance.

    A production deployment pulls product ids from a Redis queue and calls this for
    each. Here we expose ``process(product)`` so it can be driven directly or by a
    queue consumer.
    """

    def __init__(self, conn: Connection, enrichers: list[Enricher]):
        self.conn = conn
        self.enrichers = enrichers

    def process(self, product: dict) -> None:
        for enricher in self.enrichers:
            result = enricher.enrich(product)
            self._persist(product["id"], result)
        self.conn.commit()

    def _persist(self, product_id, result: EnrichmentResult) -> None:
        with self.conn.cursor() as cur:
            for attr in result.attributes:
                cur.execute(
                    "INSERT INTO ai.product_attributes "
                    "(product_id, attribute_type, value, confidence, model, model_version) "
                    "VALUES (%s,%s,%s,%s,%s,%s)",
                    (product_id, attr["attribute_type"], attr["value"],
                     attr.get("confidence", 0.0), result.model, result.model_version),
                )
            if result.embedding is not None:
                cur.execute(
                    "INSERT INTO ai.embeddings (product_id, embedding_type, vector, model) "
                    "VALUES (%s,%s,%s,%s) "
                    "ON CONFLICT (product_id, embedding_type, model) DO UPDATE SET vector=EXCLUDED.vector",
                    (product_id, result.embedding_type, json.dumps(result.embedding), result.model),
                )


class KeywordTagger(Enricher):
    """A trivial, dependency-free example Enricher.

    Infers style tags from words in the product name/description. Real deployments
    replace this with an LLM or trained classifier — the interface is identical.
    """

    model = "keyword-tagger"

    _RULES = {
        "old money": "Old Money", "oxford": "Old Money", "blazer": "Formal",
        "loafer": "Smart Casual", "flannel": "Business Casual",
    }

    def enrich(self, product: dict) -> EnrichmentResult:
        text = f"{product.get('name','')} {product.get('description','')}".lower()
        attrs = [
            {"attribute_type": "style", "value": label, "confidence": 0.7}
            for kw, label in self._RULES.items() if kw in text
        ]
        return EnrichmentResult(attributes=attrs, model=self.model, model_version="v1")

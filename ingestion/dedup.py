"""Deduplication engine.

Collapses the same physical item seen across retailers into ONE ``core.products``
row, while preserving every per-retailer listing and price observation.

Signals used here (scaffold scope = steps 1-2 of the design):
  1. exact GTIN/EAN/UPC match            -> strong, immediate
  2. exact canonical_key (brand|cat|name)
  3. trigram name similarity within the same brand+category block

Image pHash / embedding similarity (design step 3) plug in at ``_find_match`` later.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from psycopg.connection import Connection
from psycopg.rows import tuple_row

from .base import CanonicalProduct

# Above this trigram similarity, two names in the same brand+category block are
# treated as the same product. Between LOW and HIGH would queue for review.
NAME_SIM_HIGH = 0.6


def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower())
    return value.strip("-") or "unknown"


def _clean_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def canonical_key(brand_slug: str, category_slug: str, name: str) -> str:
    return f"{brand_slug}|{category_slug}|{_clean_name(name)}"


@dataclass
class DedupResult:
    product_id: str
    listing_id: str
    product_created: bool
    listing_created: bool


class DedupEngine:
    def __init__(self, conn: Connection):
        self.conn = conn

    # ── public ────────────────────────────────────────────────────────────────
    def upsert(self, cp: CanonicalProduct) -> DedupResult:
        brand_slug = slugify(cp.brand) if cp.brand else "unknown"
        category_slug = slugify(cp.category_slug) if cp.category_slug else "uncategorized"
        ckey = canonical_key(brand_slug, category_slug, cp.name)

        brand_id = self._get_or_create_brand(cp.brand) if cp.brand else None
        category_id = self._ensure_category(category_slug)
        retailer_id = self._ensure_retailer(cp.retailer_slug)

        product_id, product_created = self._find_or_create_product(
            cp, ckey, brand_id, category_id
        )
        listing_id, listing_created = self._upsert_listing(cp, product_id, retailer_id)
        self._record_price(listing_id, cp)
        if product_created:
            self._attach_vocab(product_id, cp)

        self.conn.commit()
        return DedupResult(str(product_id), str(listing_id), product_created, listing_created)

    # ── matching ──────────────────────────────────────────────────────────────
    def _find_or_create_product(self, cp, ckey, brand_id, category_id):
        with self.conn.cursor(row_factory=tuple_row) as cur:
            # 1. exact GTIN
            if cp.gtin:
                cur.execute("SELECT id FROM core.products WHERE gtin=%s", (cp.gtin,))
                row = cur.fetchone()
                if row:
                    return row[0], False
            # 2. exact canonical key
            cur.execute("SELECT id FROM core.products WHERE canonical_key=%s", (ckey,))
            row = cur.fetchone()
            if row:
                return row[0], False
            # 3. fuzzy name within the same brand+category block
            if brand_id and category_id:
                cur.execute(
                    "SELECT id FROM core.products "
                    "WHERE brand_id=%s AND category_id=%s AND similarity(name, %s) >= %s "
                    "ORDER BY similarity(name, %s) DESC LIMIT 1",
                    (brand_id, category_id, cp.name, NAME_SIM_HIGH, cp.name),
                )
                row = cur.fetchone()
                if row:
                    return row[0], False
            # otherwise: new canonical product
            cur.execute(
                "INSERT INTO core.products (name, description, brand_id, category_id, gender, canonical_key, gtin) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (cp.name, cp.description, brand_id, category_id, cp.gender, ckey, cp.gtin),
            )
            return cur.fetchone()[0], True

    def _upsert_listing(self, cp, product_id, retailer_id):
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO core.product_listings "
                "(product_id, retailer_id, source_product_id, product_url, availability, "
                " current_price, sale_price, currency, last_seen_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s, now()) "
                "ON CONFLICT (retailer_id, source_product_id) DO UPDATE SET "
                "  availability=EXCLUDED.availability, current_price=EXCLUDED.current_price, "
                "  sale_price=EXCLUDED.sale_price, currency=EXCLUDED.currency, last_seen_at=now() "
                "RETURNING id, (xmax = 0) AS inserted",
                (product_id, retailer_id, cp.source_product_id, cp.product_url, cp.availability,
                 cp.current_price, cp.sale_price, cp.currency),
            )
            lid, inserted = cur.fetchone()
            # sizes
            for size in cp.sizes:
                cur.execute(
                    "INSERT INTO core.product_sizes (listing_id, size_label, available) "
                    "VALUES (%s, %s, TRUE) ON CONFLICT DO NOTHING",
                    (lid, size),
                )
            return lid, bool(inserted)

    def _record_price(self, listing_id, cp):
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO price.price_history (listing_id, price, sale_price, currency, availability) "
                "VALUES (%s, %s, %s, %s, %s)",
                (listing_id, cp.current_price, cp.sale_price, cp.currency, cp.availability),
            )

    # ── vocab helpers ───────────────────────────────────────────────────────────
    def _attach_vocab(self, product_id, cp):
        self._link(product_id, "core.colors", "core.product_colors", "color_id", cp.colors)
        self._link(product_id, "core.materials", "core.product_materials", "material_id", cp.materials)
        self._link(product_id, "core.style_tags", "core.product_style_tags", "style_tag_id", cp.style_tags)
        self._link(product_id, "core.seasons", "core.product_seasons", "season_id", cp.seasons)
        self._link(product_id, "core.occasions", "core.product_occasions", "occasion_id", cp.occasions)

    def _link(self, product_id, vocab_table, junction_table, fk_col, names):
        with self.conn.cursor(row_factory=tuple_row) as cur:
            for name in names:
                slug = slugify(name)
                cur.execute(
                    f"INSERT INTO {vocab_table} (name, slug) VALUES (%s, %s) "
                    f"ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name RETURNING id",
                    (name, slug),
                )
                vocab_id = cur.fetchone()[0]
                cur.execute(
                    f"INSERT INTO {junction_table} (product_id, {fk_col}) VALUES (%s, %s) "
                    f"ON CONFLICT DO NOTHING",
                    (product_id, vocab_id),
                )

    def _get_or_create_brand(self, name) -> Optional[str]:
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO core.brands (name, slug) VALUES (%s, %s) "
                "ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name RETURNING id",
                (name, slugify(name)),
            )
            return cur.fetchone()[0]

    def _ensure_category(self, slug) -> str:
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO core.categories (name, slug, path) VALUES (%s, %s, %s) "
                "ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name RETURNING id",
                (slug.replace("-", " ").title(), slug, slug.replace("-", "_")),
            )
            return cur.fetchone()[0]

    def _ensure_retailer(self, slug) -> str:
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO core.retailers (name, slug) VALUES (%s, %s) "
                "ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name RETURNING id",
                (slug.replace("-", " ").title(), slug),
            )
            return cur.fetchone()[0]

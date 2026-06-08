-- 0003 — Controlled vocabularies and their many-to-many junctions.
-- Each junction carries `source` ('source' | 'ai') and `confidence` so the API can
-- distinguish human/retailer-provided tags from AI-inferred ones (provenance).

-- ── Vocabularies ─────────────────────────────────────────────────────────────
CREATE TABLE core.colors (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name         TEXT NOT NULL UNIQUE,
    slug         TEXT NOT NULL UNIQUE,
    hex          TEXT,
    color_family TEXT                       -- e.g. blue, neutral, earth
);

CREATE TABLE core.materials (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE
);

CREATE TABLE core.style_tags (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL UNIQUE,             -- Old Money, Luxury, Streetwear, Minimalist...
    slug TEXT NOT NULL UNIQUE
);

CREATE TABLE core.seasons (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL UNIQUE,             -- Summer, Winter, Spring, Autumn
    slug TEXT NOT NULL UNIQUE
);

CREATE TABLE core.occasions (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL UNIQUE,             -- Business, Wedding, Casual, Travel, Evening
    slug TEXT NOT NULL UNIQUE
);

-- ── Junctions (product <-> vocabulary) ───────────────────────────────────────
-- A small helper convention: every junction has (product_id, <vocab>_id, source, confidence).
CREATE TABLE core.product_colors (
    product_id UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    color_id   UUID NOT NULL REFERENCES core.colors(id) ON DELETE CASCADE,
    source     TEXT NOT NULL DEFAULT 'source',
    confidence NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    PRIMARY KEY (product_id, color_id)
);

CREATE TABLE core.product_materials (
    product_id  UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    material_id UUID NOT NULL REFERENCES core.materials(id) ON DELETE CASCADE,
    source      TEXT NOT NULL DEFAULT 'source',
    confidence  NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    PRIMARY KEY (product_id, material_id)
);

CREATE TABLE core.product_style_tags (
    product_id   UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    style_tag_id UUID NOT NULL REFERENCES core.style_tags(id) ON DELETE CASCADE,
    source       TEXT NOT NULL DEFAULT 'source',
    confidence   NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    PRIMARY KEY (product_id, style_tag_id)
);

CREATE TABLE core.product_seasons (
    product_id UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    season_id  UUID NOT NULL REFERENCES core.seasons(id) ON DELETE CASCADE,
    source     TEXT NOT NULL DEFAULT 'source',
    confidence NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    PRIMARY KEY (product_id, season_id)
);

CREATE TABLE core.product_occasions (
    product_id  UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    occasion_id UUID NOT NULL REFERENCES core.occasions(id) ON DELETE CASCADE,
    source      TEXT NOT NULL DEFAULT 'source',
    confidence  NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    PRIMARY KEY (product_id, occasion_id)
);

-- ── Sizes (listing level — sizing/availability differs per retailer) ─────────
CREATE TABLE core.product_sizes (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    listing_id UUID NOT NULL REFERENCES core.product_listings(id) ON DELETE CASCADE,
    size_label TEXT NOT NULL,              -- XS, S, M, L, 38, 40, ...
    available  BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (listing_id, size_label)
);

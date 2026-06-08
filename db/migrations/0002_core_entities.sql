-- 0002 — Core entities: brands, categories, retailers, products, listings, images.
-- The "Product != Offer" split is the backbone of deduplication and price comparison:
--   core.products            = ONE canonical, deduplicated item
--   core.product_listings    = one row PER retailer pointing at that product
--   price.price_history      = price observations per listing (see 0004)

-- ── Brands ────────────────────────────────────────────────────────────────────
CREATE TABLE core.brands (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        TEXT NOT NULL,
    slug        TEXT NOT NULL UNIQUE,
    country     TEXT,
    tier        TEXT,                       -- e.g. luxury, premium, high-street
    metadata    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ── Categories (hierarchical) ────────────────────────────────────────────────
CREATE TABLE core.categories (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_id   UUID REFERENCES core.categories(id) ON DELETE SET NULL,
    name        TEXT NOT NULL,
    slug        TEXT NOT NULL UNIQUE,
    path        LTREE,                      -- e.g. apparel.tops.shirts
    gender      TEXT,                       -- men | women | unisex | kids | null
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_categories_path ON core.categories USING GIST (path);
CREATE INDEX idx_categories_parent ON core.categories(parent_id);

-- ── Retailers ────────────────────────────────────────────────────────────────
CREATE TABLE core.retailers (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name             TEXT NOT NULL,
    slug             TEXT NOT NULL UNIQUE,
    base_url         TEXT,
    country          TEXT,
    default_currency TEXT NOT NULL DEFAULT 'USD',
    metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ── Products (canonical, deduplicated) ───────────────────────────────────────
CREATE TABLE core.products (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name          TEXT NOT NULL,
    description   TEXT,
    brand_id      UUID REFERENCES core.brands(id) ON DELETE SET NULL,
    category_id   UUID REFERENCES core.categories(id) ON DELETE SET NULL,
    gender        TEXT,
    -- canonical_key is the dedup blocking key (brand + category + cleaned name).
    -- Used to collapse the same item seen across retailers into one row.
    canonical_key TEXT NOT NULL,
    gtin          TEXT,                     -- GTIN/EAN/UPC when available (strong dedup signal)
    needs_review  BOOLEAN NOT NULL DEFAULT FALSE,  -- borderline dedup matches land here
    -- Full-text search vector, maintained by trigger below.
    search_tsv    TSVECTOR,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_products_canonical_key ON core.products(canonical_key);
CREATE INDEX idx_products_brand ON core.products(brand_id);
CREATE INDEX idx_products_category ON core.products(category_id);
CREATE INDEX idx_products_name_trgm ON core.products USING GIN (name gin_trgm_ops);

-- Maintain search_tsv from name + description on write.
CREATE FUNCTION core.products_tsv_trigger() RETURNS trigger AS $$
BEGIN
    NEW.search_tsv :=
        setweight(to_tsvector('simple', coalesce(NEW.name, '')), 'A') ||
        setweight(to_tsvector('simple', coalesce(NEW.description, '')), 'B');
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_products_tsv
    BEFORE INSERT OR UPDATE ON core.products
    FOR EACH ROW EXECUTE FUNCTION core.products_tsv_trigger();

CREATE INDEX idx_products_search_tsv ON core.products USING GIN (search_tsv);

-- ── Product listings (one per retailer) ──────────────────────────────────────
CREATE TABLE core.product_listings (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id        UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    retailer_id       UUID NOT NULL REFERENCES core.retailers(id) ON DELETE CASCADE,
    source_product_id TEXT,                 -- the retailer's own id/sku for this item
    product_url       TEXT,
    availability      TEXT NOT NULL DEFAULT 'unknown',  -- in_stock | out_of_stock | unknown
    current_price     NUMERIC(12,2),
    sale_price        NUMERIC(12,2),
    currency          TEXT NOT NULL DEFAULT 'USD',
    last_seen_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- A retailer lists a given source product at most once.
    UNIQUE (retailer_id, source_product_id)
);
CREATE INDEX idx_listings_product ON core.product_listings(product_id);
CREATE INDEX idx_listings_retailer ON core.product_listings(retailer_id);

-- ── Product images (multiple per product/listing) ────────────────────────────
CREATE TABLE core.product_images (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id  UUID REFERENCES core.products(id) ON DELETE CASCADE,
    listing_id  UUID REFERENCES core.product_listings(id) ON DELETE CASCADE,
    storage_key TEXT,                       -- object key in MinIO/S3
    url         TEXT,                       -- original source url (optional)
    position    INT NOT NULL DEFAULT 0,
    is_primary  BOOLEAN NOT NULL DEFAULT FALSE,
    phash       TEXT,                       -- perceptual hash for visual dedup
    width       INT,
    height      INT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_images_product ON core.product_images(product_id);

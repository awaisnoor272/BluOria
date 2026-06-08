-- Seed data — a small, coherent fashion capsule that exercises every feature:
--   * dedup:        one White Shirt, listed by TWO retailers (1 product, 2 listings)
--   * price:        historical + current observations, so best-price & history work
--   * graph:        White Shirt MATCHES_WITH Navy Blazer / Grey Trousers / Brown Loafers
--   * tags:         Old Money style; colors navy/white/grey/brown; Autumn; Business
--   * embeddings:   deterministic 512-d vectors so similar-products runs offline
--
-- Idempotent where practical via ON CONFLICT, so re-running is safe.

-- ── Brands ────────────────────────────────────────────────────────────────────
INSERT INTO core.brands (name, slug, country, tier) VALUES
    ('Atelier Bleu', 'atelier-bleu', 'FR', 'luxury'),
    ('Maison Gris',  'maison-gris',  'IT', 'premium')
ON CONFLICT (slug) DO NOTHING;

-- ── Retailers ────────────────────────────────────────────────────────────────
INSERT INTO core.retailers (name, slug, base_url, country, default_currency) VALUES
    ('Mytheresa',     'mytheresa',     'https://www.mytheresa.com',     'DE', 'EUR'),
    ('Net-a-Porter',  'net-a-porter',  'https://www.net-a-porter.com',  'GB', 'GBP'),
    ('SSENSE',        'ssense',        'https://www.ssense.com',        'CA', 'USD')
ON CONFLICT (slug) DO NOTHING;

-- ── Categories (hierarchical, ltree paths) ───────────────────────────────────
INSERT INTO core.categories (name, slug, path, gender) VALUES
    ('Apparel',  'apparel',  'apparel',                'unisex'),
    ('Tops',     'tops',     'apparel.tops',           'men'),
    ('Shirts',   'shirts',   'apparel.tops.shirts',    'men'),
    ('Outerwear','outerwear','apparel.outerwear',      'men'),
    ('Blazers',  'blazers',  'apparel.outerwear.blazers','men'),
    ('Bottoms',  'bottoms',  'apparel.bottoms',        'men'),
    ('Trousers', 'trousers', 'apparel.bottoms.trousers','men'),
    ('Footwear', 'footwear', 'apparel.footwear',       'men'),
    ('Loafers',  'loafers',  'apparel.footwear.loafers','men')
ON CONFLICT (slug) DO NOTHING;

-- ── Vocabularies ─────────────────────────────────────────────────────────────
INSERT INTO core.colors (name, slug, hex, color_family) VALUES
    ('White', 'white', '#FFFFFF', 'neutral'),
    ('Navy',  'navy',  '#1B244A', 'blue'),
    ('Grey',  'grey',  '#8A8D91', 'neutral'),
    ('Brown', 'brown', '#5A3A22', 'earth')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO core.materials (name, slug) VALUES
    ('Cotton', 'cotton'), ('Wool', 'wool'), ('Leather', 'leather')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO core.style_tags (name, slug) VALUES
    ('Old Money', 'old-money'), ('Luxury', 'luxury'), ('Formal', 'formal'),
    ('Business Casual', 'business-casual'), ('Smart Casual', 'smart-casual'),
    ('Streetwear', 'streetwear'), ('Minimalist', 'minimalist')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO core.seasons (name, slug) VALUES
    ('Summer','summer'), ('Winter','winter'), ('Spring','spring'), ('Autumn','autumn')
ON CONFLICT (slug) DO NOTHING;

INSERT INTO core.occasions (name, slug) VALUES
    ('Business','business'), ('Wedding','wedding'), ('Casual','casual'),
    ('Travel','travel'), ('Evening Events','evening-events')
ON CONFLICT (slug) DO NOTHING;

-- ── Products (canonical) ─────────────────────────────────────────────────────
INSERT INTO core.products (name, description, brand_id, category_id, gender, canonical_key, gtin) VALUES
    ('White Oxford Shirt',
     'Crisp white cotton Oxford shirt with a button-down collar. A wardrobe cornerstone.',
     (SELECT id FROM core.brands WHERE slug='atelier-bleu'),
     (SELECT id FROM core.categories WHERE slug='shirts'),
     'men', 'atelier-bleu|shirts|white oxford shirt', '0712345000019'),
    ('Navy Wool Blazer',
     'Single-breasted navy blazer in pure wool. Structured shoulder, peak lapel.',
     (SELECT id FROM core.brands WHERE slug='maison-gris'),
     (SELECT id FROM core.categories WHERE slug='blazers'),
     'men', 'maison-gris|blazers|navy wool blazer', NULL),
    ('Grey Flannel Trousers',
     'Tailored grey flannel trousers with a straight leg.',
     (SELECT id FROM core.brands WHERE slug='maison-gris'),
     (SELECT id FROM core.categories WHERE slug='trousers'),
     'men', 'maison-gris|trousers|grey flannel trousers', NULL),
    ('Brown Leather Loafers',
     'Hand-stitched brown leather penny loafers.',
     (SELECT id FROM core.brands WHERE slug='atelier-bleu'),
     (SELECT id FROM core.categories WHERE slug='loafers'),
     'men', 'atelier-bleu|loafers|brown leather loafers', NULL)
ON CONFLICT (canonical_key) DO NOTHING;

-- ── Listings ─────────────────────────────────────────────────────────────────
-- DEDUP DEMO: the White Oxford Shirt is the SAME canonical product, listed by TWO
-- retailers at different prices. Price comparison & best-price depend on this.
INSERT INTO core.product_listings
    (product_id, retailer_id, source_product_id, product_url, availability, current_price, sale_price, currency)
VALUES
    ((SELECT id FROM core.products WHERE canonical_key='atelier-bleu|shirts|white oxford shirt'),
     (SELECT id FROM core.retailers WHERE slug='mytheresa'),
     'MT-WHT-OX-01', 'https://www.mytheresa.com/p/white-oxford-shirt', 'in_stock', 190.00, NULL, 'EUR'),
    ((SELECT id FROM core.products WHERE canonical_key='atelier-bleu|shirts|white oxford shirt'),
     (SELECT id FROM core.retailers WHERE slug='ssense'),
     'SS-9921', 'https://www.ssense.com/en-us/men/white-oxford-shirt', 'in_stock', 175.00, 149.00, 'USD'),
    ((SELECT id FROM core.products WHERE canonical_key='maison-gris|blazers|navy wool blazer'),
     (SELECT id FROM core.retailers WHERE slug='net-a-porter'),
     'NAP-BLZ-NV', 'https://www.net-a-porter.com/p/navy-wool-blazer', 'in_stock', 620.00, NULL, 'GBP'),
    ((SELECT id FROM core.products WHERE canonical_key='maison-gris|trousers|grey flannel trousers'),
     (SELECT id FROM core.retailers WHERE slug='mytheresa'),
     'MT-TR-GRY', 'https://www.mytheresa.com/p/grey-flannel-trousers', 'in_stock', 280.00, NULL, 'EUR'),
    ((SELECT id FROM core.products WHERE canonical_key='atelier-bleu|loafers|brown leather loafers'),
     (SELECT id FROM core.retailers WHERE slug='ssense'),
     'SS-LF-BRN', 'https://www.ssense.com/en-us/men/brown-leather-loafers', 'in_stock', 410.00, NULL, 'USD')
ON CONFLICT (retailer_id, source_product_id) DO NOTHING;

-- Sizes (listing level)
INSERT INTO core.product_sizes (listing_id, size_label, available)
SELECT l.id, s.size_label, TRUE
FROM core.product_listings l
JOIN core.retailers r ON r.id = l.retailer_id
CROSS JOIN (VALUES ('S'),('M'),('L')) AS s(size_label)
WHERE l.source_product_id = 'MT-WHT-OX-01'
ON CONFLICT DO NOTHING;

-- ── Price history (append-only) ──────────────────────────────────────────────
-- A May observation + a June observation per White Shirt listing, so price-history
-- shows a trend and best-price compares current values across retailers.
INSERT INTO price.price_history (listing_id, price, sale_price, currency, availability, captured_at)
SELECT l.id, 199.00, NULL, 'EUR', 'in_stock', TIMESTAMPTZ '2026-05-10 09:00:00+00'
FROM core.product_listings l WHERE l.source_product_id = 'MT-WHT-OX-01';
INSERT INTO price.price_history (listing_id, price, sale_price, currency, availability, captured_at)
SELECT l.id, 190.00, NULL, 'EUR', 'in_stock', TIMESTAMPTZ '2026-06-08 09:00:00+00'
FROM core.product_listings l WHERE l.source_product_id = 'MT-WHT-OX-01';

INSERT INTO price.price_history (listing_id, price, sale_price, currency, availability, captured_at)
SELECT l.id, 175.00, NULL, 'USD', 'in_stock', TIMESTAMPTZ '2026-05-10 09:00:00+00'
FROM core.product_listings l WHERE l.source_product_id = 'SS-9921';
INSERT INTO price.price_history (listing_id, price, sale_price, currency, availability, captured_at)
SELECT l.id, 175.00, 149.00, 'USD', 'in_stock', TIMESTAMPTZ '2026-06-08 09:00:00+00'
FROM core.product_listings l WHERE l.source_product_id = 'SS-9921';

-- ── Tag junctions ────────────────────────────────────────────────────────────
-- Colors
INSERT INTO core.product_colors (product_id, color_id)
SELECT p.id, c.id FROM core.products p, core.colors c
WHERE (p.canonical_key, c.slug) IN (
    ('atelier-bleu|shirts|white oxford shirt','white'),
    ('maison-gris|blazers|navy wool blazer','navy'),
    ('maison-gris|trousers|grey flannel trousers','grey'),
    ('atelier-bleu|loafers|brown leather loafers','brown')
) ON CONFLICT DO NOTHING;

-- Materials
INSERT INTO core.product_materials (product_id, material_id)
SELECT p.id, m.id FROM core.products p, core.materials m
WHERE (p.canonical_key, m.slug) IN (
    ('atelier-bleu|shirts|white oxford shirt','cotton'),
    ('maison-gris|blazers|navy wool blazer','wool'),
    ('maison-gris|trousers|grey flannel trousers','wool'),
    ('atelier-bleu|loafers|brown leather loafers','leather')
) ON CONFLICT DO NOTHING;

-- Every item is Old Money + Formal-leaning, for by-style/old-money
INSERT INTO core.product_style_tags (product_id, style_tag_id, source, confidence)
SELECT p.id, st.id, 'source', 1.0
FROM core.products p CROSS JOIN core.style_tags st
WHERE st.slug = 'old-money'
ON CONFLICT DO NOTHING;

-- Season Autumn + occasion Business for all
INSERT INTO core.product_seasons (product_id, season_id)
SELECT p.id, s.id FROM core.products p, core.seasons s WHERE s.slug='autumn'
ON CONFLICT DO NOTHING;
INSERT INTO core.product_occasions (product_id, occasion_id)
SELECT p.id, o.id FROM core.products p, core.occasions o WHERE o.slug='business'
ON CONFLICT DO NOTHING;

-- ── Fashion graph: the outfit ────────────────────────────────────────────────
-- White Oxford Shirt  ──MATCHES_WITH──►  Navy Blazer / Grey Trousers / Brown Loafers
INSERT INTO graph.relationships (from_type, from_id, rel_type, to_type, to_id, weight, source, confidence)
SELECT 'product', src.id, 'MATCHES_WITH', 'product', dst.id, w.weight, 'curated', 0.95
FROM core.products src
JOIN (VALUES
    ('maison-gris|blazers|navy wool blazer',       0.96::numeric),
    ('maison-gris|trousers|grey flannel trousers', 0.94::numeric),
    ('atelier-bleu|loafers|brown leather loafers', 0.90::numeric)
) AS w(key, weight) ON TRUE
JOIN core.products dst ON dst.canonical_key = w.key
WHERE src.canonical_key = 'atelier-bleu|shirts|white oxford shirt'
ON CONFLICT DO NOTHING;

-- ── Embeddings (deterministic, offline) ──────────────────────────────────────
-- Build a 512-d vector per product from a per-product seed so cosine similarity is
-- meaningful without downloading a model. Closer seeds => more similar vectors.
DO $$
DECLARE
    rec   RECORD;
    seed  REAL;
    vec   TEXT;
BEGIN
    FOR rec IN SELECT id, canonical_key FROM core.products LOOP
        seed := CASE
            WHEN rec.canonical_key LIKE '%white oxford shirt%'   THEN 1.00
            WHEN rec.canonical_key LIKE '%navy wool blazer%'     THEN 1.20
            WHEN rec.canonical_key LIKE '%grey flannel trousers%'THEN 1.40
            WHEN rec.canonical_key LIKE '%brown leather loafers%'THEN 2.50
            ELSE 0.50 END;
        SELECT '[' || string_agg(round(sin(g * 0.05 + seed)::numeric, 5)::text, ',') || ']'
        INTO vec
        FROM generate_series(1, 512) g;
        INSERT INTO ai.embeddings (product_id, embedding_type, vector, model)
        VALUES (rec.id, 'text', vec::vector, 'seed-demo-v1')
        ON CONFLICT (product_id, embedding_type, model) DO NOTHING;
    END LOOP;
END $$;

-- A couple of AI-inferred attributes (provenanced), to show the ai schema in use.
INSERT INTO ai.product_attributes (product_id, attribute_type, value, confidence, model, model_version)
SELECT p.id, 'style', 'Old Money', 0.91, 'seed-tagger', 'v1'
FROM core.products p WHERE p.canonical_key = 'atelier-bleu|shirts|white oxford shirt';

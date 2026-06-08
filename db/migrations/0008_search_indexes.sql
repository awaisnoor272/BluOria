-- 0008 — Additional search indexes + a hybrid search helper.
-- Core search indexes (products.search_tsv GIN, products.name trgm GIN,
-- embeddings HNSW) are created alongside their tables in 0002/0005. This migration
-- adds the remaining trigram index and a hybrid ranking function.

CREATE INDEX idx_brands_name_trgm ON core.brands USING GIN (name gin_trgm_ops);

-- Hybrid lexical search: combines full-text rank (tsvector) with trigram similarity
-- so both exact-term and fuzzy/typo queries return sensible results. Vector/semantic
-- ranking is layered on top in the API when embeddings are available.
CREATE FUNCTION core.search_products(q TEXT, lim INT DEFAULT 20)
RETURNS TABLE (product_id UUID, name TEXT, score REAL) AS $$
    SELECT
        p.id,
        p.name,
        -- weighted blend: full-text relevance + trigram closeness on the name
        (0.7 * ts_rank(p.search_tsv, plainto_tsquery('simple', q))
         + 0.3 * similarity(p.name, q))::real AS score
    FROM core.products p
    WHERE p.search_tsv @@ plainto_tsquery('simple', q)
       OR p.name % q                       -- pg_trgm similarity operator
    ORDER BY score DESC
    LIMIT lim;
$$ LANGUAGE sql STABLE;

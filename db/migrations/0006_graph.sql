-- 0006 — Fashion Knowledge Graph (Postgres-first).
-- A single generic edge table models ALL relationships between ANY entities.
-- Adding a new relationship type is DATA, not a schema migration.

CREATE TABLE graph.relationships (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    from_type  TEXT NOT NULL,    -- product | brand | color | material | style | season | occasion
    from_id    UUID NOT NULL,
    rel_type   TEXT NOT NULL,    -- MATCHES_WITH | COMPLEMENTS | SIMILAR_TO | SAME_AS
                                 -- | BELONGS_TO_STYLE | SUITS_SEASON | SUITS_OCCASION
    to_type    TEXT NOT NULL,
    to_id      UUID NOT NULL,
    weight     NUMERIC(6,4) NOT NULL DEFAULT 1.0,  -- strength of the relationship
    source     TEXT NOT NULL DEFAULT 'source',     -- source | ai | curated
    confidence NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (from_type, from_id, rel_type, to_type, to_id)
);

-- Forward traversal: "what does X match with?"
CREATE INDEX idx_rel_from ON graph.relationships (from_type, from_id, rel_type);
-- Reverse traversal: "what matches with X?"
CREATE INDEX idx_rel_to   ON graph.relationships (to_type, to_id, rel_type);

-- Convenience view: product-to-product outfit edges, ordered by strength.
-- Powers GET /products/{id}/outfits via a simple, indexed lookup (1 hop). Deeper
-- multi-hop styling uses a recursive CTE in the API layer.
CREATE VIEW graph.outfit_edges AS
SELECT from_id  AS product_id,
       to_id    AS matched_product_id,
       rel_type,
       weight,
       confidence
FROM graph.relationships
WHERE from_type = 'product'
  AND to_type   = 'product'
  AND rel_type IN ('MATCHES_WITH', 'COMPLEMENTS');

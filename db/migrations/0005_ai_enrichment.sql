-- 0005 — AI enrichment layer (kept SEPARATE from raw + source data).
-- Every row records provenance: which model produced it, version, and confidence.

-- Typed inferred attributes (style, color, material, occasion, ...).
CREATE TABLE ai.product_attributes (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id     UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    attribute_type TEXT NOT NULL,          -- e.g. style | color | material | occasion | season
    value          TEXT NOT NULL,
    confidence     NUMERIC(4,3) NOT NULL DEFAULT 0.0,
    model          TEXT NOT NULL,          -- e.g. clip-vit-b32, gpt-tagger
    model_version  TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_ai_attrs_product ON ai.product_attributes(product_id);
CREATE INDEX idx_ai_attrs_type ON ai.product_attributes(attribute_type, value);

-- Embeddings for semantic search, visual search, and similar-product discovery.
-- Dimension 512 matches CLIP ViT-B/32; change to match your chosen model.
CREATE TABLE ai.embeddings (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id     UUID NOT NULL REFERENCES core.products(id) ON DELETE CASCADE,
    embedding_type TEXT NOT NULL,          -- text | image | multimodal
    vector         VECTOR(512) NOT NULL,
    model          TEXT NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (product_id, embedding_type, model)
);

-- HNSW index for fast approximate nearest-neighbour (cosine distance).
CREATE INDEX idx_embeddings_hnsw
    ON ai.embeddings USING hnsw (vector vector_cosine_ops);

-- 0001 — Schemas and extensions.
-- One Postgres instance, five logical schemas. Any schema can later be peeled
-- into its own datastore without touching the others.

CREATE SCHEMA IF NOT EXISTS raw;     -- untouched source payloads + run metadata
CREATE SCHEMA IF NOT EXISTS core;    -- canonical normalized entities
CREATE SCHEMA IF NOT EXISTS price;   -- append-only time-series price observations
CREATE SCHEMA IF NOT EXISTS ai;      -- AI-generated metadata + embeddings
CREATE SCHEMA IF NOT EXISTS graph;   -- typed relationship edges

-- Extensions (all bundled with the pgvector/pgvector:pg16 image).
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";  -- uuid_generate_v4()
CREATE EXTENSION IF NOT EXISTS pg_trgm;       -- fuzzy / trigram matching for dedup + search
CREATE EXTENSION IF NOT EXISTS ltree;         -- hierarchical category paths
CREATE EXTENSION IF NOT EXISTS vector;        -- pgvector: embeddings + ANN similarity

-- Apache AGE (graph) is intentionally NOT enabled here. The graph is modelled as
-- relational edges first (see 0006). Enable AGE only if multi-hop traversal
-- performance later demands openCypher.

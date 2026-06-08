# BluOria Fashion Intelligence Platform — Architecture

> **Status:** v1 reference architecture + runnable local scaffold.
> **Optimization target:** lean, phased. Start Postgres-centric, grow into specialized stores
> (OpenSearch, dedicated graph DB, columnar warehouse) only when scale demands it.
> **Hosting:** runs entirely locally via Docker Compose, with no cloud lock-in.

This document is the design reference. The companion scaffold in this repository implements a
working subset you can run on your machine (see [README](../README.md)).

---

## 1. Goals & guiding principles

BluOria is a **Fashion Intelligence Platform**, not a product database. The infrastructure must:

- Be the **single source of truth** for all fashion data used by BluOria apps.
- Model **relationships** between products/brands/colors/materials/styles (a Fashion Graph), not
  just store rows.
- Treat **AI-generated metadata as first-class but separate** from raw source data (full provenance).
- Let new **data sources be added without changing the core**.
- Scale from a laptop today to **global, multi-region** later — same data model throughout.

Guiding principles:

| Principle | What it means in practice |
|---|---|
| **Product ≠ Offer** | A canonical product is distinct from the per-retailer listings/prices that point to it. This is the backbone of deduplication and price comparison. |
| **Append-only history** | Prices are never mutated; every observation is a new row. Trends, alerts, and "best time to buy" all read from history. |
| **Provenance everywhere** | Every derived attribute records whether it came from a `source` or `ai`, plus a confidence score and model version. |
| **Schema separation** | One Postgres instance, five logical schemas (`raw`, `core`, `price`, `ai`, `graph`). Any schema can later be peeled into its own datastore. |
| **Pluggable edges** | Graph relationships are generic typed edges — a new relationship type is *data*, not a schema migration. |
| **Phased complexity** | Specialized stores are documented growth paths, not day-one requirements. |

---

## 2. System overview

```
                         ┌─────────────────────────────────────────┐
   Sources               │            INGESTION LAYER               │
  (CSV, API,             │  SourceAdapter plugins → raw landing     │
   official feeds,       │  zone (raw.source_records, JSONB)        │
   marketplaces) ──────► │  + raw.ingestion_runs tracking           │
                         └───────────────┬─────────────────────────┘
                                         │ normalize
                         ┌───────────────▼─────────────────────────┐
                         │      NORMALIZATION + DEDUP ENGINE         │
                         │  canonical products  ◄── multi-signal     │
                         │  matching (name/attrs, pHash, vectors)    │
                         └───────────────┬─────────────────────────┘
                                         │
   ┌─────────────────────────────────────┼──────────────────────────────────┐
   │ CORE RELATIONAL (PostgreSQL)         │                                  │
   │  core.products (canonical)           │   PRICE INTELLIGENCE             │
   │   └─ core.product_listings (retailer)│    price.price_history           │
   │       └─ price/availability/size     │    (append-only, partitioned)    │
   │  brands · categories(ltree) · colors │                                  │
   │  materials · style_tags · seasons    │   FASHION GRAPH                  │
   │  occasions · product_images          │    graph.relationships (typed    │
   │                                      │    edges: MATCHES_WITH, SIMILAR, │
   │  AI ENRICHMENT (separate schema)     │    COMPLEMENTS, SAME_AS …)       │
   │   ai.product_attributes (+conf/model)│                                  │
   │   ai.embeddings  vector(N) pgvector  │                                  │
   └──────────────────────┬───────────────────────────────────────────────┘
                          │
            ┌─────────────▼──────────────┐        ┌────────────────────────┐
            │   SEARCH & DISCOVERY        │        │  OBJECT STORAGE        │
            │  Phase 1: Postgres FTS      │        │  MinIO (S3-compatible) │
            │  (tsvector) + pgvector ANN  │        │  product images        │
            │  Phase 2: OpenSearch (opt)  │        └────────────────────────┘
            └─────────────┬──────────────┘
                          │
            ┌─────────────▼──────────────┐
            │   API LAYER (FastAPI)       │  ◄── the ONLY access point for
            │  search / details / similar │       BluOria apps. Apps never
            │  outfits / by-style/color   │       touch external sources.
            │  price-history / best-price │
            │  retailer-comparison        │
            └────────────────────────────┘
```

---

## 3. Database design

A single **PostgreSQL 16** instance, logically separated by schema. The separation keeps concerns
decoupled and makes future extraction cheap (e.g. moving `graph` to Neo4j changes only the graph
access layer).

| Schema | Responsibility | Mutability |
|---|---|---|
| `raw`   | Untouched source payloads + ingestion run metadata. The audit/landing zone. | append-only |
| `core`  | Canonical, normalized entities (products, listings, brands, vocab). | mutable |
| `price` | Time-series price/availability observations. | append-only |
| `ai`    | AI-generated attributes and embeddings, fully provenanced. | append-mostly |
| `graph` | Typed relationship edges between any entities. | mutable |

### 3.1 Core entity model — the dedup-critical split

```
core.brands ─┐
core.categories ─┤
             ▼
   core.products  (CANONICAL, deduplicated item)
        │  1
        │
        │  N
   core.product_listings  (one per retailer: URL, availability, source ids)
        │  1
        │
        │  N
   price.price_history    (price/sale/currency/availability over time)
```

| Table | Purpose | Key columns |
|---|---|---|
| `core.products` | The canonical, deduplicated item. | `id`, `name`, `description`, `brand_id`, `category_id`, `gender`, `canonical_key`, `search_tsv` |
| `core.product_listings` | One row **per retailer** for the same product. | `id`, `product_id`, `retailer_id`, `source_product_id`, `product_url`, `availability`, `current_price`, `sale_price`, `currency`, `last_seen_at` |
| `price.price_history` | Append-only price snapshots per listing, monthly-partitioned. | `listing_id`, `price`, `sale_price`, `currency`, `availability`, `captured_at` |
| `core.brands` | Brand + metadata. | `id`, `name`, `slug`, `country`, `tier`, `metadata` (jsonb) |
| `core.categories` | Hierarchical, gendered. | `id`, `parent_id`, `name`, `slug`, `path` (ltree), `gender` |
| `core.retailers` | Source retailer info. | `id`, `name`, `slug`, `base_url`, `country`, `default_currency` |
| `core.product_images` | Multiple images per product/listing. | `id`, `product_id`, `listing_id`, `storage_key`, `url`, `position`, `is_primary`, `phash`, `width`, `height` |
| `core.colors` | Color vocabulary. | `id`, `name`, `hex`, `color_family` |
| `core.materials` / `core.style_tags` / `core.seasons` / `core.occasions` | Controlled vocabularies. | `id`, `name`, `slug` |
| `core.product_colors` / `_materials` / `_style_tags` / `_seasons` / `_occasions` | M2M junctions. | `product_id`, `<vocab>_id`, `source` (`source`/`ai`), `confidence` |
| `core.product_sizes` | Size + availability at the **listing** level (sizing differs per retailer). | `listing_id`, `size_label`, `available` |

Why product-level vs listing-level matters:
- **Colors, materials, style, gender, category** describe the *item* → product level.
- **Price, availability, URL, sizes in stock, source id** differ per store → listing level.

### 3.2 Indexing strategy
- B-tree on all FKs and `slug`/`canonical_key` lookups.
- `pg_trgm` GIN on `core.products.name` and brand names for fuzzy matching/dedup.
- `tsvector` GIN (`search_tsv`) for full-text.
- `gist` on `core.categories.path` (ltree) for subtree queries.
- HNSW (pgvector) on `ai.embeddings.vector` for ANN similarity.
- BRIN on `price.price_history.captured_at` within each partition.

---

## 4. Data ingestion layer

A plugin framework so **new sources are added without modifying the core**.

```
register(name) ──► SourceAdapter
                     ├─ fetch()      -> Iterable[RawRecord]    # pull from source
                     └─ normalize(r) -> CanonicalProduct       # map to canonical shape

Orchestrator.run(adapter_name):
    run_id = open raw.ingestion_runs
    for record in adapter.fetch():
        raw.source_records  <- record.payload (JSONB, hashed)
        canonical = adapter.normalize(record)
        dedup.upsert(canonical)        # -> core.products + core.product_listings + price.price_history
    close raw.ingestion_runs (stats)
```

- **`SourceAdapter` (ABC)** — every source implements `fetch` + `normalize`. The core never
  imports a concrete adapter; it only iterates the registry.
- **Registry** — a decorator (`@register("csv")`) adds an adapter to a dict. Adding SHEIN later is:
  drop a file, decorate the class. No core edit.
- **Raw landing zone** — `raw.source_records` stores the original payload verbatim (JSONB) with a
  content hash for idempotency. Re-ingesting unchanged data is a no-op.
- **Shipped adapters:** `csv` (working), `mock_api` (working — simulates a retailer JSON API),
  and `retailer_template.py` (documented template for real official-API integrations).

> **Scrapers:** This scaffold deliberately ships **no live scrapers** for SHEIN/Zara/Farfetch/etc.
> See [§11 Security & legal](#11-security--legal). Real retailer connectors should use official
> product APIs, affiliate/partner feeds, or licensed datasets, implemented behind the same
> `SourceAdapter` interface.

---

## 5. Deduplication engine

Goal: collapse the same physical item across retailers into **one** `core.products` row while
preserving **every** listing, price record, and per-retailer availability.

Multi-signal pipeline:

1. **Blocking** — compute a normalized key (`brand + category + cleaned name`) to shrink the
   candidate set; only compare within a block.
2. **Attribute scoring** —
   - exact match on **GTIN/EAN/UPC/MPN** when present → strong signal;
   - fuzzy product-name similarity (`pg_trgm` similarity);
   - agreement on color / material / gender.
3. **Visual** (Phase 2) — perceptual hash (pHash) Hamming distance + image-embedding cosine
   similarity via pgvector.
4. **Decision** —
   - score ≥ high threshold → attach listing to the existing canonical product, record a
     `SAME_AS` edge in the graph;
   - score < low threshold → create a new canonical product;
   - in-between → queue for human review (`core` flag), defaulting to "new" to avoid bad merges.

The scaffold implements steps 1–2 (exact key + trigram name + attribute agreement), which is
enough to demonstrate the one-product / many-listings outcome end-to-end.

---

## 6. Fashion Knowledge Graph (Postgres-first)

A single generic edge table models all relationships:

```sql
graph.relationships(
  id, from_type, from_id, rel_type, to_type, to_id,
  weight numeric, source text, confidence numeric, created_at
)
```

- **Entities** (`*_type`): `product`, `brand`, `color`, `material`, `style`, `season`, `occasion`.
- **Relationship types** (`rel_type`): `MATCHES_WITH`, `COMPLEMENTS`, `SIMILAR_TO`, `SAME_AS`,
  `BELONGS_TO_STYLE`, `SUITS_SEASON`, `SUITS_OCCASION`.
- **Weight/confidence** rank traversals (e.g. how strong an outfit match is).

Example — *outfit* query (the brief's canonical example):

```
White Shirt ──MATCHES_WITH──► Navy Blazer
            ──MATCHES_WITH──► Grey Trousers
            ──MATCHES_WITH──► Brown Loafers
```

Served by a **recursive CTE** for the 1–2 hop styling queries we need now. Because edges are
generic, "products that match a white shirt *and* fit an Old-Money style for Autumn" is a filtered
traversal, not new schema.

**Growth path:** enable **Apache AGE** in the same Postgres for openCypher, or migrate the `graph`
schema to **Neo4j / Amazon Neptune** if deep multi-hop traversals become hot — the rest of the
system is unaffected because only the graph access layer changes.

---

## 7. AI enrichment layer

All AI output lands in the `ai` schema and **never overwrites source data**.

| Table | Contents |
|---|---|
| `ai.product_attributes` | One row per inferred attribute: `product_id`, `attribute_type` (e.g. `style`, `color`, `material`, `occasion`), `value`, `confidence`, `model`, `model_version`, `created_at`. |
| `ai.embeddings` | `product_id`, `embedding_type` ∈ {`text`, `image`, `multimodal`}, `vector` (pgvector), `model`, `created_at`. Powers semantic search, visual search, and similar-product discovery. |

Processing model: an **async worker** consumes a queue (Redis) and runs pluggable `Enricher`
implementations:

```
Enricher (interface)
   ├─ TextTagger        (LLM / classifier → style, occasion tags)
   ├─ ColorDetector     (image → dominant colors)
   ├─ MaterialClassifier(image/text → materials)
   └─ Embedder          (text/image → vector)
```

The scaffold ships the worker skeleton, the `Enricher` interface, and a pgvector example with
precomputed sample embeddings (so the similar-products path runs **offline**, with no model
download). Production swaps in real models (e.g. CLIP for image, a text embedding model, an LLM for
tagging) behind the same interface.

AI-derived tags also flow into the `core.product_*` junctions with `source='ai'` and a
`confidence`, so the API can choose to surface human/source tags, AI tags, or both.

---

## 8. Search & discovery (hybrid, phased)

**Phase 1 (in scaffold) — one database:**
- **Full-text:** Postgres `tsvector` (`search_tsv` on products) with GIN index.
- **Fuzzy / typo:** `pg_trgm` similarity.
- **Semantic / visual:** `pgvector` ANN (HNSW, cosine) over `ai.embeddings`.
- **Hybrid rank:** combine lexical score and vector distance (weighted) in a single SQL query.

**Phase 2 (documented; optional Compose service) — specialized:**
- **OpenSearch** for high-scale full-text, rich faceting, and typo-tolerance at volume. Keep
  vectors in pgvector, or move to OpenSearch k-NN for a single hybrid engine.
- Recommend **OpenSearch over Elasticsearch** for the open-source / local-first license posture.

Decision guide: stay on Postgres FTS until result quality or query latency degrades under real
catalog size; introduce OpenSearch as a **read projection** (Postgres remains source of truth) fed
by the same ingestion/enrichment pipeline.

---

## 9. API layer (FastAPI — the single access point)

BluOria applications talk **only** to this API; they never connect to external sources or query the
database directly.

| Endpoint | Purpose |
|---|---|
| `GET /products/search?q=&style=&color=&...` | Hybrid full-text + filters. |
| `GET /products/{id}` | Full product detail incl. listings, images, tags. |
| `GET /products/{id}/similar` | Vector / attribute similarity. |
| `GET /products/{id}/outfits` | Graph traversal of `MATCHES_WITH` / `COMPLEMENTS`. |
| `GET /products/by-style/{style}` | Filter by style tag. |
| `GET /products/by-color/{color}` | Filter by color. |
| `GET /products/{id}/price-history` | Time series from `price.price_history`. |
| `GET /products/{id}/best-price` | Cheapest current listing across retailers. |
| `GET /products/{id}/retailers` | Per-retailer comparison (price/availability). |
| `POST /ingest/run/{adapter}` | Internal: trigger an ingestion run. |
| `GET /health` | Liveness. |

Cross-cutting: API-key auth now (OAuth2/JWT later), per-key rate limiting, pagination, and
response caching in Redis for hot reads.

---

## 10. Scalability path (lean → enterprise)

| Stage | Trigger | Move |
|---|---|---|
| 1 | day one | Single Postgres (5 schemas) + Redis + MinIO + FastAPI, all in Compose. |
| 2 | read load grows | Add Postgres **read replicas**; route reads. Stateless API scales horizontally behind a load balancer. |
| 3 | price table large | Already **monthly-partitioned**; add partition pruning + retention/rollups. |
| 4 | search quality/latency | Peel search into **OpenSearch** as a read projection. |
| 5 | graph traversals hot | Move `graph` to **Apache AGE** (in-place) or **Neo4j/Neptune**. |
| 6 | analytics / ML | Stream `raw`/`price` to a **columnar warehouse** (DuckDB locally; BigQuery/Redshift in cloud) for trend analysis & feature engineering. |
| 7 | global users | **Multi-region** managed Postgres + image **CDN** + regional API. |

Real-time updates: ingestion publishes change events (Redis Streams now, Kafka/MSK later) that
fan out to search indexing, enrichment, and cache invalidation.

---

## 11. Security & legal

- **Secrets:** per-source API keys and DB credentials via environment/secret store, never committed.
  `.env.example` documents the shape; real `.env` is gitignored.
- **Least privilege:** distinct DB roles per schema; the API role cannot write to `raw`.
- **API security:** API-key auth + rate limiting now; OAuth2/JWT + scopes later. Input validation
  via Pydantic schemas.
- **Data exposure:** product catalog data is non-PII, which keeps the blast radius low. User
  personalization data (future) lives in its own service with stricter controls.
- **Image access:** MinIO/S3 objects served via signed URLs, not public buckets.
- **⚠️ Legal / ToS guardrail (critical):** Only ingest from sources you have the right to use —
  official product APIs, affiliate/partner feeds, or licensed datasets. Scraping retailers such as
  SHEIN, Zara, Farfetch, Net-a-Porter, SSENSE, Pinterest, or Vestiaire generally violates their
  Terms of Service and may breach local laws; it is also operationally brittle. The ingestion
  framework is source-agnostic precisely so compliant connectors can be added per retailer.

---

## 12. Recommended technology stack (local-first / cloud-agnostic)

| Concern | Choice | Why |
|---|---|---|
| Primary DB | **PostgreSQL 16** + `pgvector` + `pg_trgm` (+ optional Apache AGE) | One engine covers relational, vector, fuzzy, FTS, and (later) graph. |
| Object storage | **MinIO** (S3-compatible) | Local S3 for images; swap for real S3/GCS in cloud with no code change. |
| Cache + queue | **Redis** | Response cache + ingestion/enrichment job queue + Streams for events. |
| API | **FastAPI** + SQLAlchemy + Alembic (Python) | Best AI/ML ecosystem fit; async; auto OpenAPI docs. |
| Search (Phase 2) | **OpenSearch** | Open-source, k-NN + FTS at scale. |
| Orchestration | **Docker Compose** | Whole stack on a laptop; lifts to k8s later. |
| DB inspection | **Adminer** | Lightweight web UI for the five schemas. |

The same architecture lifts to any cloud: Postgres→RDS/Aurora/AlloyDB, MinIO→S3/GCS, Redis→
ElastiCache/Memorystore, OpenSearch→managed OpenSearch, Compose→EKS/GKE — without changing the
data model or application code.

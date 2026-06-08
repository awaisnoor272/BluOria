# BluOria — Fashion Intelligence Platform (local scaffold)

A centralized **Fashion Knowledge Base + Fashion Graph** that can power AI styling,
outfit recommendations, discovery, and pricing intelligence — designed lean and
Postgres-centric, runnable entirely on your laptop via Docker, and architected to
scale to global/multi-region later.

- **Full architecture & design rationale:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- This README covers **running and verifying** the scaffold.

> ℹ️ **Scope note.** This scaffold ships **no live scrapers** for SHEIN/Zara/Farfetch/etc.
> Scraping those violates their Terms of Service and is brittle/legally risky. Instead it
> ships the pluggable **ingestion framework** + a working **CSV adapter** and **mock-API
> adapter**. Real retailer connectors are added via official APIs / partner feeds behind the
> same interface — see [`ingestion/adapters/retailer_template.py`](ingestion/adapters/retailer_template.py).

---

## What's in the box

| Layer | Tech | Where |
|---|---|---|
| Database (relational + vector + FTS + graph) | PostgreSQL 16 + pgvector + pg_trgm + ltree | [db/migrations](db/migrations) |
| Object storage (images) | MinIO (S3-compatible) | `docker-compose.yml` |
| Cache + queue | Redis | `docker-compose.yml` |
| Ingestion framework | pluggable `SourceAdapter` + dedup engine | [ingestion/](ingestion) |
| AI enrichment | `Enricher` interface + worker skeleton | [ingestion/enrichment](ingestion/enrichment) |
| API (single access point) | FastAPI | [api/](api) |
| Search (Phase 2, optional) | OpenSearch | compose `search` profile |
| DB inspection | Adminer | `docker-compose.yml` |

---

## Prerequisites

- **Docker Desktop** (with Docker Compose v2). That's the only requirement to run the stack.
  *(Docker is not installed on this machine, so the steps below were authored but not executed
  here — they are the exact commands to run on a Docker-enabled host.)*

## Run it

```powershell
# from the project root (PowerShell)
Copy-Item .env.example .env          # optional: defaults work out of the box
docker compose up -d --build
```

On first boot the Postgres container runs every `db/migrations/*.sql` then `seed.sql`
automatically (only when the data volume is empty).

| Service | URL |
|---|---|
| API (OpenAPI docs) | http://localhost:8000/docs |
| API health | http://localhost:8000/health |
| Adminer (DB UI) | http://localhost:8080  (System: PostgreSQL, Server: `db`, User/Pass/DB: `bluoria`) |
| MinIO console | http://localhost:9001  (`minioadmin` / `minioadmin`) |

Optional Phase-2 search service:

```powershell
docker compose --profile search up -d   # adds OpenSearch on :9200
```

---

## Verify end-to-end

All endpoints are browsable at **http://localhost:8000/docs**. CLI checks (PowerShell):

```powershell
# 1. Health + seeded product count
curl http://localhost:8000/health

# 2. Ingestion: load the sample CSV (creates raw records -> dedup -> core)
curl -X POST http://localhost:8000/ingest/run/csv
#    Then the mock retailer API (re-lists the White Oxford Shirt under a new retailer)
curl -X POST http://localhost:8000/ingest/run/mock_api

# 3. Hybrid search (full-text + fuzzy)
curl "http://localhost:8000/products/search?q=white+oxford+shirt"

# capture the White Oxford Shirt id from the search result, then:
$pid = "<product-id-from-search>"

# 4. Dedup payoff — ONE product, MANY retailer listings + comparison
curl "http://localhost:8000/products/$pid/retailers"

# 5. Outfit graph — White Shirt -> Navy Blazer / Grey Trousers / Brown Loafers
curl "http://localhost:8000/products/$pid/outfits"

# 6. Price intelligence
curl "http://localhost:8000/products/$pid/price-history"
curl "http://localhost:8000/products/$pid/best-price"

# 7. Discovery by tag
curl "http://localhost:8000/products/by-style/old-money"
curl "http://localhost:8000/products/by-color/navy"

# 8. Similar products (pgvector ANN over seeded embeddings)
curl "http://localhost:8000/products/$pid/similar"
```

**What proves it works:**
- After step 2, the White Oxford Shirt has listings from **Mytheresa + SSENSE** (seed) plus
  **example-retailer** (mock API) and **Farfetch** (CSV) — all collapsed onto **one**
  `core.products` row by GTIN/canonical-key matching. Inspect in Adminer:
  `SELECT count(*) FROM core.products;` vs `SELECT count(*) FROM core.product_listings;`.
- `best-price` returns the cheapest in-stock listing across those retailers.
- `outfits` returns the three curated matches.

### Inspect the schema separation
In Adminer, the database `bluoria` shows the five schemas: `raw`, `core`, `price`, `ai`, `graph`.
Raw source payloads live in `raw.source_records`; AI output in `ai.product_attributes` /
`ai.embeddings`; relationships in `graph.relationships`.

---

## Project layout

```
api/            FastAPI app — the single access point (routers: search, products, prices, outfits, ingest)
ingestion/      Pluggable SourceAdapter framework + dedup engine + AI enrichment skeleton
  adapters/     csv (working), mock_api (working), retailer_template (for official APIs)
db/             Dockerfile (postgres+pgvector), migrations/ (0001-0008), seed/seed.sql
docs/           ARCHITECTURE.md — full design
samples/        products.csv demo data for the CSV adapter
docker-compose.yml · Dockerfile.api · .env.example
```

## Adding a new data source (no core changes)

1. Create `ingestion/adapters/my_source.py` implementing `fetch()` + `normalize()`.
2. Decorate the class with `@register("my_source")`.
3. Import it in `ingestion/adapters/__init__.py`.
4. Run it: `POST /ingest/run/my_source`.

Only ingest from sources you're authorized to use (official APIs, affiliate/partner feeds,
licensed data) — see the legal note in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#11-security--legal).

## Notes on the lean build

- The graph is modelled as relational edges (`graph.relationships`) — migrate to Apache AGE /
  Neo4j only if deep multi-hop traversals demand it.
- Search is Postgres FTS + pgvector now; OpenSearch is a documented, drop-in growth path
  (compose `search` profile).
- For brevity the data layer uses psycopg + plain-SQL migrations. A larger codebase can layer
  SQLAlchemy + Alembic on top without schema changes.

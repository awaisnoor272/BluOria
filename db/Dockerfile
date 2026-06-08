# PostgreSQL 16 with pgvector for embeddings + similarity search.
# pg_trgm and ltree ship with the postgres contrib modules in this image.
FROM pgvector/pgvector:pg16

# Postgres runs every *.sql in /docker-entrypoint-initdb.d in alphabetical order,
# but ONLY on first boot (when the data volume is empty). It does not recurse into
# subdirectories. Numeric prefixes order the migrations; the seed is named to sort
# last so it runs after every migration has applied.
COPY migrations/ /docker-entrypoint-initdb.d/
COPY seed/seed.sql /docker-entrypoint-initdb.d/zzzz_seed.sql

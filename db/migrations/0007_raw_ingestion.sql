-- 0007 — Raw landing zone + ingestion run tracking.
-- Source payloads are stored verbatim (JSONB) and never edited. This is the audit
-- trail and the replay source if normalization logic changes later.

CREATE TABLE raw.ingestion_runs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source      TEXT NOT NULL,             -- logical source name (csv, shein, ...)
    adapter     TEXT NOT NULL,             -- adapter key that produced the run
    status      TEXT NOT NULL DEFAULT 'running',  -- running | completed | failed
    stats       JSONB NOT NULL DEFAULT '{}'::jsonb,  -- {fetched, inserted, deduped, errors}
    error       TEXT,
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ
);

CREATE TABLE raw.source_records (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id      UUID NOT NULL REFERENCES raw.ingestion_runs(id) ON DELETE CASCADE,
    source      TEXT NOT NULL,
    source_id   TEXT,                      -- the source's own id for the record, if any
    payload     JSONB NOT NULL,            -- the original record, untouched
    raw_hash    TEXT NOT NULL,             -- content hash for idempotency / change detection
    fetched_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_source_records_run ON raw.source_records(run_id);
-- Idempotency: the same source record content is stored once per source.
CREATE UNIQUE INDEX uq_source_records_hash ON raw.source_records(source, raw_hash);

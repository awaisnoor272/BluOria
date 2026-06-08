-- 0004 — Price intelligence: append-only, time-partitioned history.
-- Prices are NEVER mutated. Every observation is a new row. Price tracking,
-- drop alerts, trend analysis, cheapest-retailer detection, and best-time-to-buy
-- all read from this table.

-- Partitioned by month on captured_at for cheap pruning and fast recent-range scans.
-- For a partitioned table the primary key must include the partition key, so the
-- PK is (id, captured_at).
CREATE TABLE price.price_history (
    id           BIGINT GENERATED ALWAYS AS IDENTITY,
    listing_id   UUID NOT NULL REFERENCES core.product_listings(id) ON DELETE CASCADE,
    price        NUMERIC(12,2),
    sale_price   NUMERIC(12,2),
    currency     TEXT NOT NULL DEFAULT 'USD',
    availability TEXT NOT NULL DEFAULT 'unknown',
    captured_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id, captured_at)
) PARTITION BY RANGE (captured_at);

CREATE INDEX idx_price_history_listing ON price.price_history (listing_id, captured_at DESC);

-- A catch-all DEFAULT partition means inserts never fail even before a monthly
-- partition exists. In production a scheduled job pre-creates monthly partitions
-- (e.g. pg_partman) and rows migrate out of DEFAULT; for local/dev this is enough.
CREATE TABLE price.price_history_default PARTITION OF price.price_history DEFAULT;

-- Example explicit monthly partitions (the seed inserts land in DEFAULT or here).
CREATE TABLE price.price_history_2026_05 PARTITION OF price.price_history
    FOR VALUES FROM ('2026-05-01') TO ('2026-06-01');
CREATE TABLE price.price_history_2026_06 PARTITION OF price.price_history
    FOR VALUES FROM ('2026-06-01') TO ('2026-07-01');

-- Helper: create a monthly partition on demand (idempotent). Called by the app
-- before backfilling historical observations.
CREATE FUNCTION price.ensure_month_partition(p_month DATE) RETURNS void AS $$
DECLARE
    start_date DATE := date_trunc('month', p_month)::date;
    end_date   DATE := (date_trunc('month', p_month) + INTERVAL '1 month')::date;
    part_name  TEXT := format('price_history_%s', to_char(start_date, 'YYYY_MM'));
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'price' AND c.relname = part_name
    ) THEN
        EXECUTE format(
            'CREATE TABLE price.%I PARTITION OF price.price_history FOR VALUES FROM (%L) TO (%L)',
            part_name, start_date, end_date
        );
    END IF;
END;
$$ LANGUAGE plpgsql;

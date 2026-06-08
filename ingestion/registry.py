"""Adapter registry + ingestion orchestrator.

The registry is a simple decorator-populated dict. The orchestrator runs any
registered adapter by key: it records the run, lands raw payloads, normalizes each
record, and hands the result to the dedup engine — all without knowing which
concrete adapter it is driving.
"""
from __future__ import annotations

import json
from typing import Callable, Iterable, Type

from psycopg.connection import Connection
from psycopg.rows import tuple_row

from .base import RawRecord, SourceAdapter
from .dedup import DedupEngine

_REGISTRY: dict[str, Type[SourceAdapter]] = {}


def register(key: str) -> Callable[[Type[SourceAdapter]], Type[SourceAdapter]]:
    """Class decorator: register an adapter under ``key``."""

    def _wrap(cls: Type[SourceAdapter]) -> Type[SourceAdapter]:
        cls.key = key
        _REGISTRY[key] = cls
        return cls

    return _wrap


def get_adapter(key: str) -> SourceAdapter:
    if key not in _REGISTRY:
        raise KeyError(f"No adapter registered under '{key}'. Known: {sorted(_REGISTRY)}")
    return _REGISTRY[key]()


def available_adapters() -> list[str]:
    return sorted(_REGISTRY)


class Orchestrator:
    """Drives one ingestion run end-to-end against a Postgres connection."""

    def __init__(self, conn: Connection):
        self.conn = conn
        self.dedup = DedupEngine(conn)

    def run(self, adapter_key: str) -> dict:
        adapter = get_adapter(adapter_key)
        stats = {"fetched": 0, "raw_stored": 0, "new_products": 0, "new_listings": 0, "errors": 0}

        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO raw.ingestion_runs (source, adapter, status) "
                "VALUES (%s, %s, 'running') RETURNING id",
                (adapter.source_name, adapter.key),
            )
            run_id = cur.fetchone()[0]
        self.conn.commit()

        try:
            for record in adapter.fetch():
                stats["fetched"] += 1
                try:
                    stored = self._land_raw(run_id, record)
                    if stored:
                        stats["raw_stored"] += 1
                    canonical = adapter.normalize(record)
                    if canonical is None:
                        continue
                    result = self.dedup.upsert(canonical)
                    stats["new_products"] += int(result.product_created)
                    stats["new_listings"] += int(result.listing_created)
                except Exception:  # noqa: BLE001 — one bad record must not kill the run
                    stats["errors"] += 1
                    self.conn.rollback()
            self._close_run(run_id, "completed", stats)
        except Exception as exc:  # noqa: BLE001
            self._close_run(run_id, "failed", stats, error=str(exc))
            raise

        return {"run_id": str(run_id), **stats}

    def _land_raw(self, run_id, record: RawRecord) -> bool:
        """Store the raw payload; returns False if it was a duplicate (idempotent)."""
        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(
                "INSERT INTO raw.source_records (run_id, source, source_id, payload, raw_hash) "
                "VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (source, raw_hash) DO NOTHING RETURNING id",
                (run_id, record.source, record.source_id, json.dumps(record.payload), record.raw_hash),
            )
            inserted = cur.fetchone() is not None
        self.conn.commit()
        return inserted

    def _close_run(self, run_id, status: str, stats: dict, error: str | None = None) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE raw.ingestion_runs SET status=%s, stats=%s, error=%s, finished_at=now() "
                "WHERE id=%s",
                (status, json.dumps(stats), error, run_id),
            )
        self.conn.commit()

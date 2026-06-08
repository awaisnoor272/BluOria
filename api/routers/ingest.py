"""Internal ingestion control endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ingestion.registry import Orchestrator, available_adapters

from ..db import get_conn
from ..schemas import IngestResult

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.get("/adapters")
def list_adapters() -> list[str]:
    """Registered source adapters that can be run."""
    return available_adapters()


@router.post("/run/{adapter}", response_model=IngestResult)
def run_ingestion(adapter: str):
    """Trigger a synchronous ingestion run for one adapter.

    In production this enqueues a background job; for the scaffold it runs inline so
    the result (and dedup outcome) is visible immediately."""
    if adapter not in available_adapters():
        raise HTTPException(404, f"Unknown adapter '{adapter}'. Known: {available_adapters()}")
    with get_conn() as conn:
        # The orchestrator manages its own commits per record.
        result = Orchestrator(conn).run(adapter)
    return IngestResult(**result)

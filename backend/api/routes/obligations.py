"""Obligations routes (refactored from main.py)."""

import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/obligations", tags=["Obligations"])

DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"


class Obligation(BaseModel):
    """Legal obligation extracted from regulatory documents."""

    obrigacao_id: str = Field(..., description="Unique obligation ID")
    tipo: str = Field(..., description="Type: IMPLEMENTACAO, PROCEDIMENTO, VEDACAO, AUTORIZACAO")
    titulo: Optional[str] = Field(None, description="Short title")
    descricao: str = Field(..., description="Full description")
    prazo: Optional[str] = Field(None, description="Deadline if applicable")
    penalidade: Optional[str] = Field(None, description="Penalty for non-compliance")
    artigo_referencia: str = Field("", description="Legal article reference")
    sistemas_afetados: list[str] = Field(default_factory=list, description="Affected systems")
    prioridade: str = Field("MEDIUM", description="Priority: CRITICAL, HIGH, MEDIUM, LOW")
    fonte_doc: str = Field("", description="Source document")
    confianca: float = Field(0.0, description="Confidence score 0-1")


class ObligationStats(BaseModel):
    """Statistics about obligations."""

    total: int
    by_type: dict[str, int]
    by_priority: dict[str, int]
    by_source: dict[str, int]
    avg_confidence: float


class SearchResult(BaseModel):
    """Search result with pagination."""

    items: list[Obligation]
    total: int
    page: int
    page_size: int
    pages: int


# Cache
_obligations: list[dict] = []


def load_obligations() -> list[dict]:
    """Load obligations from JSON file."""
    global _obligations
    if not _obligations:
        # Try multiple possible filenames
        possible_files = [
            "obligations_opus_hyde_deduplicated.json",
            "obligations_opus_hyde.json",
            "obligations_federal_geral_hyde.json",
            "obligations_geral_hyde.json",
        ]
        for filename in possible_files:
            path = DATA_DIR / filename
            if path.exists():
                with open(path, encoding="utf-8") as f:
                    _obligations = json.load(f)
                break
    return _obligations


def reload_obligations():
    """Force reload obligations."""
    global _obligations
    _obligations = []
    return load_obligations()


@router.get("/", response_model=SearchResult)
async def list_obligations(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    tipo: Optional[str] = Query(None, description="Filter by type"),
    prioridade: Optional[str] = Query(None, description="Filter by priority"),
    fonte: Optional[str] = Query(None, description="Filter by source document"),
):
    """List all obligations with pagination and filters."""
    obligations = load_obligations()

    # Apply filters
    filtered = obligations
    if tipo:
        filtered = [o for o in filtered if o.get("tipo") == tipo.upper()]
    if prioridade:
        filtered = [o for o in filtered if o.get("prioridade") == prioridade.upper()]
    if fonte:
        filtered = [o for o in filtered if fonte.lower() in o.get("fonte_doc", "").lower()]

    # Pagination
    total = len(filtered)
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    start = (page - 1) * page_size
    end = start + page_size
    items = filtered[start:end]

    return SearchResult(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/search", response_model=SearchResult)
async def search_obligations(
    q: str = Query(..., min_length=2, description="Search query"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Search obligations by text (description and article)."""
    obligations = load_obligations()
    query = q.lower()

    results = []
    for obr in obligations:
        descricao = obr.get("descricao", "").lower()
        artigo = obr.get("artigo_referencia", "").lower()
        if query in descricao or query in artigo:
            results.append(obr)

    # Pagination
    total = len(results)
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    start = (page - 1) * page_size
    end = start + page_size
    items = results[start:end]

    return SearchResult(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/stats", response_model=ObligationStats)
async def get_stats():
    """Get statistics about all obligations."""
    obligations = load_obligations()

    if not obligations:
        return ObligationStats(
            total=0,
            by_type={},
            by_priority={},
            by_source={},
            avg_confidence=0.0,
        )

    by_type: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    by_source: dict[str, int] = {}
    total_conf = 0.0

    for obr in obligations:
        tipo = obr.get("tipo", "OUTROS")
        by_type[tipo] = by_type.get(tipo, 0) + 1

        prio = obr.get("prioridade", "MEDIUM")
        by_priority[prio] = by_priority.get(prio, 0) + 1

        fonte = obr.get("fonte_doc", "Desconhecido")
        by_source[fonte] = by_source.get(fonte, 0) + 1

        total_conf += obr.get("confianca", 0)

    return ObligationStats(
        total=len(obligations),
        by_type=by_type,
        by_priority=by_priority,
        by_source=by_source,
        avg_confidence=total_conf / len(obligations),
    )


@router.get("/{obligation_id}", response_model=Obligation)
async def get_obligation(obligation_id: str):
    """Get a specific obligation by ID."""
    obligations = load_obligations()
    for obr in obligations:
        if obr.get("obrigacao_id") == obligation_id:
            return obr
    raise HTTPException(status_code=404, detail="Obligation not found")


@router.get("/types/list")
async def get_types():
    """Get all obligation types."""
    obligations = load_obligations()
    types = set(obr.get("tipo", "OUTROS") for obr in obligations)
    return {"types": sorted(types)}


@router.get("/priorities/list")
async def get_priorities():
    """Get all priority levels."""
    return {"priorities": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]}


@router.get("/sources/list")
async def get_sources():
    """Get all source documents."""
    obligations = load_obligations()
    sources = set(obr.get("fonte_doc", "Desconhecido") for obr in obligations)
    return {"sources": sorted(sources)}


@router.post("/reload")
async def reload():
    """Reload obligations from file."""
    obligations = reload_obligations()
    return {"message": "Obligations reloaded", "count": len(obligations)}

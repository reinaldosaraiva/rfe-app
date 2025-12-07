"""Document upload and management routes."""

import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

# Data directories
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)

# In-memory document store (would be DB in production)
_documents: dict[str, dict] = {}


class DocumentInfo(BaseModel):
    """Document metadata."""

    doc_id: str = Field(..., description="Unique document ID")
    filename: str = Field(..., description="Original filename")
    jurisdiction: str = Field(..., description="federal, estadual, municipal")
    domain: str = Field(..., description="Domain: tributario, licitacoes, etc.")
    description: Optional[str] = Field(None, description="User description")
    uploaded_at: str = Field(..., description="Upload timestamp")
    status: str = Field(..., description="pending, ingested, extracted, error")
    file_size: int = Field(..., description="File size in bytes")
    file_path: str = Field(..., description="Path to uploaded file")


class DocumentList(BaseModel):
    """List of documents."""

    items: list[DocumentInfo]
    total: int


class UploadResponse(BaseModel):
    """Upload response."""

    doc_id: str
    message: str
    filename: str
    status: str


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(..., description="PDF file to upload"),
    jurisdiction: str = Form("federal", description="Jurisdiction level"),
    domain: str = Form("geral", description="Regulatory domain"),
    description: str = Form(None, description="Optional description"),
):
    """Upload a regulatory PDF document."""
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Generate unique ID
    doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"

    # Save file
    safe_filename = f"{doc_id}_{file.filename.replace(' ', '_')}"
    file_path = PDF_DIR / safe_filename

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # Get file size
    file_size = file_path.stat().st_size

    # Store document info
    doc_info = {
        "doc_id": doc_id,
        "filename": file.filename,
        "jurisdiction": jurisdiction,
        "domain": domain,
        "description": description,
        "uploaded_at": datetime.now().isoformat(),
        "status": "pending",
        "file_size": file_size,
        "file_path": str(file_path),
    }
    _documents[doc_id] = doc_info

    return UploadResponse(
        doc_id=doc_id,
        message="Document uploaded successfully",
        filename=file.filename,
        status="pending",
    )


@router.get("/", response_model=DocumentList)
async def list_documents(
    status: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    domain: Optional[str] = None,
):
    """List all uploaded documents."""
    docs = list(_documents.values())

    # Apply filters
    if status:
        docs = [d for d in docs if d["status"] == status]
    if jurisdiction:
        docs = [d for d in docs if d["jurisdiction"] == jurisdiction]
    if domain:
        docs = [d for d in docs if d["domain"] == domain]

    return DocumentList(items=docs, total=len(docs))


@router.get("/{doc_id}", response_model=DocumentInfo)
async def get_document(doc_id: str):
    """Get document info by ID."""
    if doc_id not in _documents:
        raise HTTPException(status_code=404, detail="Document not found")
    return _documents[doc_id]


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """Delete a document."""
    if doc_id not in _documents:
        raise HTTPException(status_code=404, detail="Document not found")

    doc = _documents[doc_id]

    # Delete file
    file_path = Path(doc["file_path"])
    if file_path.exists():
        file_path.unlink()

    # Remove from store
    del _documents[doc_id]

    return {"message": "Document deleted", "doc_id": doc_id}


@router.patch("/{doc_id}/status")
async def update_document_status(doc_id: str, status: str):
    """Update document status."""
    if doc_id not in _documents:
        raise HTTPException(status_code=404, detail="Document not found")

    valid_statuses = ["pending", "ingesting", "ingested", "extracting", "extracted", "error"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")

    _documents[doc_id]["status"] = status
    return _documents[doc_id]

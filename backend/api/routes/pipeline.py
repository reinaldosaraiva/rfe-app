"""Pipeline execution routes."""

import asyncio
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/pipeline", tags=["Pipeline"])

DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"


class PipelineStep(str, Enum):
    """Pipeline execution steps."""

    UPLOAD = "upload"
    INGEST = "ingest"
    EXTRACT = "extract"
    VALIDATE = "validate"
    GENERATE = "generate"
    COMPLETE = "complete"


class JobStatus(str, Enum):
    """Job execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineJob(BaseModel):
    """Pipeline job information."""

    job_id: str = Field(..., description="Unique job ID")
    doc_id: str = Field(..., description="Document being processed")
    jurisdiction: str = Field(..., description="Jurisdiction level")
    domain: str = Field(..., description="Regulatory domain")
    query: Optional[str] = Field(None, description="Custom extraction query")
    status: JobStatus = Field(..., description="Current job status")
    current_step: PipelineStep = Field(..., description="Current pipeline step")
    progress: int = Field(..., description="Progress percentage 0-100")
    steps_completed: list[str] = Field(default_factory=list)
    created_at: str = Field(..., description="Job creation time")
    updated_at: str = Field(..., description="Last update time")
    error: Optional[str] = Field(None, description="Error message if failed")
    results: Optional[dict] = Field(None, description="Results when completed")


class StartPipelineRequest(BaseModel):
    """Request to start pipeline."""

    doc_id: str = Field(..., description="Document ID to process")
    jurisdiction: str = Field("federal", description="Jurisdiction level")
    domain: str = Field("geral", description="Regulatory domain")
    query: Optional[str] = Field(None, description="Custom extraction query")


class PipelineJobList(BaseModel):
    """List of pipeline jobs."""

    items: list[PipelineJob]
    total: int


# In-memory job store
_jobs: dict[str, dict] = {}


def get_step_progress(step: PipelineStep) -> int:
    """Get progress percentage for each step."""
    progress_map = {
        PipelineStep.UPLOAD: 10,
        PipelineStep.INGEST: 30,
        PipelineStep.EXTRACT: 60,
        PipelineStep.VALIDATE: 80,
        PipelineStep.GENERATE: 95,
        PipelineStep.COMPLETE: 100,
    }
    return progress_map.get(step, 0)


async def execute_pipeline(job_id: str):
    """Execute the full pipeline (background task)."""
    job = _jobs.get(job_id)
    if not job:
        return

    try:
        # Step 1: Ingest
        job["status"] = JobStatus.RUNNING
        job["current_step"] = PipelineStep.INGEST
        job["progress"] = get_step_progress(PipelineStep.INGEST)
        job["updated_at"] = datetime.now().isoformat()
        await asyncio.sleep(2)  # Simulate work
        job["steps_completed"].append("ingest")

        # Step 2: Extract
        job["current_step"] = PipelineStep.EXTRACT
        job["progress"] = get_step_progress(PipelineStep.EXTRACT)
        job["updated_at"] = datetime.now().isoformat()
        await asyncio.sleep(3)  # Simulate work
        job["steps_completed"].append("extract")

        # Step 3: Validate
        job["current_step"] = PipelineStep.VALIDATE
        job["progress"] = get_step_progress(PipelineStep.VALIDATE)
        job["updated_at"] = datetime.now().isoformat()
        await asyncio.sleep(1)  # Simulate work
        job["steps_completed"].append("validate")

        # Step 4: Generate
        job["current_step"] = PipelineStep.GENERATE
        job["progress"] = get_step_progress(PipelineStep.GENERATE)
        job["updated_at"] = datetime.now().isoformat()
        await asyncio.sleep(2)  # Simulate work
        job["steps_completed"].append("generate")

        # Complete
        job["current_step"] = PipelineStep.COMPLETE
        job["progress"] = 100
        job["status"] = JobStatus.COMPLETED
        job["updated_at"] = datetime.now().isoformat()
        job["results"] = {
            "obligations_count": 0,
            "user_stories_count": 0,
            "test_cases_count": 0,
            "business_rules_count": 0,
        }

    except Exception as e:
        job["status"] = JobStatus.FAILED
        job["error"] = str(e)
        job["updated_at"] = datetime.now().isoformat()


@router.post("/start", response_model=PipelineJob)
async def start_pipeline(
    request: StartPipelineRequest,
    background_tasks: BackgroundTasks,
):
    """Start a new pipeline execution."""
    # Create job
    job_id = f"JOB-{uuid.uuid4().hex[:8].upper()}"

    job = {
        "job_id": job_id,
        "doc_id": request.doc_id,
        "jurisdiction": request.jurisdiction,
        "domain": request.domain,
        "query": request.query,
        "status": JobStatus.PENDING,
        "current_step": PipelineStep.UPLOAD,
        "progress": 0,
        "steps_completed": [],
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "error": None,
        "results": None,
    }
    _jobs[job_id] = job

    # Start background execution
    background_tasks.add_task(execute_pipeline, job_id)

    return job


@router.get("/jobs", response_model=PipelineJobList)
async def list_jobs(
    status: Optional[str] = None,
    doc_id: Optional[str] = None,
):
    """List all pipeline jobs."""
    jobs = list(_jobs.values())

    if status:
        jobs = [j for j in jobs if j["status"] == status]
    if doc_id:
        jobs = [j for j in jobs if j["doc_id"] == doc_id]

    # Sort by creation time (newest first)
    jobs.sort(key=lambda x: x["created_at"], reverse=True)

    return PipelineJobList(items=jobs, total=len(jobs))


@router.get("/jobs/{job_id}", response_model=PipelineJob)
async def get_job(job_id: str):
    """Get job status by ID."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _jobs[job_id]


@router.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running job."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = _jobs[job_id]
    if job["status"] == JobStatus.RUNNING:
        job["status"] = JobStatus.FAILED
        job["error"] = "Cancelled by user"
        job["updated_at"] = datetime.now().isoformat()

    return {"message": "Job cancelled", "job_id": job_id}


@router.get("/steps")
async def get_pipeline_steps():
    """Get all pipeline steps with descriptions."""
    return {
        "steps": [
            {"id": "upload", "name": "Upload", "description": "Documento recebido"},
            {"id": "ingest", "name": "Ingestao", "description": "Processando PDF e indexando no Qdrant"},
            {"id": "extract", "name": "Extracao", "description": "Extraindo obrigacoes com HyDE + Opus"},
            {"id": "validate", "name": "Validacao", "description": "Validando obrigacoes (L-MARS)"},
            {"id": "generate", "name": "Geracao", "description": "Gerando User Stories, Test Cases, etc."},
            {"id": "complete", "name": "Completo", "description": "Pipeline finalizado"},
        ]
    }

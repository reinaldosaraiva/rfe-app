#!/usr/bin/env python3
"""Unified PDF ingestion for RFE workflow.

Automatically handles:
- Small documents (<500 chunks): Standard batch processing
- Large documents (>=500 chunks): Incremental batch with retry

Usage:
    # Ingest all PDFs in data/pdfs/
    uv run python scripts/ingest_all.py

    # Ingest specific directory
    uv run python scripts/ingest_all.py --dir data/pdfs/federal/

    # Ingest single PDF
    uv run python scripts/ingest_all.py --file data/pdfs/lei-14133.pdf

Workflow integration:
    1. ingest_all.py      → Index documents in Qdrant
    2. extract_with_hyde.py → Extract obligations with RAG
    3. run_full_pipeline.py → Generate all artifacts
"""

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import structlog
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.embedder import Embedder
from src.parsers.legal_chunker import LegalChunker
from src.parsers.pdf_parser import PDFParser

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()

# Thresholds
LARGE_DOC_THRESHOLD = 500  # chunks
SMALL_BATCH_SIZE = 50
LARGE_BATCH_SIZE = 20
BATCH_DELAY = 2  # seconds
MAX_RETRIES = 3


@dataclass
class IngestionResult:
    """Result of PDF ingestion."""
    filename: str
    doc_id: str
    tipo: str
    numero: str
    paginas: int
    total_chunks: int
    stored_chunks: int
    failed_batches: list[int]
    processing_mode: str  # "standard" or "incremental"
    success: bool


def load_progress(progress_file: Path) -> set[int]:
    """Load previously processed batch indices."""
    if progress_file.exists():
        with open(progress_file) as f:
            data = json.load(f)
            return set(data.get("completed_batches", []))
    return set()


def save_progress(progress_file: Path, completed_batches: set[int], total_batches: int):
    """Save progress for resume capability."""
    with open(progress_file, "w") as f:
        json.dump({
            "completed_batches": list(completed_batches),
            "total_batches": total_batches,
        }, f)


def ingest_standard(chunks: list, embedder: Embedder, filename: str) -> tuple[int, list]:
    """Standard batch processing for small documents."""
    console.print(f"  [dim]Mode: Standard (batch size: {SMALL_BATCH_SIZE})[/]")

    batches = [
        chunks[i:i + SMALL_BATCH_SIZE]
        for i in range(0, len(chunks), SMALL_BATCH_SIZE)
    ]

    stored_total = 0
    failed_batches = []

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(f"[cyan]{filename}", total=len(batches))

        for batch_idx, batch in enumerate(batches):
            try:
                stored = embedder.embed_and_store(batch)
                stored_total += stored
            except Exception as e:
                console.print(f"\n  [red]Batch {batch_idx} failed: {e}[/]")
                failed_batches.append(batch_idx)

            progress.update(task, advance=1)

    return stored_total, failed_batches


def ingest_incremental(
    chunks: list,
    embedder: Embedder,
    filename: str,
    progress_file: Path,
) -> tuple[int, list]:
    """Incremental batch processing for large documents."""
    console.print(f"  [dim]Mode: Incremental (batch size: {LARGE_BATCH_SIZE}, delay: {BATCH_DELAY}s)[/]")

    batches = [
        chunks[i:i + LARGE_BATCH_SIZE]
        for i in range(0, len(chunks), LARGE_BATCH_SIZE)
    ]
    total_batches = len(batches)

    # Load progress for resume
    completed_batches = load_progress(progress_file)
    if completed_batches:
        console.print(f"  [yellow]Resuming: {len(completed_batches)}/{total_batches} done[/]")

    stored_total = 0
    failed_batches = []

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("({task.completed}/{task.total})"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(
            f"[cyan]{filename}",
            total=total_batches,
            completed=len(completed_batches),
        )

        for batch_idx, batch in enumerate(batches):
            if batch_idx in completed_batches:
                continue

            # Retry logic
            success = False
            for retry in range(MAX_RETRIES):
                try:
                    stored = embedder.embed_and_store(batch)
                    stored_total += stored
                    success = True
                    break
                except Exception as e:
                    if retry < MAX_RETRIES - 1:
                        time.sleep(5)
                    else:
                        failed_batches.append(batch_idx)

            if success:
                completed_batches.add(batch_idx)
                save_progress(progress_file, completed_batches, total_batches)

            progress.update(task, advance=1)

            # Delay between batches
            if batch_idx < total_batches - 1:
                time.sleep(BATCH_DELAY)

    # Clean up progress file if all successful
    if not failed_batches:
        progress_file.unlink(missing_ok=True)

    return stored_total, failed_batches


def ingest_pdf(pdf_path: Path, embedder: Embedder) -> IngestionResult:
    """Ingest a single PDF with automatic mode selection."""
    parser = PDFParser()
    chunker = LegalChunker()

    console.print(f"\n[bold blue]Processing:[/] {pdf_path.name}")

    # Parse
    document = parser.parse(pdf_path)
    console.print(f"  Tipo: {document.tipo} | Número: {document.numero} | Páginas: {document.paginas}")

    # Chunk
    chunks = chunker.chunk(document)
    total_chunks = len(chunks)
    console.print(f"  Chunks: {total_chunks}")

    # Select processing mode
    if total_chunks >= LARGE_DOC_THRESHOLD:
        progress_file = pdf_path.parent / f".progress_{pdf_path.stem}.json"
        stored, failed = ingest_incremental(chunks, embedder, pdf_path.name, progress_file)
        mode = "incremental"
    else:
        stored, failed = ingest_standard(chunks, embedder, pdf_path.name)
        mode = "standard"

    success = len(failed) == 0
    status = "[green]OK[/]" if success else f"[red]{len(failed)} failed[/]"
    console.print(f"  Stored: {stored}/{total_chunks} {status}")

    return IngestionResult(
        filename=pdf_path.name,
        doc_id=document.doc_id,
        tipo=document.tipo,
        numero=document.numero,
        paginas=document.paginas,
        total_chunks=total_chunks,
        stored_chunks=stored,
        failed_batches=failed,
        processing_mode=mode,
        success=success,
    )


def find_pdfs(base_dir: Path) -> list[Path]:
    """Find all PDFs in directory and subdirectories."""
    return sorted(base_dir.rglob("*.pdf"))


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="RFE - Unified PDF Ingestion")
    parser.add_argument("--dir", type=Path, help="Directory containing PDFs")
    parser.add_argument("--file", type=Path, help="Single PDF file to ingest")
    args = parser.parse_args()

    console.print("\n[bold]RFE - Unified PDF Ingestion[/]")
    console.print("=" * 60)

    # Determine what to process
    data_dir = Path(__file__).parent.parent / "data" / "pdfs"

    if args.file:
        if not args.file.exists():
            console.print(f"[red]File not found: {args.file}[/]")
            return
        pdf_files = [args.file]
    elif args.dir:
        if not args.dir.exists():
            console.print(f"[red]Directory not found: {args.dir}[/]")
            return
        pdf_files = find_pdfs(args.dir)
    else:
        pdf_files = find_pdfs(data_dir)

    if not pdf_files:
        console.print("[yellow]No PDF files found.[/]")
        return

    console.print(f"[bold]Found {len(pdf_files)} PDF(s)[/]")
    console.print(f"[dim]Large doc threshold: {LARGE_DOC_THRESHOLD} chunks[/]")

    # Initialize embedder once
    embedder = Embedder()

    # Process all PDFs
    results: list[IngestionResult] = []

    for pdf_path in pdf_files:
        try:
            result = ingest_pdf(pdf_path, embedder)
            results.append(result)
        except Exception as e:
            console.print(f"[red]Error processing {pdf_path.name}: {e}[/]")

    # Summary table
    console.print("\n" + "=" * 60)
    console.print("[bold]Summary[/]")

    table = Table(title="Ingestion Results")
    table.add_column("Document", style="cyan")
    table.add_column("Tipo")
    table.add_column("Mode")
    table.add_column("Chunks", justify="right")
    table.add_column("Status")

    total_chunks = 0
    total_stored = 0

    for r in results:
        status = "[green]OK[/]" if r.success else f"[red]{len(r.failed_batches)} failed[/]"
        table.add_row(
            r.filename[:40] + "..." if len(r.filename) > 40 else r.filename,
            r.tipo,
            r.processing_mode,
            str(r.total_chunks),
            status,
        )
        total_chunks += r.total_chunks
        total_stored += r.stored_chunks

    console.print(table)
    console.print(f"\n[bold]Total:[/] {total_stored}/{total_chunks} chunks stored")

    # Check for failures
    failed_docs = [r for r in results if not r.success]
    if failed_docs:
        console.print(f"\n[yellow]Warning: {len(failed_docs)} document(s) had failures.[/]")
        console.print("[dim]Run again to retry failed batches.[/]")
    else:
        console.print("\n[bold green]All documents ingested successfully![/]")

    console.print("\n[dim]Next step: uv run python scripts/extract_with_hyde.py[/]")


if __name__ == "__main__":
    main()

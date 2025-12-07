#!/usr/bin/env python3
"""Ingest large PDF documents into Qdrant with batch processing and retry logic.

Handles large documents like Manual TCU (1000+ pages, 8000+ chunks) by:
- Processing in small batches (default: 20 chunks)
- Adding delays between batches to avoid timeout
- Retry logic for failed batches
- Progress tracking and resume capability
"""

import json
import sys
import time
from pathlib import Path

import structlog
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn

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

# Configuration
BATCH_SIZE = 20  # Small batches to avoid timeout
DELAY_BETWEEN_BATCHES = 2  # Seconds
MAX_RETRIES = 3
RETRY_DELAY = 5  # Seconds


def load_progress(progress_file: Path) -> set[int]:
    """Load previously processed batch indices."""
    if progress_file.exists():
        with open(progress_file) as f:
            data = json.load(f)
            return set(data.get("completed_batches", []))
    return set()


def save_progress(progress_file: Path, completed_batches: set[int], total_batches: int):
    """Save progress to file for resume capability."""
    with open(progress_file, "w") as f:
        json.dump({
            "completed_batches": list(completed_batches),
            "total_batches": total_batches,
        }, f)


def ingest_large_pdf(
    pdf_path: Path,
    batch_size: int = BATCH_SIZE,
    delay: float = DELAY_BETWEEN_BATCHES,
    resume: bool = True,
) -> dict:
    """Ingest a large PDF into Qdrant with batch processing."""

    console.print(f"\n[bold blue]Processing:[/] {pdf_path.name}")

    # Parse PDF
    parser = PDFParser()
    chunker = LegalChunker()

    console.print("[dim]Parsing PDF...[/]")
    document = parser.parse(pdf_path)

    console.print(f"  Tipo: {document.tipo}")
    console.print(f"  Número: {document.numero}")
    console.print(f"  Páginas: {document.paginas}")

    # Chunk
    console.print("[dim]Chunking...[/]")
    chunks = chunker.chunk(document)
    total_chunks = len(chunks)
    console.print(f"  Total chunks: {total_chunks}")

    # Calculate batches
    batches = [
        chunks[i:i + batch_size]
        for i in range(0, total_chunks, batch_size)
    ]
    total_batches = len(batches)
    console.print(f"  Total batches: {total_batches} (size: {batch_size})")

    # Progress file for resume
    progress_file = pdf_path.parent / f".progress_{pdf_path.stem}.json"
    completed_batches = load_progress(progress_file) if resume else set()

    if completed_batches:
        console.print(f"  [yellow]Resuming: {len(completed_batches)}/{total_batches} batches already done[/]")

    # Initialize embedder
    embedder = Embedder()

    # Process batches with progress bar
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
            f"[cyan]Embedding {pdf_path.stem}",
            total=total_batches,
            completed=len(completed_batches),
        )

        for batch_idx, batch_chunks in enumerate(batches):
            # Skip already completed batches
            if batch_idx in completed_batches:
                continue

            # Try to process batch with retries
            success = False
            for retry in range(MAX_RETRIES):
                try:
                    stored = embedder.embed_and_store(batch_chunks)
                    stored_total += stored
                    success = True
                    break
                except Exception as e:
                    if retry < MAX_RETRIES - 1:
                        console.print(f"\n[yellow]Batch {batch_idx} failed, retry {retry + 1}/{MAX_RETRIES}[/]")
                        time.sleep(RETRY_DELAY)
                    else:
                        console.print(f"\n[red]Batch {batch_idx} failed after {MAX_RETRIES} retries: {e}[/]")
                        failed_batches.append(batch_idx)

            if success:
                completed_batches.add(batch_idx)
                save_progress(progress_file, completed_batches, total_batches)

            progress.update(task, advance=1)

            # Delay between batches
            if batch_idx < total_batches - 1:
                time.sleep(delay)

    # Final report
    console.print(f"\n[bold green]Completed![/]")
    console.print(f"  Stored: {stored_total} chunks")
    console.print(f"  Failed batches: {len(failed_batches)}")

    if not failed_batches:
        # Clean up progress file
        progress_file.unlink(missing_ok=True)

    return {
        "doc_id": document.doc_id,
        "tipo": document.tipo,
        "numero": document.numero,
        "total_chunks": total_chunks,
        "stored_chunks": stored_total,
        "failed_batches": failed_batches,
    }


def main():
    """Main entry point."""
    console.print("\n[bold]RFE - Large PDF Ingestion (Batch Mode)[/]")
    console.print("=" * 60)

    # Default: Manual TCU
    pdf_path = Path(__file__).parent.parent / "data" / "pdfs" / "federal" / "manual-tcu-licitacoes-contratos-5ed-2024.pdf"

    # Allow command line override
    if len(sys.argv) > 1:
        pdf_path = Path(sys.argv[1])

    if not pdf_path.exists():
        console.print(f"[red]File not found: {pdf_path}[/]")
        return

    console.print(f"[bold]PDF:[/] {pdf_path}")
    console.print(f"[bold]Batch size:[/] {BATCH_SIZE}")
    console.print(f"[bold]Delay:[/] {DELAY_BETWEEN_BATCHES}s")

    result = ingest_large_pdf(pdf_path)

    # Summary
    console.print("\n" + "=" * 60)
    console.print("[bold]Summary[/]")
    console.print(f"  Document: {result['tipo']} {result['numero']}")
    console.print(f"  Total chunks: {result['total_chunks']}")
    console.print(f"  Stored: {result['stored_chunks']}")

    if result['failed_batches']:
        console.print(f"  [red]Failed batches: {result['failed_batches']}[/]")
        console.print("  [yellow]Run again to retry failed batches[/]")
    else:
        console.print("  [green]All batches successful![/]")


if __name__ == "__main__":
    main()

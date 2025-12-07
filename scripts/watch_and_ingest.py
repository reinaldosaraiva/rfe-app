#!/usr/bin/env python3
"""Auto-ingest PDFs when added to data/pdfs/ directory.

Uses watchdog to monitor filesystem and automatically triggers ingestion.

Usage:
    # Start watcher (runs continuously)
    uv run python scripts/watch_and_ingest.py

    # Or run as background service
    nohup uv run python scripts/watch_and_ingest.py &

Features:
    - Auto-detects new PDFs in data/pdfs/ and subdirectories
    - Auto-selects batch size based on document size
    - Resume capability for interrupted ingestions
    - Debounce to avoid duplicate processing
"""

import sys
import time
from pathlib import Path
from datetime import datetime
from threading import Timer

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent
from rich.console import Console

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.ingest_all import ingest_pdf, LARGE_DOC_THRESHOLD
from src.agents.embedder import Embedder

console = Console()

# Configuration
WATCH_DIR = Path(__file__).parent.parent / "data" / "pdfs"
DEBOUNCE_SECONDS = 5  # Wait before processing (for large file copies)
PROCESSED_FILE = WATCH_DIR / ".processed_files.txt"


def load_processed_files() -> set[str]:
    """Load list of already processed files."""
    if PROCESSED_FILE.exists():
        return set(PROCESSED_FILE.read_text().strip().split("\n"))
    return set()


def save_processed_file(filepath: str):
    """Mark file as processed."""
    with open(PROCESSED_FILE, "a") as f:
        f.write(f"{filepath}\n")


class PDFHandler(FileSystemEventHandler):
    """Handle new PDF files."""

    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.pending_files: dict[str, Timer] = {}
        self.processed = load_processed_files()

    def on_created(self, event: FileCreatedEvent):
        """Called when a file is created."""
        if event.is_directory:
            return

        filepath = Path(event.src_path)

        # Only process PDFs
        if filepath.suffix.lower() != ".pdf":
            return

        # Skip if already processed
        if str(filepath) in self.processed:
            console.print(f"[dim]Skipping (already processed): {filepath.name}[/]")
            return

        # Debounce - wait for file to finish copying
        if str(filepath) in self.pending_files:
            self.pending_files[str(filepath)].cancel()

        console.print(f"\n[yellow]New PDF detected:[/] {filepath.name}")
        console.print(f"[dim]Waiting {DEBOUNCE_SECONDS}s for file to finish copying...[/]")

        timer = Timer(DEBOUNCE_SECONDS, self.process_file, [filepath])
        self.pending_files[str(filepath)] = timer
        timer.start()

    def process_file(self, filepath: Path):
        """Process a PDF file."""
        try:
            console.print(f"\n[bold blue]Auto-ingesting:[/] {filepath.name}")
            console.print(f"[dim]Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/]")

            # Check file size
            size_mb = filepath.stat().st_size / (1024 * 1024)
            console.print(f"[dim]Size: {size_mb:.1f} MB[/]")

            # Ingest
            result = ingest_pdf(filepath, self.embedder)

            # Mark as processed
            if result.success:
                save_processed_file(str(filepath))
                self.processed.add(str(filepath))
                console.print(f"[bold green]Success![/] {result.stored_chunks} chunks stored")
            else:
                console.print(f"[red]Failed batches: {result.failed_batches}[/]")
                console.print("[yellow]Will retry on next restart[/]")

        except Exception as e:
            console.print(f"[red]Error: {e}[/]")

        finally:
            # Clean up pending
            if str(filepath) in self.pending_files:
                del self.pending_files[str(filepath)]


def main():
    """Start the file watcher."""
    console.print("\n[bold]RFE - Auto PDF Ingestion Watcher[/]")
    console.print("=" * 60)
    console.print(f"[bold]Watching:[/] {WATCH_DIR}")
    console.print(f"[bold]Large threshold:[/] {LARGE_DOC_THRESHOLD} chunks")
    console.print(f"[bold]Debounce:[/] {DEBOUNCE_SECONDS}s")
    console.print("\n[dim]Press Ctrl+C to stop[/]\n")

    # Initialize embedder once
    console.print("[dim]Initializing embedder...[/]")
    embedder = Embedder()
    console.print("[green]Embedder ready[/]\n")

    # Create handler and observer
    handler = PDFHandler(embedder)
    observer = Observer()
    observer.schedule(handler, str(WATCH_DIR), recursive=True)

    # Start watching
    observer.start()
    console.print(f"[bold green]Watching for new PDFs...[/]\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping watcher...[/]")
        observer.stop()

    observer.join()
    console.print("[green]Watcher stopped[/]")


if __name__ == "__main__":
    main()

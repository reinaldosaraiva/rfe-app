#!/usr/bin/env python3
"""Ingest PDF documents into Qdrant."""

import sys
from pathlib import Path

import httpx
import structlog
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.embedder import Embedder
from src.parsers.legal_chunker import LegalChunker
from src.parsers.pdf_parser import PDFParser
from src.storage.qdrant_store import QdrantStore

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()


def download_pdf(url: str, output_dir: Path) -> Path:
    """Download PDF from URL."""
    filename = url.split("/")[-1]
    output_path = output_dir / filename

    if output_path.exists():
        console.print(f"[yellow]Already exists:[/] {filename}")
        return output_path

    console.print(f"[blue]Downloading:[/] {filename}")

    with httpx.Client(follow_redirects=True, timeout=60) as client:
        response = client.get(url)
        response.raise_for_status()
        output_path.write_bytes(response.content)

    console.print(f"[green]Downloaded:[/] {filename} ({len(response.content) / 1024:.1f} KB)")
    return output_path


def ingest_pdf(pdf_path: Path) -> dict:
    """Ingest a single PDF into Qdrant."""
    parser = PDFParser()
    chunker = LegalChunker()
    embedder = Embedder()

    # Parse
    console.print(f"\n[bold blue]Parsing:[/] {pdf_path.name}")
    document = parser.parse(pdf_path)

    console.print(f"  Tipo: {document.tipo}")
    console.print(f"  Número: {document.numero}")
    console.print(f"  Data: {document.data}")
    console.print(f"  Páginas: {document.paginas}")

    # Chunk
    console.print(f"\n[bold blue]Chunking...[/]")
    chunks = chunker.chunk(document)
    console.print(f"  Chunks: {len(chunks)}")

    # Embed and store
    console.print(f"\n[bold blue]Embedding and storing...[/]")
    stored = embedder.embed_and_store(chunks)
    console.print(f"  [green]Stored: {stored} chunks[/]")

    return {
        "doc_id": document.doc_id,
        "tipo": document.tipo,
        "numero": document.numero,
        "chunks": len(chunks),
        "stored": stored,
    }


def main():
    """Main entry point."""
    console.print("\n[bold]RFE - Regulatory Feature Extractor[/]")
    console.print("=" * 50)

    # PDFs da CGE-PI
    urls = [
        # Leis
        "https://portal.pi.gov.br/cge/download/155/licitacoes-e-contratos-administrativos/5349/lei-14133_nova-lei-de-licitacoes.pdf",
        # Decretos
        "https://portal.pi.gov.br/cge/download/155/licitacoes-e-contratos-administrativos/10903/decreto-n-23752_2025-ordens-de-servico-doepi_81_2025.pdf",
        "https://portal.pi.gov.br/cge/download/155/licitacoes-e-contratos-administrativos/7877/dec-22-737-de-2024-reajuste-precos-contratos-adm.pdf",
        # Instruções Normativas
        "https://portal.pi.gov.br/cge/download/122/instrucoes-normativas/10138/instrucao-normativa-02_2025-doepi_95_2025.pdf",
        # Portarias
        "https://portal.pi.gov.br/cge/download/338/2023/8530/portaria-24_2023-e-anexo-i-avaliacao-dos-contratos-de-gestao.pdf",
        # Pareceres
        "https://portal.pi.gov.br/cge/download/144/bens-e-servicos/10924/parecer-referencial-cge-no-21-2025-sei-no-0021449924.pdf",
    ]

    # Create data directory
    data_dir = Path(__file__).parent.parent / "data" / "pdfs"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Download PDFs
    console.print("\n[bold]1. Downloading PDFs[/]")
    pdf_paths = []
    for url in urls:
        try:
            path = download_pdf(url, data_dir)
            pdf_paths.append(path)
        except Exception as e:
            console.print(f"[red]Error downloading {url}: {e}[/]")

    # Ingest PDFs
    console.print("\n[bold]2. Ingesting Documents[/]")
    results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for pdf_path in pdf_paths:
            task = progress.add_task(f"Processing {pdf_path.name}...", total=None)
            try:
                result = ingest_pdf(pdf_path)
                results.append(result)
            except Exception as e:
                console.print(f"[red]Error processing {pdf_path.name}: {e}[/]")
            finally:
                progress.remove_task(task)

    # Summary
    console.print("\n[bold]3. Summary[/]")
    table = Table(title="Ingested Documents")
    table.add_column("Doc ID", style="cyan")
    table.add_column("Tipo", style="green")
    table.add_column("Número")
    table.add_column("Chunks", justify="right")

    total_chunks = 0
    for r in results:
        table.add_row(r["doc_id"], r["tipo"], r["numero"], str(r["chunks"]))
        total_chunks += r["chunks"]

    console.print(table)
    console.print(f"\n[bold green]Total: {len(results)} documents, {total_chunks} chunks[/]")

    # Test search
    console.print("\n[bold]4. Testing Search[/]")
    embedder = Embedder()

    queries = [
        "prazo para pagamento de contratos",
        "reajuste de preços",
        "fiscal de contrato",
        "locação de imóveis",
    ]

    for query in queries:
        console.print(f"\n[yellow]Query:[/] {query}")
        results = embedder.search(query, limit=3)
        for i, r in enumerate(results, 1):
            console.print(f"  [{i}] Score: {r['score']:.3f} | {r['doc_tipo']} {r['doc_numero']}")
            console.print(f"      {r['texto'][:100]}...")


if __name__ == "__main__":
    main()

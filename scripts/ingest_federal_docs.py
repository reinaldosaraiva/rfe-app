#!/usr/bin/env python3
"""Ingest Federal regulatory documents into Qdrant.

Documents included:
- Manual TCU Licitações e Contratos 5ª Edição (2024)
- Decreto 11.462/2023 (Sistema de Registro de Preços)
"""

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

# Federal documents to download
FEDERAL_DOCS = [
    {
        "name": "Manual TCU Licitações e Contratos 5ª Ed. 2024",
        "url": "https://licitacoesecontratos.tcu.gov.br/wp-content/uploads/sites/11/2024/09/Licitacoes-e-Contratos-Orientacoes-e-Jurisprudencia-do-TCU-5a-Edicao-29-08-2024.pdf",
        "filename": "manual-tcu-licitacoes-contratos-5ed-2024.pdf",
        "tipo": "MANUAL",
        "orgao": "TCU",
    },
    {
        "name": "Decreto 11.462/2023 - SRP (Apresentação)",
        "url": "https://www.gov.br/compras/pt-br/acesso-a-informacao/cursos-e-capacitacoes/materiais-de-apoio/2023-04-decretor-srp/apresentacao_-_decreto_srp_v6_14-04-23.pdf",
        "filename": "decreto-11462-2023-srp-apresentacao.pdf",
        "tipo": "DECRETO",
        "orgao": "MGI",
    },
]


def download_pdf(url: str, output_path: Path, name: str) -> bool:
    """Download PDF from URL."""
    if output_path.exists():
        console.print(f"[yellow]Already exists:[/] {name}")
        return True

    console.print(f"[blue]Downloading:[/] {name}")

    try:
        with httpx.Client(follow_redirects=True, timeout=120) as client:
            response = client.get(url)
            response.raise_for_status()
            output_path.write_bytes(response.content)

        console.print(f"[green]Downloaded:[/] {name} ({len(response.content) / 1024:.1f} KB)")
        return True
    except Exception as e:
        console.print(f"[red]Error downloading {name}: {e}[/]")
        return False


def ingest_pdf(pdf_path: Path, doc_info: dict) -> dict:
    """Ingest a single PDF into Qdrant."""
    parser = PDFParser()
    chunker = LegalChunker()
    embedder = Embedder()

    # Parse
    console.print(f"\n[bold blue]Parsing:[/] {doc_info['name']}")
    document = parser.parse(pdf_path)

    # Override metadata with doc_info
    document.tipo = doc_info.get("tipo", document.tipo)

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
        "name": doc_info["name"],
        "tipo": document.tipo,
        "numero": document.numero,
        "orgao": doc_info.get("orgao", ""),
        "chunks": len(chunks),
        "stored": stored,
    }


def main():
    """Main entry point."""
    console.print("\n[bold]RFE - Federal Regulatory Documents Ingestion[/]")
    console.print("=" * 60)

    # Create data directory
    data_dir = Path(__file__).parent.parent / "data" / "pdfs" / "federal"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Download PDFs
    console.print("\n[bold]1. Downloading Federal Documents[/]")
    pdf_paths = []
    for doc in FEDERAL_DOCS:
        output_path = data_dir / doc["filename"]
        if download_pdf(doc["url"], output_path, doc["name"]):
            pdf_paths.append((output_path, doc))

    if not pdf_paths:
        console.print("[red]No documents downloaded. Exiting.[/]")
        return

    # Ingest PDFs
    console.print("\n[bold]2. Ingesting Documents into Qdrant[/]")
    results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for pdf_path, doc_info in pdf_paths:
            task = progress.add_task(f"Processing {doc_info['name']}...", total=None)
            try:
                result = ingest_pdf(pdf_path, doc_info)
                results.append(result)
            except Exception as e:
                console.print(f"[red]Error processing {doc_info['name']}: {e}[/]")
                import traceback
                traceback.print_exc()
            finally:
                progress.remove_task(task)

    # Summary
    console.print("\n[bold]3. Summary[/]")
    table = Table(title="Ingested Federal Documents")
    table.add_column("Document", style="cyan")
    table.add_column("Tipo", style="green")
    table.add_column("Órgão")
    table.add_column("Chunks", justify="right")

    total_chunks = 0
    for r in results:
        table.add_row(r["name"], r["tipo"], r["orgao"], str(r["chunks"]))
        total_chunks += r["chunks"]

    console.print(table)
    console.print(f"\n[bold green]Total: {len(results)} documents, {total_chunks} chunks[/]")

    # Test search
    console.print("\n[bold]4. Testing Search[/]")
    embedder = Embedder()

    queries = [
        "sistema de registro de preços",
        "ata de registro de preços",
        "adesão carona",
        "órgão gerenciador",
    ]

    for query in queries:
        console.print(f"\n[yellow]Query:[/] {query}")
        results = embedder.search(query, limit=3)
        for i, r in enumerate(results, 1):
            console.print(f"  [{i}] Score: {r['score']:.3f} | {r['doc_tipo']} {r.get('doc_numero', 'N/A')}")
            console.print(f"      {r['texto'][:100]}...")


if __name__ == "__main__":
    main()

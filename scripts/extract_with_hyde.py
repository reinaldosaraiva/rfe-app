#!/usr/bin/env python3
"""Extract with HyDE (Hypothetical Document Embeddings) enabled.

HyDE generates a hypothetical document that would answer the query,
then uses that document for semantic search instead of the short query.
This bridges the semantic gap between queries and documents.

Usage:
    # Default (federal + geral)
    uv run python scripts/extract_with_hyde.py

    # Specific domain
    uv run python scripts/extract_with_hyde.py --domain licitacoes
    uv run python scripts/extract_with_hyde.py --domain tributario

    # Specific jurisdiction (federal/estadual/municipal)
    uv run python scripts/extract_with_hyde.py --jurisdiction estadual
    uv run python scripts/extract_with_hyde.py --jurisdiction municipal --domain tributario

    # Custom query
    uv run python scripts/extract_with_hyde.py --domain trabalhista --query "férias"

    # List available options
    uv run python scripts/extract_with_hyde.py --list-domains
    uv run python scripts/extract_with_hyde.py --list-jurisdictions

Available jurisdictions:
    federal   - Legislação da União (aplica-se a todo território nacional)
    estadual  - Legislação do Estado (aplica-se ao território do estado)
    municipal - Legislação do Município (aplica-se ao território municipal)

Available domains:
    licitacoes    - Licitações e Contratos Administrativos
    tributario    - Direito Tributário
    trabalhista   - Direito do Trabalho
    ambiental     - Direito Ambiental
    saude         - Regulação Sanitária
    financeiro    - Regulação Financeira
    previdenciario- Direito Previdenciário
    educacao      - Direito Educacional
    urbanistico   - Direito Urbanístico
    geral         - Regulação Geral (default)
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

import structlog
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.optimized_legal_agent import OptimizedLegalAgent, OptimizationConfig

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()

# Default queries per domain
DEFAULT_QUERIES = {
    "licitacoes": "fiscal de contrato",
    "tributario": "obrigações fiscais",
    "trabalhista": "direitos trabalhistas",
    "ambiental": "licenciamento ambiental",
    "saude": "vigilância sanitária",
    "financeiro": "controles financeiros",
    "previdenciario": "aposentadoria e benefícios",
    "educacao": "matrículas e frequência",
    "urbanistico": "licenciamento de obras",
    "geral": "obrigações e requisitos",
}

# Available jurisdictions
JURISDICTIONS = ["federal", "estadual", "municipal"]


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Extract obligations from regulatory documents using HyDE",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--domain", "-d",
        choices=list(DEFAULT_QUERIES.keys()),
        default="geral",
        help="Regulatory domain for extraction (default: geral)",
    )
    parser.add_argument(
        "--jurisdiction", "-j",
        choices=JURISDICTIONS,
        default="federal",
        help="Jurisdiction level: federal, estadual, municipal (default: federal)",
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Custom search query (overrides domain default)",
    )
    parser.add_argument(
        "--provider", "-p",
        choices=["claude_code", "ollama", "anthropic"],
        default="claude_code",
        help="LLM provider (default: claude_code)",
    )
    parser.add_argument(
        "--list-domains",
        action="store_true",
        help="List available domains and exit",
    )
    parser.add_argument(
        "--list-jurisdictions",
        action="store_true",
        help="List available jurisdictions and exit",
    )
    return parser.parse_args()


async def main():
    """Main entry point."""
    args = parse_args()

    # Import agent class
    from src.agents.optimized_legal_agent import OptimizedLegalAgent as OLA

    # List domains and exit
    if args.list_domains:
        console.print("\n[bold]Available Domains:[/]\n")
        for domain, config in OLA.DEFAULT_DOMAINS.items():
            console.print(f"  [cyan]{domain:15}[/] - {config['domain']}")
            console.print(f"                  Doc type: {config['doc_type']}")
            console.print(f"                  Target: {config['target_system']}\n")
        return

    # List jurisdictions and exit
    if args.list_jurisdictions:
        console.print("\n[bold]Available Jurisdictions:[/]\n")
        for jur, config in OLA.JURISDICTIONS.items():
            console.print(f"  [cyan]{jur:10}[/] - {config['name']}")
            console.print(f"             {config['description']}")
            console.print(f"             Doc types: {config['doc_types']}")
            console.print(f"             Examples: {config['examples']}\n")
        return

    console.print(Panel.fit(
        "[bold green]RFE - HyDE EXTRACTION[/]\n"
        "Hypothetical Document Embeddings + Full Optimizations",
        border_style="green",
    ))

    domain = args.domain
    jurisdiction = args.jurisdiction
    topic = args.query or DEFAULT_QUERIES.get(domain, "obrigações e requisitos")
    results = {}

    # Configuration: Full optimizations + HyDE
    config_hyde = OptimizationConfig(
        use_hybrid=True,
        bm25_weight=0.3,
        semantic_weight=0.7,
        use_reranker=True,
        use_light_reranker=False,  # Cross-encoder
        reranker_model="BAAI/bge-reranker-v2-m3",
        use_hyde=True,  # ENABLED
        hyde_n_docs=1,
        initial_top_k=100,
        final_top_k=75,
        interleaved_context=True,
    )

    # Get configs for display
    domain_config = OLA.DEFAULT_DOMAINS.get(domain, OLA.DEFAULT_DOMAINS["geral"])
    jurisdiction_config = OLA.JURISDICTIONS.get(jurisdiction, OLA.JURISDICTIONS["federal"])

    console.print("\n" + "=" * 60)
    console.print(f"[green]{args.provider.upper()} + HyDE + Full Optimizations[/]")
    console.print("=" * 60)

    console.print(f"\n[bold]Jurisdiction:[/] {jurisdiction_config['name']} - {jurisdiction_config['description']}")
    console.print(f"[bold]Domain:[/] {domain_config['domain']}")
    console.print(f"[bold]Doc Type:[/] {domain_config['doc_type']}")
    console.print(f"[bold]Target:[/] {domain_config['target_system']}")
    console.print(f"\n[bold]Query:[/] {topic}")
    console.print("[bold]Optimizations:[/]")
    console.print(f"  - HyDE: [green]ENABLED[/]")
    console.print(f"  - Hybrid Search: {config_hyde.use_hybrid}")
    console.print(f"  - Cross-Encoder Reranker: {not config_hyde.use_light_reranker}")
    console.print(f"  - Limits: {config_hyde.initial_top_k}→{config_hyde.final_top_k}")

    agent = OptimizedLegalAgent(
        provider=args.provider,
        model="opus" if args.provider == "claude_code" else None,
        config=config_hyde,
        domain=domain,
        jurisdiction=jurisdiction,
    )

    try:
        obrigacoes = await agent.analyze(
            query=topic,
            limit=config_hyde.initial_top_k,
        )
        result_key = f"{jurisdiction}_{domain}_hyde"
        results[result_key] = obrigacoes
        console.print(f"\n[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        import traceback
        traceback.print_exc()
        results[f"{jurisdiction}_{domain}_hyde"] = []

    # Save results
    data_dir = Path(__file__).parent.parent / "data"

    for name, obrigacoes in results.items():
        if obrigacoes:
            output_path = data_dir / f"obligations_{name}.json"
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(
                    [obr.to_dict() for obr in obrigacoes],
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
            console.print(f"[dim]Saved: {output_path}[/]")

    # Show extraction summary
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]EXTRACTION SUMMARY[/]")
    console.print("=" * 60)

    table = Table(title=f"Results for domain: {domain}", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    total_obrigacoes = sum(len(o) for o in results.values())
    table.add_row("Total Obligations", str(total_obrigacoes))
    table.add_row("Domain", domain_config["domain"])
    table.add_row("Query", topic)
    table.add_row("Provider", args.provider)

    # Count by type
    if total_obrigacoes > 0:
        tipo_counts = {}
        for obrigacoes_list in results.values():
            for obr in obrigacoes_list:
                tipo = obr.tipo
                tipo_counts[tipo] = tipo_counts.get(tipo, 0) + 1

        for tipo, count in sorted(tipo_counts.items(), key=lambda x: -x[1]):
            table.add_row(f"  - {tipo}", str(count))

    console.print(table)

    # Show output files
    console.print("\n[bold]Output files:[/]")
    for name in results.keys():
        filepath = data_dir / f"obligations_{name}.json"
        if filepath.exists():
            console.print(f"  - {filepath}")


if __name__ == "__main__":
    asyncio.run(main())

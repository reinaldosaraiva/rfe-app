#!/usr/bin/env python3
"""Extract obligations with expanded context window.

Tests both Ollama and Claude Opus with limit=50 chunks (3x more context).
"""

import asyncio
import json
import sys
from pathlib import Path

import structlog
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.legal_agent import LegalAgent

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()

# Expanded context settings
EXPANDED_LIMIT = 50  # 3x more than default (15)


async def extract_with_provider(provider: str, model: str, topic: str, limit: int) -> list:
    """Extract obligations with specified provider and limit."""
    console.print(f"\n[bold]Provider:[/] {provider} ({model})")
    console.print(f"[bold]Context:[/] {limit} chunks per document")

    agent = LegalAgent(provider=provider, model=model)

    # Override the analyze method's limit
    obrigacoes = await agent.analyze(query=topic, limit=limit)

    return obrigacoes


async def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold]RFE - FULL CONTEXT EXTRACTION[/]\n"
        "Testing with expanded context window (50 chunks vs 15)",
        border_style="green",
    ))

    topic = "fiscal de contrato"
    results = {}

    # Test 1: Ollama with expanded context
    console.print("\n" + "=" * 60)
    console.print("[yellow]TEST 1: Ollama ministral-3:14b (limit=50)[/]")
    console.print("=" * 60)

    try:
        obrigacoes = await extract_with_provider(
            provider="ollama",
            model="ministral-3:14b",
            topic=topic,
            limit=EXPANDED_LIMIT,
        )
        results["ollama_full"] = obrigacoes
        console.print(f"[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        results["ollama_full"] = []

    # Test 2: Claude Opus with expanded context
    console.print("\n" + "=" * 60)
    console.print("[magenta]TEST 2: Claude Opus (limit=50)[/]")
    console.print("=" * 60)

    try:
        obrigacoes = await extract_with_provider(
            provider="claude_code",
            model="opus",
            topic=topic,
            limit=EXPANDED_LIMIT,
        )
        results["opus_full"] = obrigacoes
        console.print(f"[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        import traceback
        traceback.print_exc()
        results["opus_full"] = []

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

    # Summary table
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]SUMMARY: Full Context Results[/]")
    console.print("=" * 60)

    table = Table(title="Extraction Results (limit=50)", show_header=True)
    table.add_column("Provider", style="cyan")
    table.add_column("Total", justify="right")
    table.add_column("CRITICAL", justify="right", style="red")
    table.add_column("HIGH", justify="right", style="yellow")
    table.add_column("MEDIUM", justify="right", style="blue")

    for name, obrigacoes in results.items():
        if obrigacoes:
            by_priority = {}
            for obr in obrigacoes:
                p = obr.prioridade
                by_priority[p] = by_priority.get(p, 0) + 1

            table.add_row(
                name,
                str(len(obrigacoes)),
                str(by_priority.get("CRITICAL", 0)),
                str(by_priority.get("HIGH", 0)),
                str(by_priority.get("MEDIUM", 0)),
            )

    console.print(table)


if __name__ == "__main__":
    asyncio.run(main())

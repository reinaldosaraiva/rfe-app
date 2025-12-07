#!/usr/bin/env python3
"""Extract obligations using Claude Opus via Claude Code CLI.

This script uses your Claude Max subscription via the CLI.
No API key needed - uses your existing authentication.
"""

import asyncio
import json
import sys
from pathlib import Path

import structlog
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.legal_agent import LegalAgent

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()


async def extract_by_topic(agent: LegalAgent, topic: str) -> list:
    """Extract obligations for a specific topic."""
    console.print(f"\n[bold blue]Analyzing topic:[/] {topic}")

    obrigacoes = await agent.analyze_by_topic(topic)

    if not obrigacoes:
        console.print(f"  [yellow]No obligations found for {topic}[/]")
        return []

    # Display results
    table = Table(title=f"Obligations: {topic}", show_lines=True)
    table.add_column("ID", style="cyan", width=20)
    table.add_column("Type", style="green", width=15)
    table.add_column("Description", width=50)
    table.add_column("Reference", width=15)
    table.add_column("Priority", width=10)

    for obr in obrigacoes:
        # Truncate description
        desc = obr.descricao
        if len(desc) > 100:
            desc = desc[:100] + "..."

        table.add_row(
            obr.obrigacao_id,
            obr.tipo,
            desc,
            obr.artigo_referencia,
            obr.prioridade,
        )

    console.print(table)

    return obrigacoes


async def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold]RFE - LEGAL_AGENT (Claude Opus)[/]\n"
        "Extracting obligations using Claude Max subscription",
        border_style="magenta",
    ))

    # Use Claude Code provider (CLI with Max subscription)
    agent = LegalAgent(provider="claude_code", model="opus")
    console.print(f"[magenta]Using Claude Opus via CLI[/]")

    # Topics to analyze (same as Ollama run for comparison)
    topics = [
        "fiscal de contrato",
    ]

    all_obligations = []

    for topic in topics:
        try:
            obrigacoes = await extract_by_topic(agent, topic)
            all_obligations.extend(obrigacoes)
        except Exception as e:
            console.print(f"[red]Error analyzing {topic}: {e}[/]")
            import traceback
            traceback.print_exc()

    # Summary
    console.print("\n" + "=" * 60)
    console.print(f"[bold magenta]Total obligations extracted: {len(all_obligations)}[/]")

    # Group by priority
    by_priority = {}
    for obr in all_obligations:
        p = obr.prioridade
        if p not in by_priority:
            by_priority[p] = []
        by_priority[p].append(obr)

    console.print("\n[bold]By Priority:[/]")
    for priority in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        count = len(by_priority.get(priority, []))
        if count > 0:
            color = {"CRITICAL": "red", "HIGH": "yellow", "MEDIUM": "blue", "LOW": "dim"}.get(priority, "white")
            console.print(f"  [{color}]{priority}:[/] {count}")

    # Save to JSON (different filename for comparison)
    output_path = Path(__file__).parent.parent / "data" / "obligations_claude_opus.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            [obr.to_dict() for obr in all_obligations],
            f,
            indent=2,
            ensure_ascii=False,
        )

    console.print(f"\n[magenta]Saved to:[/] {output_path}")


if __name__ == "__main__":
    asyncio.run(main())

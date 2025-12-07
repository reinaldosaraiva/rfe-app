#!/usr/bin/env python3
"""Extract obligations with optimized retrieval pipeline.

Optimizations:
1. Hybrid Search (BM25 + Semantic) - +15-25% recall
2. Reranking (Light/Cross-Encoder) - +30-48% precision
3. Interleaved Context - +5-10% accuracy

Usage:
    uv run python scripts/extract_optimized.py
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

from src.agents.optimized_legal_agent import OptimizedLegalAgent, OptimizationConfig

structlog.configure(
    processors=[
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

console = Console()


async def run_extraction(
    provider: str,
    model: str,
    config: OptimizationConfig,
    topic: str,
) -> tuple[str, list]:
    """Run extraction with specific configuration."""
    console.print(f"\n[bold]Provider:[/] {provider} ({model})")
    console.print(f"[bold]Config:[/] hybrid={config.use_hybrid}, reranker={config.use_reranker}")

    agent = OptimizedLegalAgent(
        provider=provider,
        model=model,
        config=config,
    )

    obrigacoes = await agent.analyze(
        query=topic,
        limit=config.initial_top_k,
    )

    return f"{provider}_{model}", obrigacoes


async def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold cyan]RFE - OPTIMIZED EXTRACTION[/]\n"
        "Hybrid Search + Reranking + Interleaved Context",
        border_style="cyan",
    ))

    topic = "fiscal de contrato"
    results = {}

    # Configuration: Optimized with light reranker (faster)
    config_optimized = OptimizationConfig(
        use_hybrid=True,
        bm25_weight=0.3,
        semantic_weight=0.7,
        use_reranker=True,
        use_light_reranker=True,  # Use light reranker for speed
        use_hyde=False,  # Disable HyDE for this test
        initial_top_k=100,
        final_top_k=50,
        interleaved_context=True,
    )

    # Test 1: Ollama with optimizations
    console.print("\n" + "=" * 60)
    console.print("[yellow]TEST 1: Ollama + Optimizations (limit=50)[/]")
    console.print("=" * 60)

    try:
        name, obrigacoes = await run_extraction(
            provider="ollama",
            model="ministral-3:14b",
            config=config_optimized,
            topic=topic,
        )
        results["ollama_optimized"] = obrigacoes
        console.print(f"[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        results["ollama_optimized"] = []

    # Test 2: Opus with optimizations
    console.print("\n" + "=" * 60)
    console.print("[magenta]TEST 2: Claude Opus + Optimizations (limit=50)[/]")
    console.print("=" * 60)

    try:
        name, obrigacoes = await run_extraction(
            provider="claude_code",
            model="opus",
            config=config_optimized,
            topic=topic,
        )
        results["opus_optimized"] = obrigacoes
        console.print(f"[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        import traceback
        traceback.print_exc()
        results["opus_optimized"] = []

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
    console.print("[bold cyan]SUMMARY: Optimized Extraction Results[/]")
    console.print("=" * 60)

    table = Table(title="Extraction Results (Optimized)", show_header=True)
    table.add_column("Scenario", style="cyan")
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

    # Compare with previous results
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]COMPARISON: Before vs After Optimization[/]")
    console.print("=" * 60)

    previous_files = {
        "ollama_50": "obligations_ollama_full.json",
        "opus_50": "obligations_opus_full.json",
    }

    comparison_table = Table(title="Before vs After", show_header=True)
    comparison_table.add_column("LLM", style="cyan")
    comparison_table.add_column("Before (50)", justify="right")
    comparison_table.add_column("After (Opt)", justify="right")
    comparison_table.add_column("Delta", justify="right")

    for key, filename in previous_files.items():
        filepath = data_dir / filename
        if filepath.exists():
            with open(filepath) as f:
                prev_count = len(json.load(f))
        else:
            prev_count = 0

        llm = "Ollama" if "ollama" in key else "Opus"
        opt_key = "ollama_optimized" if "ollama" in key else "opus_optimized"
        opt_count = len(results.get(opt_key, []))

        delta = opt_count - prev_count
        delta_str = f"+{delta}" if delta > 0 else str(delta)
        delta_color = "green" if delta > 0 else ("red" if delta < 0 else "white")

        comparison_table.add_row(
            llm,
            str(prev_count),
            str(opt_count),
            f"[{delta_color}]{delta_str}[/]",
        )

    console.print(comparison_table)


if __name__ == "__main__":
    asyncio.run(main())

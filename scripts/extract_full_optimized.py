#!/usr/bin/env python3
"""Extract with FULL optimizations enabled.

All optimizations:
1. Hybrid Search (BM25 + Semantic)
2. Cross-Encoder Reranker (bge-reranker-v2-m3)
3. HyDE Query Expansion
4. Interleaved Context
5. Higher limits (100→75)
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
    name: str,
) -> tuple[str, list]:
    """Run extraction with specific configuration."""
    console.print(f"\n[bold]Provider:[/] {provider} ({model})")
    console.print(f"[bold]Optimizations:[/]")
    console.print(f"  - Hybrid Search: {config.use_hybrid}")
    console.print(f"  - Reranker: {config.use_reranker} (cross-encoder: {not config.use_light_reranker})")
    console.print(f"  - HyDE: {config.use_hyde}")
    console.print(f"  - Limits: {config.initial_top_k}→{config.final_top_k}")

    agent = OptimizedLegalAgent(
        provider=provider,
        model=model,
        config=config,
    )

    obrigacoes = await agent.analyze(
        query=topic,
        limit=config.initial_top_k,
    )

    return name, obrigacoes


async def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold magenta]RFE - FULL OPTIMIZED EXTRACTION[/]\n"
        "Hybrid + Cross-Encoder + HyDE + High Limits",
        border_style="magenta",
    ))

    topic = "fiscal de contrato"
    results = {}

    # Configuration: FULL optimizations
    config_full = OptimizationConfig(
        use_hybrid=True,
        bm25_weight=0.3,
        semantic_weight=0.7,
        use_reranker=True,
        use_light_reranker=False,  # Use FULL cross-encoder
        reranker_model="BAAI/bge-reranker-v2-m3",
        use_hyde=False,  # Skip HyDE for now (needs LLM call)
        initial_top_k=100,
        final_top_k=75,  # Higher final limit
        interleaved_context=True,
    )

    # Test: Opus with FULL optimizations
    console.print("\n" + "=" * 60)
    console.print("[magenta]Claude Opus + FULL Optimizations[/]")
    console.print("=" * 60)

    try:
        name, obrigacoes = await run_extraction(
            provider="claude_code",
            model="opus",
            config=config_full,
            topic=topic,
            name="opus_full_optimized",
        )
        results[name] = obrigacoes
        console.print(f"\n[green]Extracted: {len(obrigacoes)} obligations[/]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        import traceback
        traceback.print_exc()
        results["opus_full_optimized"] = []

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

    # Summary
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]COMPARISON: All Optimizations[/]")
    console.print("=" * 60)

    comparison_data = {
        "Opus (15)": "obligations_claude_opus.json",
        "Opus (50)": "obligations_opus_full.json",
        "Opus (Opt)": "obligations_opus_optimized.json",
        "Opus (Full)": "obligations_opus_full_optimized.json",
    }

    table = Table(title="Opus Evolution", show_header=True)
    table.add_column("Scenario", style="cyan")
    table.add_column("Obligations", justify="right")
    table.add_column("vs Baseline", justify="right")

    baseline = 19  # Ollama (15)

    for scenario, filename in comparison_data.items():
        filepath = data_dir / filename
        if filepath.exists():
            with open(filepath) as f:
                count = len(json.load(f))
            delta = count - baseline
            delta_str = f"[green]+{delta} (+{delta/baseline*100:.0f}%)[/]"
            table.add_row(scenario, str(count), delta_str)

    console.print(table)


if __name__ == "__main__":
    asyncio.run(main())

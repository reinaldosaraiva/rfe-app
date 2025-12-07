#!/usr/bin/env python3
"""Deduplicate extracted obligations using semantic similarity.

Identifies and removes near-duplicate obligations based on embedding similarity.
"""

import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.retrieval.deduplicator import ObligationDeduplicator

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def load_obligations(filename: str) -> list[dict]:
    """Load obligations from JSON file."""
    path = DATA_DIR / filename
    if not path.exists():
        console.print(f"[red]File not found: {path}[/]")
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_obligations(obligations: list[dict], filename: str) -> Path:
    """Save obligations to JSON file."""
    path = DATA_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obligations, f, indent=2, ensure_ascii=False)
    return path


def main():
    """Main deduplication process."""
    console.print(Panel.fit(
        "[bold cyan]RFE - DEDUPLICATION[/]\n"
        "Semantic similarity-based deduplication",
        border_style="cyan",
    ))

    # Files to process
    files = {
        "Opus (HyDE)": "obligations_opus_hyde.json",
        "Opus (Full)": "obligations_opus_full_optimized.json",
        "Opus (Opt)": "obligations_opus_optimized.json",
    }

    # Initialize deduplicator
    deduplicator = ObligationDeduplicator(
        model_name="BAAI/bge-m3",
        similarity_threshold=0.85,  # 85% similarity = duplicate
    )

    results = {}

    for scenario, filename in files.items():
        console.print(f"\n[bold]Processing: {scenario}[/]")

        obligations = load_obligations(filename)
        if not obligations:
            continue

        console.print(f"  Input: {len(obligations)} obligations")

        # Deduplicate
        result = deduplicator.deduplicate(
            obligations,
            keep_strategy="highest_confidence",
        )

        results[scenario] = result

        console.print(f"  [green]Unique: {result.stats['unique']}[/]")
        console.print(f"  [yellow]Duplicates removed: {result.stats['duplicates_removed']}[/]")
        console.print(f"  Reduction: {result.stats['reduction_pct']:.1f}%")

        # Save deduplicated results
        base_name = filename.replace(".json", "")
        output_path = save_obligations(
            result.unique_obligations,
            f"{base_name}_deduplicated.json",
        )
        console.print(f"  [dim]Saved: {output_path}[/]")

        # Save duplicates for review
        if result.duplicates:
            dup_path = save_obligations(
                result.duplicates,
                f"{base_name}_duplicates.json",
            )
            console.print(f"  [dim]Duplicates: {dup_path}[/]")

    # Summary table
    console.print("\n" + "=" * 70)
    console.print("[bold cyan]SUMMARY[/]")
    console.print("=" * 70)

    table = Table(title="Deduplication Results", show_header=True)
    table.add_column("Scenario", style="cyan")
    table.add_column("Total", justify="right")
    table.add_column("Unique", justify="right", style="green")
    table.add_column("Duplicates", justify="right", style="yellow")
    table.add_column("Reduction", justify="right")

    for scenario, result in results.items():
        table.add_row(
            scenario,
            str(result.stats["total"]),
            str(result.stats["unique"]),
            str(result.stats["duplicates_removed"]),
            f"{result.stats['reduction_pct']:.1f}%",
        )

    console.print(table)

    # Show most similar pairs for manual review (HyDE scenario)
    if "Opus (HyDE)" in results:
        console.print("\n" + "=" * 70)
        console.print("[bold cyan]TOP SIMILAR PAIRS (for review)[/]")
        console.print("=" * 70)

        hyde_obligations = load_obligations("obligations_opus_hyde.json")
        top_pairs = deduplicator.find_most_similar(hyde_obligations, top_k=10)

        pair_table = Table(title="Most Similar Pairs", show_header=True)
        pair_table.add_column("#", justify="right")
        pair_table.add_column("Obr A", style="cyan")
        pair_table.add_column("Obr B", style="cyan")
        pair_table.add_column("Similarity", justify="right")

        for i, (idx1, idx2, sim) in enumerate(top_pairs, 1):
            titulo1 = hyde_obligations[idx1].get("titulo", "")[:40]
            titulo2 = hyde_obligations[idx2].get("titulo", "")[:40]
            pair_table.add_row(
                str(i),
                f"{titulo1}...",
                f"{titulo2}...",
                f"{sim:.3f}",
            )

        console.print(pair_table)

    # Save summary report
    report = {
        "scenarios": {
            scenario: {
                "total": result.stats["total"],
                "unique": result.stats["unique"],
                "duplicates_removed": result.stats["duplicates_removed"],
                "reduction_pct": result.stats["reduction_pct"],
                "duplicate_groups": result.stats["duplicate_groups"],
            }
            for scenario, result in results.items()
        },
        "config": {
            "model": "BAAI/bge-m3",
            "similarity_threshold": 0.85,
            "keep_strategy": "highest_confidence",
        },
    }

    report_path = DATA_DIR / "deduplication_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    console.print(f"\n[dim]Report saved: {report_path}[/]")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Compare extraction results between Ollama and Claude Opus."""

import json
from pathlib import Path
from collections import Counter

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

DATA_DIR = Path(__file__).parent.parent / "data"


def load_json(filename: str) -> list[dict]:
    """Load obligations from JSON file."""
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def analyze_obligations(obligations: list[dict], name: str) -> dict:
    """Analyze obligations and return statistics."""
    stats = {
        "name": name,
        "total": len(obligations),
        "by_source": Counter(),
        "by_type": Counter(),
        "by_priority": Counter(),
        "avg_confidence": 0.0,
        "unique_articles": set(),
        "systems": Counter(),
    }

    total_conf = 0.0
    for obr in obligations:
        # Source
        fonte = obr.get("fonte_doc", "unknown")
        if "14.133" in fonte:
            stats["by_source"]["LEI-14.133"] += 1
        elif "8.666" in fonte:
            stats["by_source"]["LEI-8.666"] += 1
        elif "PORTARIA" in fonte.upper():
            stats["by_source"]["PORTARIA-24"] += 1
        else:
            stats["by_source"]["OTHER"] += 1

        # Type
        stats["by_type"][obr.get("tipo", "UNKNOWN")] += 1

        # Priority
        stats["by_priority"][obr.get("prioridade", "UNKNOWN")] += 1

        # Confidence
        total_conf += obr.get("confianca", 0.0)

        # Articles
        art = obr.get("artigo_referencia", "")
        if art:
            stats["unique_articles"].add(art)

        # Systems
        for sys in obr.get("sistemas_afetados", []):
            stats["systems"][sys] += 1

    if obligations:
        stats["avg_confidence"] = total_conf / len(obligations)

    return stats


def print_comparison(ollama_stats: dict, opus_stats: dict):
    """Print detailed comparison."""

    console.print(Panel.fit(
        "[bold]COMPARAÇÃO: Ollama ministral-3:14b vs Claude Opus 4.5[/]",
        border_style="cyan",
    ))

    # Overview table
    table = Table(title="Visão Geral", show_header=True)
    table.add_column("Métrica", style="cyan")
    table.add_column("Ollama", justify="right")
    table.add_column("Opus", justify="right")
    table.add_column("Delta", justify="right")

    delta_total = opus_stats["total"] - ollama_stats["total"]
    delta_pct = (delta_total / ollama_stats["total"] * 100) if ollama_stats["total"] > 0 else 0

    table.add_row(
        "Total Obrigações",
        str(ollama_stats["total"]),
        str(opus_stats["total"]),
        f"[green]+{delta_total} (+{delta_pct:.0f}%)[/]" if delta_total > 0 else str(delta_total),
    )

    table.add_row(
        "Confiança Média",
        f"{ollama_stats['avg_confidence']:.2f}",
        f"{opus_stats['avg_confidence']:.2f}",
        f"{opus_stats['avg_confidence'] - ollama_stats['avg_confidence']:+.2f}",
    )

    table.add_row(
        "Artigos Únicos",
        str(len(ollama_stats["unique_articles"])),
        str(len(opus_stats["unique_articles"])),
        f"+{len(opus_stats['unique_articles']) - len(ollama_stats['unique_articles'])}",
    )

    console.print(table)
    console.print()

    # By Source
    table = Table(title="Por Fonte Legal", show_header=True)
    table.add_column("Fonte", style="cyan")
    table.add_column("Ollama", justify="right")
    table.add_column("Opus", justify="right")
    table.add_column("Delta", justify="right")

    sources = ["LEI-14.133", "LEI-8.666", "PORTARIA-24", "OTHER"]
    for src in sources:
        o_count = ollama_stats["by_source"].get(src, 0)
        c_count = opus_stats["by_source"].get(src, 0)
        delta = c_count - o_count
        delta_str = f"[green]+{delta}[/]" if delta > 0 else str(delta) if delta < 0 else "="
        table.add_row(src, str(o_count), str(c_count), delta_str)

    console.print(table)
    console.print()

    # By Type
    table = Table(title="Por Tipo de Obrigação", show_header=True)
    table.add_column("Tipo", style="cyan")
    table.add_column("Ollama", justify="right")
    table.add_column("Opus", justify="right")
    table.add_column("Delta", justify="right")

    types = ["IMPLEMENTACAO", "PROCEDIMENTO", "VEDACAO", "AUTORIZACAO", "PRAZO"]
    for t in types:
        o_count = ollama_stats["by_type"].get(t, 0)
        c_count = opus_stats["by_type"].get(t, 0)
        delta = c_count - o_count
        delta_str = f"[green]+{delta}[/]" if delta > 0 else str(delta) if delta < 0 else "="
        table.add_row(t, str(o_count), str(c_count), delta_str)

    console.print(table)
    console.print()

    # By Priority
    table = Table(title="Por Prioridade", show_header=True)
    table.add_column("Prioridade", style="cyan")
    table.add_column("Ollama", justify="right")
    table.add_column("Opus", justify="right")
    table.add_column("Delta", justify="right")

    priorities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    for p in priorities:
        o_count = ollama_stats["by_priority"].get(p, 0)
        c_count = opus_stats["by_priority"].get(p, 0)
        delta = c_count - o_count
        color = {"CRITICAL": "red", "HIGH": "yellow", "MEDIUM": "blue", "LOW": "dim"}.get(p, "white")
        delta_str = f"[green]+{delta}[/]" if delta > 0 else f"[red]{delta}[/]" if delta < 0 else "="
        table.add_row(f"[{color}]{p}[/]", str(o_count), str(c_count), delta_str)

    console.print(table)
    console.print()

    # Systems affected
    table = Table(title="Sistemas Afetados (Top 10)", show_header=True)
    table.add_column("Sistema", style="cyan")
    table.add_column("Ollama", justify="right")
    table.add_column("Opus", justify="right")

    all_systems = set(ollama_stats["systems"].keys()) | set(opus_stats["systems"].keys())
    sorted_systems = sorted(all_systems, key=lambda x: opus_stats["systems"].get(x, 0), reverse=True)[:10]

    for sys in sorted_systems:
        table.add_row(
            sys,
            str(ollama_stats["systems"].get(sys, 0)),
            str(opus_stats["systems"].get(sys, 0)),
        )

    console.print(table)


def main():
    """Main comparison function."""
    # Load data
    ollama_data = load_json("obligations_ollama_ministral3.json")
    opus_data = load_json("obligations_claude_opus.json")

    if not ollama_data:
        console.print("[red]Ollama results not found![/]")
        return

    if not opus_data:
        console.print("[red]Opus results not found![/]")
        return

    # Analyze
    ollama_stats = analyze_obligations(ollama_data, "Ollama ministral-3:14b")
    opus_stats = analyze_obligations(opus_data, "Claude Opus 4.5")

    # Print comparison
    print_comparison(ollama_stats, opus_stats)

    # Summary
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]CONCLUSÃO[/]")
    console.print("=" * 60)

    delta = opus_stats["total"] - ollama_stats["total"]
    pct = (delta / ollama_stats["total"] * 100) if ollama_stats["total"] > 0 else 0

    console.print(f"\nClaude Opus extraiu [bold green]+{delta} obrigações[/] ([green]+{pct:.0f}%[/])")
    console.print(f"Confiança média: Ollama {ollama_stats['avg_confidence']:.2f} vs Opus {opus_stats['avg_confidence']:.2f}")

    # Save comparison report
    report = {
        "ollama": {
            "model": "ministral-3:14b",
            "total": ollama_stats["total"],
            "avg_confidence": ollama_stats["avg_confidence"],
            "by_source": dict(ollama_stats["by_source"]),
            "by_type": dict(ollama_stats["by_type"]),
            "by_priority": dict(ollama_stats["by_priority"]),
        },
        "opus": {
            "model": "claude-opus-4.5",
            "total": opus_stats["total"],
            "avg_confidence": opus_stats["avg_confidence"],
            "by_source": dict(opus_stats["by_source"]),
            "by_type": dict(opus_stats["by_type"]),
            "by_priority": dict(opus_stats["by_priority"]),
        },
        "delta": {
            "total": delta,
            "percentage": pct,
        }
    }

    report_path = DATA_DIR / "comparison_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    console.print(f"\n[dim]Report saved to: {report_path}[/]")


if __name__ == "__main__":
    main()

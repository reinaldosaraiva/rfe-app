#!/usr/bin/env python3
"""Final comparison of all extraction scenarios."""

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


def analyze(obligations: list[dict]) -> dict:
    """Analyze obligations."""
    stats = {
        "total": len(obligations),
        "by_source": Counter(),
        "by_type": Counter(),
        "by_priority": Counter(),
        "avg_confidence": 0.0,
    }

    total_conf = 0.0
    for obr in obligations:
        fonte = obr.get("fonte_doc", "")
        if "14.133" in fonte:
            stats["by_source"]["LEI-14.133"] += 1
        elif "8.666" in fonte:
            stats["by_source"]["LEI-8.666"] += 1
        elif "PORTARIA" in fonte.upper():
            stats["by_source"]["PORTARIA"] += 1
        elif "INSTRUCAO" in fonte.upper():
            stats["by_source"]["IN"] += 1
        else:
            stats["by_source"]["OTHER"] += 1

        stats["by_type"][obr.get("tipo", "?")] += 1
        stats["by_priority"][obr.get("prioridade", "?")] += 1
        total_conf += obr.get("confianca", 0.0)

    if obligations:
        stats["avg_confidence"] = total_conf / len(obligations)

    return stats


def main():
    """Main comparison."""
    # Load all 8 scenarios
    scenarios = {
        "Ollama (15)": load_json("obligations_ollama_ministral3.json"),
        "Opus (15)": load_json("obligations_claude_opus.json"),
        "Ollama (50)": load_json("obligations_ollama_full.json"),
        "Opus (50)": load_json("obligations_opus_full.json"),
        "Ollama (Opt)": load_json("obligations_ollama_optimized.json"),
        "Opus (Opt)": load_json("obligations_opus_optimized.json"),
        "Opus (Full)": load_json("obligations_opus_full_optimized.json"),
        "Opus (HyDE)": load_json("obligations_opus_hyde.json"),
    }

    stats = {name: analyze(data) for name, data in scenarios.items()}

    console.print(Panel.fit(
        "[bold cyan]QUADRO COMPARATIVO FINAL[/]\n"
        "6 Cenários: Baseline → Context → Optimized",
        border_style="cyan",
    ))

    # Main comparison table
    table = Table(title="Obrigações Extraídas - Evolução Completa", show_header=True)
    table.add_column("Cenário", style="cyan")
    table.add_column("Total", justify="right", style="bold")
    table.add_column("vs Baseline", justify="right")
    table.add_column("Confiança", justify="right")
    table.add_column("CRITICAL", justify="right", style="red")
    table.add_column("HIGH", justify="right", style="yellow")
    table.add_column("MEDIUM", justify="right", style="blue")

    baseline = stats["Ollama (15)"]["total"]

    for name, s in stats.items():
        if s["total"] == 0:
            continue

        delta = s["total"] - baseline
        delta_pct = (delta / baseline * 100) if baseline > 0 else 0

        if delta > 0:
            delta_str = f"[green]+{delta} (+{delta_pct:.0f}%)[/]"
        elif delta == 0:
            delta_str = "baseline"
        else:
            delta_str = f"[red]{delta} ({delta_pct:.0f}%)[/]"

        table.add_row(
            name,
            str(s["total"]),
            delta_str,
            f"{s['avg_confidence']:.2f}",
            str(s["by_priority"].get("CRITICAL", 0)),
            str(s["by_priority"].get("HIGH", 0)),
            str(s["by_priority"].get("MEDIUM", 0)),
        )

    console.print(table)
    console.print()

    # Evolution analysis
    console.print("=" * 70)
    console.print("[bold cyan]ANÁLISE DE EVOLUÇÃO[/]")
    console.print("=" * 70)

    ollama_15 = stats["Ollama (15)"]["total"]
    opus_15 = stats["Opus (15)"]["total"]
    ollama_50 = stats["Ollama (50)"]["total"]
    opus_50 = stats["Opus (50)"]["total"]
    ollama_opt = stats["Ollama (Opt)"]["total"]
    opus_opt = stats["Opus (Opt)"]["total"]
    opus_full = stats.get("Opus (Full)", {}).get("total", 0)
    opus_hyde = stats.get("Opus (HyDE)", {}).get("total", 0)

    console.print(f"\n[bold]1. Efeito do LLM (15 chunks):[/]")
    console.print(f"   Ollama → Opus: {ollama_15} → {opus_15} ([green]+{opus_15-ollama_15}[/], +{(opus_15-ollama_15)/ollama_15*100:.0f}%)")

    console.print(f"\n[bold]2. Efeito da Janela de Contexto:[/]")
    console.print(f"   Ollama 15→50: {ollama_15} → {ollama_50} ([green]+{ollama_50-ollama_15}[/], +{(ollama_50-ollama_15)/ollama_15*100:.0f}%)")
    console.print(f"   Opus 15→50: {opus_15} → {opus_50} ([green]+{opus_50-opus_15}[/], +{(opus_50-opus_15)/opus_15*100:.0f}%)")

    console.print(f"\n[bold]3. Efeito da Otimização (Hybrid + Light Rerank):[/]")
    console.print(f"   Ollama 50→Opt: {ollama_50} → {ollama_opt} ({ollama_opt-ollama_50:+d})")
    console.print(f"   Opus 50→Opt: {opus_50} → {opus_opt} ([green]+{opus_opt-opus_50}[/], +{(opus_opt-opus_50)/opus_50*100:.1f}%)")

    console.print(f"\n[bold]4. Efeito do Cross-Encoder + Limits Maiores:[/]")
    console.print(f"   Opus Opt→Full: {opus_opt} → {opus_full} ([green]+{opus_full-opus_opt}[/], +{(opus_full-opus_opt)/opus_opt*100:.1f}%)")

    console.print(f"\n[bold]5. Efeito do HyDE (Query Expansion):[/]")
    console.print(f"   Opus Full→HyDE: {opus_full} → {opus_hyde} ([green]+{opus_hyde-opus_full}[/], +{(opus_hyde-opus_full)/opus_full*100:.1f}%)")

    console.print(f"\n[bold]6. Ganho Total (Baseline → Best):[/]")
    console.print(f"   Ollama (15) → Opus (HyDE): {ollama_15} → {opus_hyde}")
    console.print(f"   [magenta]Melhoria: +{opus_hyde-ollama_15} obrigações (+{(opus_hyde-ollama_15)/ollama_15*100:.0f}%)[/]")

    # By source table
    console.print("\n" + "=" * 70)
    table = Table(title="Por Fonte Legal", show_header=True)
    table.add_column("Fonte", style="cyan")
    for name in scenarios.keys():
        if stats[name]["total"] > 0:
            table.add_column(name, justify="right")

    sources = ["LEI-14.133", "LEI-8.666", "PORTARIA", "IN"]
    for src in sources:
        row = [src]
        for name, s in stats.items():
            if s["total"] > 0:
                row.append(str(s["by_source"].get(src, 0)))
        table.add_row(*row)

    console.print(table)

    # Save final report
    report = {
        "scenarios": {
            name: {
                "total": s["total"],
                "avg_confidence": s["avg_confidence"],
                "by_source": dict(s["by_source"]),
                "by_type": dict(s["by_type"]),
                "by_priority": dict(s["by_priority"]),
            }
            for name, s in stats.items()
            if s["total"] > 0
        },
        "evolution": {
            "llm_effect_15": opus_15 - ollama_15,
            "context_effect_ollama": ollama_50 - ollama_15,
            "context_effect_opus": opus_50 - opus_15,
            "optimization_effect_ollama": ollama_opt - ollama_50,
            "optimization_effect_opus": opus_opt - opus_50,
            "cross_encoder_effect": opus_full - opus_opt,
            "hyde_effect": opus_hyde - opus_full,
            "total_improvement": opus_hyde - ollama_15,
            "total_improvement_pct": (opus_hyde - ollama_15) / ollama_15 * 100,
        },
        "best_scenario": {
            "name": "Opus (HyDE)",
            "total": opus_hyde,
            "vs_baseline": f"+{opus_hyde - ollama_15} (+{(opus_hyde - ollama_15) / ollama_15 * 100:.0f}%)",
        },
    }

    report_path = DATA_DIR / "final_comparison_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    console.print(f"\n[dim]Report saved to: {report_path}[/]")


if __name__ == "__main__":
    main()

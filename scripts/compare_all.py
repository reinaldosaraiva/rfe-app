#!/usr/bin/env python3
"""Compare all 4 extraction scenarios."""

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
    # Load all 4 scenarios
    scenarios = {
        "Ollama (15)": load_json("obligations_ollama_ministral3.json"),
        "Opus (15)": load_json("obligations_claude_opus.json"),
        "Ollama (50)": load_json("obligations_ollama_full.json"),
        "Opus (50)": load_json("obligations_opus_full.json"),
    }

    stats = {name: analyze(data) for name, data in scenarios.items()}

    console.print(Panel.fit(
        "[bold cyan]QUADRO COMPARATIVO COMPLETO[/]\n"
        "4 Cenários: LLM × Janela de Contexto",
        border_style="cyan",
    ))

    # Main comparison table
    table = Table(title="Obrigações Extraídas", show_header=True)
    table.add_column("Cenário", style="cyan")
    table.add_column("Total", justify="right", style="bold")
    table.add_column("vs Baseline", justify="right")
    table.add_column("Confiança", justify="right")
    table.add_column("CRITICAL", justify="right", style="red")
    table.add_column("HIGH", justify="right", style="yellow")
    table.add_column("MEDIUM", justify="right", style="blue")

    baseline = stats["Ollama (15)"]["total"]

    for name, s in stats.items():
        delta = s["total"] - baseline
        delta_pct = (delta / baseline * 100) if baseline > 0 else 0
        delta_str = f"+{delta} (+{delta_pct:.0f}%)" if delta > 0 else "baseline"

        table.add_row(
            name,
            str(s["total"]),
            f"[green]{delta_str}[/]" if delta > 0 else delta_str,
            f"{s['avg_confidence']:.2f}",
            str(s["by_priority"].get("CRITICAL", 0)),
            str(s["by_priority"].get("HIGH", 0)),
            str(s["by_priority"].get("MEDIUM", 0)),
        )

    console.print(table)
    console.print()

    # By source table
    table = Table(title="Por Fonte Legal", show_header=True)
    table.add_column("Fonte", style="cyan")
    for name in scenarios.keys():
        table.add_column(name, justify="right")

    sources = ["LEI-14.133", "LEI-8.666", "PORTARIA", "IN"]
    for src in sources:
        row = [src]
        for name, s in stats.items():
            row.append(str(s["by_source"].get(src, 0)))
        table.add_row(*row)

    console.print(table)
    console.print()

    # By type table
    table = Table(title="Por Tipo de Obrigação", show_header=True)
    table.add_column("Tipo", style="cyan")
    for name in scenarios.keys():
        table.add_column(name, justify="right")

    types = ["IMPLEMENTACAO", "PROCEDIMENTO", "VEDACAO", "AUTORIZACAO"]
    for t in types:
        row = [t]
        for name, s in stats.items():
            row.append(str(s["by_type"].get(t, 0)))
        table.add_row(*row)

    console.print(table)

    # Conclusions
    console.print("\n" + "=" * 70)
    console.print("[bold cyan]CONCLUSÕES[/]")
    console.print("=" * 70)

    ollama_15 = stats["Ollama (15)"]["total"]
    opus_15 = stats["Opus (15)"]["total"]
    ollama_50 = stats["Ollama (50)"]["total"]
    opus_50 = stats["Opus (50)"]["total"]

    console.print(f"\n[bold]Efeito do LLM (mesma janela):[/]")
    console.print(f"  • Context 15: Opus detecta [green]+{opus_15-ollama_15}[/] ({(opus_15-ollama_15)/ollama_15*100:.0f}%) mais que Ollama")
    console.print(f"  • Context 50: Opus detecta [green]+{opus_50-ollama_50}[/] ({(opus_50-ollama_50)/ollama_50*100:.0f}%) mais que Ollama")

    console.print(f"\n[bold]Efeito da Janela de Contexto (mesmo LLM):[/]")
    console.print(f"  • Ollama: 50 chunks detecta [green]+{ollama_50-ollama_15}[/] ({(ollama_50-ollama_15)/ollama_15*100:.0f}%) mais que 15 chunks")
    console.print(f"  • Opus: 50 chunks detecta [green]+{opus_50-opus_15}[/] ({(opus_50-opus_15)/opus_15*100:.0f}%) mais que 15 chunks")

    console.print(f"\n[bold]Melhor Cenário:[/]")
    console.print(f"  • [magenta]Opus (50 chunks)[/]: {opus_50} obrigações")
    console.print(f"  • Ganho total vs baseline: [green]+{opus_50-ollama_15}[/] (+{(opus_50-ollama_15)/ollama_15*100:.0f}%)")

    # Save report
    report = {
        "scenarios": {name: dict(s) for name, s in stats.items()},
        "conclusions": {
            "llm_effect_15": opus_15 - ollama_15,
            "llm_effect_50": opus_50 - ollama_50,
            "context_effect_ollama": ollama_50 - ollama_15,
            "context_effect_opus": opus_50 - opus_15,
            "best_scenario": "Opus (50)",
            "best_total": opus_50,
            "total_improvement": opus_50 - ollama_15,
            "total_improvement_pct": (opus_50 - ollama_15) / ollama_15 * 100,
        }
    }

    # Fix Counter serialization
    for name, s in report["scenarios"].items():
        s["by_source"] = dict(s["by_source"])
        s["by_type"] = dict(s["by_type"])
        s["by_priority"] = dict(s["by_priority"])

    report_path = DATA_DIR / "comparison_full_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    console.print(f"\n[dim]Report saved to: {report_path}[/]")


if __name__ == "__main__":
    main()

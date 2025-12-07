#!/usr/bin/env python3
"""Export obligations to CSV format for spreadsheet analysis."""

import csv
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def load_obligations(filename: str) -> list[dict]:
    """Load obligations from JSON file."""
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def export_to_csv(obligations: list[dict], output_path: Path) -> None:
    """Export obligations to CSV."""
    if not obligations:
        return

    # Define columns
    columns = [
        "obrigacao_id",
        "tipo",
        "titulo",
        "descricao",
        "prazo",
        "penalidade",
        "artigo_referencia",
        "sistemas_afetados",
        "prioridade",
        "fonte_doc",
        "confianca",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()

        for obr in obligations:
            # Convert lists to semicolon-separated strings
            row = obr.copy()
            if isinstance(row.get("sistemas_afetados"), list):
                row["sistemas_afetados"] = "; ".join(row["sistemas_afetados"])
            writer.writerow(row)


def main():
    """Main export process."""
    console.print(Panel.fit(
        "[bold cyan]RFE - CSV EXPORT[/]\n"
        "Export obligations to CSV format",
        border_style="cyan",
    ))

    # Files to export
    files = {
        "Opus (HyDE) - Deduplicated": "obligations_opus_hyde_deduplicated.json",
        "Opus (HyDE) - All": "obligations_opus_hyde.json",
        "Opus (Full) - Deduplicated": "obligations_opus_full_optimized_deduplicated.json",
    }

    for scenario, filename in files.items():
        obligations = load_obligations(filename)
        if not obligations:
            console.print(f"[yellow]Skipped: {filename} (not found)[/]")
            continue

        # Generate CSV filename
        csv_filename = filename.replace(".json", ".csv")
        output_path = DATA_DIR / csv_filename

        export_to_csv(obligations, output_path)
        console.print(f"[green]{scenario}[/]: {len(obligations)} obligations")
        console.print(f"  [dim]→ {output_path}[/]")

    # Create consolidated CSV with all unique obligations
    console.print("\n[bold]Creating consolidated export...[/]")

    all_obligations = load_obligations("obligations_opus_hyde_deduplicated.json")
    if all_obligations:
        consolidated_path = DATA_DIR / "obligations_consolidated.csv"
        export_to_csv(all_obligations, consolidated_path)
        console.print(f"[green]Consolidated[/]: {len(all_obligations)} obligations")
        console.print(f"  [dim]→ {consolidated_path}[/]")

    # Create summary CSV
    console.print("\n[bold]Creating summary by type...[/]")

    summary_path = DATA_DIR / "obligations_summary.csv"
    with open(summary_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Obligations", len(all_obligations)])

        # By type
        by_type = {}
        by_priority = {}
        by_source = {}

        for obr in all_obligations:
            tipo = obr.get("tipo", "?")
            by_type[tipo] = by_type.get(tipo, 0) + 1

            prio = obr.get("prioridade", "?")
            by_priority[prio] = by_priority.get(prio, 0) + 1

            fonte = obr.get("fonte_doc", "?")
            by_source[fonte] = by_source.get(fonte, 0) + 1

        writer.writerow([])
        writer.writerow(["By Type", ""])
        for k, v in sorted(by_type.items(), key=lambda x: -x[1]):
            writer.writerow([k, v])

        writer.writerow([])
        writer.writerow(["By Priority", ""])
        for k, v in sorted(by_priority.items(), key=lambda x: -x[1]):
            writer.writerow([k, v])

        writer.writerow([])
        writer.writerow(["By Source", ""])
        for k, v in sorted(by_source.items(), key=lambda x: -x[1]):
            writer.writerow([k, v])

    console.print(f"[green]Summary[/]: {summary_path}")


if __name__ == "__main__":
    main()

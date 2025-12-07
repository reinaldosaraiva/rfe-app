#!/usr/bin/env python3
"""Run full RFE pipeline: Extract → Validate → Analyze → Generate All Artifacts.

Pipeline produces:
- Validation Report (L-MARS)
- Gap Analysis Report
- User Stories V2 (with RF, RNF, CA)
- Business Rules (BR001...)
- Test Cases (TC001...)
- Traceability Matrix
- Data Dictionary
"""

import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.gap_analyzer import GapAnalyzer
from src.agents.story_generator_v2 import StoryGeneratorV2
from src.agents.judge_agent import JudgeAgent
from src.generators import (
    BusinessRulesGenerator,
    TestCasesGenerator,
    TraceabilityMatrixGenerator,
    DataDictionaryGenerator,
)

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def load_obligations(filename: str = "obligations_opus_hyde_deduplicated.json") -> list[dict]:
    """Load obligations from JSON file."""
    path = DATA_DIR / filename
    if not path.exists():
        console.print(f"[red]File not found: {path}[/]")
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(data: dict, filename: str) -> Path:
    """Save data to JSON file."""
    path = DATA_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def save_markdown(content: str, filename: str) -> Path:
    """Save content to Markdown file."""
    path = DATA_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def main():
    """Run full pipeline."""
    console.print(Panel.fit(
        "[bold green]RFE - FULL PIPELINE[/]\n"
        "Extract → Validate → Analyze → Generate Stories",
        border_style="green",
    ))

    # Load obligations
    console.print("\n[bold]Loading obligations...[/]")
    obligations = load_obligations()
    if not obligations:
        console.print("[red]No obligations found. Run extraction first.[/]")
        return

    console.print(f"  Loaded: {len(obligations)} obligations")

    # Step 1: L-MARS Validation
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 1: L-MARS VALIDATION[/]")
    console.print("=" * 60)

    judge = JudgeAgent(strict_mode=False)
    judge_report = judge.validate_all(obligations)

    table = Table(title="Validation Summary", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Total", str(judge_report.total_obligations))
    table.add_row("Valid", f"[green]{judge_report.valid}[/]")
    table.add_row("Needs Review", f"[yellow]{judge_report.needs_review}[/]")
    table.add_row("Invalid", f"[red]{judge_report.invalid}[/]")
    table.add_row("Avg Score", f"{judge_report.avg_score:.2f}")

    console.print(table)

    # Show score breakdown
    console.print("\n[bold]L-MARS Score Distribution:[/]")
    for metric, score in judge_report.score_distribution.items():
        bar = "█" * int(score * 20) + "░" * (20 - int(score * 20))
        console.print(f"  {metric:<18} [{bar}] {score:.2f}")

    # Save validation report
    judge_path = save_json(judge.to_dict(judge_report), "validation_report.json")
    console.print(f"\n[dim]Saved: {judge_path}[/]")

    # Step 2: Gap Analysis
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 2: GAP ANALYSIS[/]")
    console.print("=" * 60)

    analyzer = GapAnalyzer()
    gap_report = analyzer.analyze(obligations)

    table = Table(title="Gap Analysis Summary", show_header=True)
    table.add_column("Status", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Percentage", justify="right")

    total = gap_report.total_obligations
    table.add_row(
        "Covered",
        f"[green]{gap_report.covered}[/]",
        f"{gap_report.covered/total*100:.1f}%",
    )
    table.add_row(
        "Partial",
        f"[yellow]{gap_report.partial}[/]",
        f"{gap_report.partial/total*100:.1f}%",
    )
    table.add_row(
        "Gap",
        f"[red]{gap_report.gaps}[/]",
        f"{gap_report.gaps/total*100:.1f}%",
    )

    console.print(table)

    # Show priority gaps
    if gap_report.priority_gaps:
        console.print("\n[bold]Gaps by Priority:[/]")
        for prio, count in sorted(
            gap_report.priority_gaps.items(),
            key=lambda x: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}.get(x[0], 4),
        ):
            color = {"CRITICAL": "red", "HIGH": "yellow", "MEDIUM": "blue", "LOW": "dim"}.get(prio, "white")
            console.print(f"  [{color}]{prio}: {count}[/]")

    # Save gap report
    gap_path = save_json(analyzer.to_dict(gap_report), "gap_analysis_report.json")
    console.print(f"\n[dim]Saved: {gap_path}[/]")

    # Step 3: User Story Generation V2 (with RF, RNF, CA)
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 3: USER STORIES V2 (RF, RNF, CA)[/]")
    console.print("=" * 60)

    story_gen = StoryGeneratorV2()
    story_result = story_gen.generate_all(obligations)

    table = Table(title="User Stories V2 Summary", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Total Stories", str(story_result.total_stories))
    table.add_row("Requisitos Funcionais (RF)", str(story_result.total_rfs))
    table.add_row("Requisitos Não-Funcionais (RNF)", str(story_result.total_rnfs))
    table.add_row("Critérios de Aceitação (CA)", str(story_result.total_cas))
    table.add_row("Total Story Points", str(story_result.total_story_points))

    console.print(table)

    # Save story reports (with rendered sequence diagrams)
    from pathlib import Path
    diagrams_dir = Path(DATA_DIR) / "diagrams"
    story_json_path = save_json(story_gen.to_dict(story_result), "user_stories_v2.json")
    story_md_path = save_markdown(story_gen.to_markdown(story_result, diagrams_dir=diagrams_dir), "user_stories_v2.md")
    console.print(f"\n[dim]Saved: {story_json_path}[/]")
    console.print(f"[dim]Saved: {story_md_path}[/]")

    # Step 4: Business Rules Generation
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 4: BUSINESS RULES (BR001...)[/]")
    console.print("=" * 60)

    br_gen = BusinessRulesGenerator()
    br_result = br_gen.generate_all(obligations)

    table = Table(title="Business Rules Summary", show_header=True)
    table.add_column("Category", style="cyan")
    table.add_column("Count", justify="right")

    for cat, count in sorted(br_result.by_category.items(), key=lambda x: -x[1]):
        table.add_row(cat.title(), str(count))
    table.add_row("[bold]TOTAL[/]", f"[bold]{br_result.total}[/]")

    console.print(table)

    br_json_path = save_json(br_gen.to_dict(br_result), "business_rules.json")
    br_md_path = save_markdown(br_gen.to_markdown(br_result), "business_rules.md")
    console.print(f"\n[dim]Saved: {br_json_path}[/]")
    console.print(f"[dim]Saved: {br_md_path}[/]")

    # Step 5: Test Cases Generation
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 5: TEST CASES (TC001...)[/]")
    console.print("=" * 60)

    tc_gen = TestCasesGenerator()
    tc_result = tc_gen.generate_all(obligations)

    table = Table(title="Test Cases Summary", show_header=True)
    table.add_column("Type", style="cyan")
    table.add_column("Count", justify="right")

    for t, count in sorted(tc_result.by_type.items(), key=lambda x: -x[1]):
        table.add_row(t.title(), str(count))
    table.add_row("[bold]TOTAL[/]", f"[bold]{tc_result.total}[/]")

    console.print(table)

    tc_json_path = save_json(tc_gen.to_dict(tc_result), "test_cases.json")
    tc_md_path = save_markdown(tc_gen.to_markdown(tc_result), "test_cases.md")
    console.print(f"\n[dim]Saved: {tc_json_path}[/]")
    console.print(f"[dim]Saved: {tc_md_path}[/]")

    # Step 6: Traceability Matrix
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 6: TRACEABILITY MATRIX[/]")
    console.print("=" * 60)

    trace_gen = TraceabilityMatrixGenerator()
    trace_result = trace_gen.generate(obligations)

    table = Table(title="Traceability Summary", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Obligations", str(trace_result.total_obligations))
    table.add_row("User Stories", str(trace_result.total_stories))
    table.add_row("Requirements (RF)", str(trace_result.total_requirements))
    table.add_row("Test Cases (TC)", str(trace_result.total_tests))
    table.add_row("Forward Coverage", f"{trace_result.coverage_forward:.0f}%")
    table.add_row("Backward Coverage", f"{trace_result.coverage_backward:.0f}%")

    console.print(table)

    trace_json_path = save_json(trace_gen.to_dict(trace_result), "traceability_matrix.json")
    trace_md_path = save_markdown(trace_gen.to_markdown(trace_result), "traceability_matrix.md")
    trace_csv_path = DATA_DIR / "traceability_matrix.csv"
    with open(trace_csv_path, "w", encoding="utf-8") as f:
        f.write(trace_gen.to_csv(trace_result))
    console.print(f"\n[dim]Saved: {trace_json_path}[/]")
    console.print(f"[dim]Saved: {trace_md_path}[/]")
    console.print(f"[dim]Saved: {trace_csv_path}[/]")

    # Step 7: Data Dictionary
    console.print("\n" + "=" * 60)
    console.print("[bold cyan]STEP 7: DATA DICTIONARY[/]")
    console.print("=" * 60)

    dd_gen = DataDictionaryGenerator()
    dd_result = dd_gen.generate(obligations)

    table = Table(title="Data Dictionary Summary", show_header=True)
    table.add_column("Entity", style="cyan")
    table.add_column("Attributes", justify="right")

    for entity in dd_result.entities:
        table.add_row(entity.name, str(len(entity.attributes)))
    table.add_row("[bold]TOTAL[/]", f"[bold]{dd_result.total_attributes}[/]")

    console.print(table)

    dd_json_path = save_json(dd_gen.to_dict(dd_result), "data_dictionary.json")
    dd_md_path = save_markdown(dd_gen.to_markdown(dd_result), "data_dictionary.md")
    console.print(f"\n[dim]Saved: {dd_json_path}[/]")
    console.print(f"[dim]Saved: {dd_md_path}[/]")

    # Final Summary
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ PIPELINE COMPLETE - ALL ARTIFACTS GENERATED[/]")
    console.print("=" * 60)

    console.print("\n[bold]Output Files:[/]")
    files = [
        ("Validation Report", "validation_report.json"),
        ("Gap Analysis", "gap_analysis_report.json"),
        ("User Stories V2", "user_stories_v2.md"),
        ("Business Rules", "business_rules.md"),
        ("Test Cases", "test_cases.md"),
        ("Traceability Matrix", "traceability_matrix.md"),
        ("Data Dictionary", "data_dictionary.md"),
    ]
    for name, filename in files:
        console.print(f"  - {name}: {DATA_DIR}/{filename}")

    console.print("\n[bold]📊 Key Metrics:[/]")
    console.print(f"  - Obligations:       {len(obligations)}")
    console.print(f"  - Valid (L-MARS):    {judge_report.valid} ({judge_report.valid/len(obligations)*100:.0f}%)")
    console.print(f"  - Gaps:              {gap_report.gaps} ({gap_report.gaps/len(obligations)*100:.0f}%)")
    console.print(f"  - User Stories:      {story_result.total_stories}")
    console.print(f"  - Business Rules:    {br_result.total}")
    console.print(f"  - Test Cases:        {tc_result.total}")
    console.print(f"  - RF + RNF + CA:     {story_result.total_rfs + story_result.total_rnfs + story_result.total_cas}")
    console.print(f"  - Data Entities:     {dd_result.total_entities}")
    console.print(f"  - Story Points:      {story_result.total_story_points}")


if __name__ == "__main__":
    main()

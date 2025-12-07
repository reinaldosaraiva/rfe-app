"""Gap Analysis Agent - Compare obligations vs existing systems.

Identifies gaps between legal requirements and current system capabilities.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

import structlog

logger = structlog.get_logger()


@dataclass
class SystemCapability:
    """Represents a system capability."""

    id: str
    name: str
    description: str
    module: str
    status: str = "implemented"  # implemented, partial, planned, missing


@dataclass
class GapAnalysisResult:
    """Result of gap analysis."""

    obligation_id: str
    obligation_desc: str
    priority: str
    status: str  # covered, partial, gap
    matching_capabilities: list[str] = field(default_factory=list)
    gap_description: str | None = None
    recommendation: str | None = None
    effort_estimate: str | None = None  # low, medium, high


@dataclass
class GapReport:
    """Complete gap analysis report."""

    total_obligations: int
    covered: int
    partial: int
    gaps: int
    coverage_pct: float
    results: list[GapAnalysisResult]
    priority_gaps: dict[str, int]  # CRITICAL: X, HIGH: Y, etc.


class GapAnalyzer:
    """Analyzes gaps between obligations and system capabilities."""

    def __init__(self, capabilities: list[SystemCapability] | None = None):
        """Initialize with system capabilities."""
        self.capabilities = capabilities or self._load_default_capabilities()
        self._capability_index = self._build_index()

    def _load_default_capabilities(self) -> list[SystemCapability]:
        """Load default system capabilities (simulated)."""
        return [
            SystemCapability(
                id="CAP-001",
                name="Gestão de Contratos",
                description="Cadastro, vigência, aditivos e encerramento de contratos",
                module="contratos",
            ),
            SystemCapability(
                id="CAP-002",
                name="Fiscalização Básica",
                description="Registro de fiscais e atestes simples",
                module="fiscalizacao",
                status="partial",
            ),
            SystemCapability(
                id="CAP-003",
                name="Licitações",
                description="Cadastro de processos licitatórios",
                module="licitacoes",
            ),
            SystemCapability(
                id="CAP-004",
                name="Fornecedores",
                description="Cadastro de fornecedores e documentação",
                module="cadastro_fornecedores",
            ),
            SystemCapability(
                id="CAP-005",
                name="Penalidades",
                description="Registro de sanções administrativas",
                module="penalidades",
                status="partial",
            ),
            SystemCapability(
                id="CAP-006",
                name="Publicação",
                description="Integração com DOU/PNCP para publicações",
                module="publicacao",
                status="planned",
            ),
        ]

    def _build_index(self) -> dict[str, list[SystemCapability]]:
        """Build index of capabilities by module."""
        index: dict[str, list[SystemCapability]] = {}
        for cap in self.capabilities:
            if cap.module not in index:
                index[cap.module] = []
            index[cap.module].append(cap)
        return index

    def _find_matching_capabilities(
        self, obligation: dict
    ) -> tuple[list[SystemCapability], str]:
        """Find capabilities that match an obligation."""
        sistemas = obligation.get("sistemas_afetados", [])
        matches: list[SystemCapability] = []

        for sistema in sistemas:
            sistema_lower = sistema.lower()
            if sistema_lower in self._capability_index:
                matches.extend(self._capability_index[sistema_lower])

        if not matches:
            return [], "gap"

        # Check if all are implemented
        statuses = [m.status for m in matches]
        if all(s == "implemented" for s in statuses):
            return matches, "covered"
        elif any(s == "implemented" for s in statuses):
            return matches, "partial"
        else:
            return matches, "gap"

    def _estimate_effort(self, obligation: dict, status: str) -> str:
        """Estimate implementation effort."""
        if status == "covered":
            return "none"

        priority = obligation.get("prioridade", "MEDIUM")
        sistemas = obligation.get("sistemas_afetados", [])

        if len(sistemas) > 3:
            return "high"
        elif priority == "CRITICAL":
            return "high"
        elif status == "partial":
            return "low"
        else:
            return "medium"

    def _generate_recommendation(
        self, obligation: dict, status: str, matches: list[SystemCapability]
    ) -> str:
        """Generate recommendation for addressing gap."""
        if status == "covered":
            return "Nenhuma ação necessária - requisito já atendido."

        tipo = obligation.get("tipo", "")
        priority = obligation.get("prioridade", "")

        if status == "partial":
            modules = ", ".join(set(m.module for m in matches))
            return f"Evoluir módulos existentes ({modules}) para atender requisito completo."

        if tipo == "IMPLEMENTACAO":
            return f"Desenvolver nova funcionalidade. Prioridade: {priority}."
        elif tipo == "PROCEDIMENTO":
            return f"Implementar workflow/processo no sistema. Prioridade: {priority}."
        elif tipo == "VEDACAO":
            return f"Adicionar validação/bloqueio no sistema. Prioridade: {priority}."
        else:
            return f"Avaliar implementação conforme requisito. Prioridade: {priority}."

    def analyze(self, obligations: list[dict]) -> GapReport:
        """Perform gap analysis on obligations."""
        results: list[GapAnalysisResult] = []
        covered = 0
        partial = 0
        gaps = 0
        priority_gaps: dict[str, int] = {}

        for obr in obligations:
            matches, status = self._find_matching_capabilities(obr)

            if status == "covered":
                covered += 1
            elif status == "partial":
                partial += 1
            else:
                gaps += 1
                prio = obr.get("prioridade", "MEDIUM")
                priority_gaps[prio] = priority_gaps.get(prio, 0) + 1

            result = GapAnalysisResult(
                obligation_id=obr.get("obrigacao_id", "?"),
                obligation_desc=obr.get("descricao", "")[:200],
                priority=obr.get("prioridade", "MEDIUM"),
                status=status,
                matching_capabilities=[m.id for m in matches],
                gap_description=(
                    f"Sistemas afetados: {', '.join(obr.get('sistemas_afetados', []))}"
                    if status != "covered"
                    else None
                ),
                recommendation=self._generate_recommendation(obr, status, matches),
                effort_estimate=self._estimate_effort(obr, status),
            )
            results.append(result)

        total = len(obligations)
        coverage = (covered / total * 100) if total > 0 else 0

        logger.info(
            "Gap analysis complete",
            total=total,
            covered=covered,
            partial=partial,
            gaps=gaps,
            coverage_pct=f"{coverage:.1f}%",
        )

        return GapReport(
            total_obligations=total,
            covered=covered,
            partial=partial,
            gaps=gaps,
            coverage_pct=coverage,
            results=results,
            priority_gaps=priority_gaps,
        )

    def to_dict(self, report: GapReport) -> dict:
        """Convert report to dictionary."""
        return {
            "summary": {
                "total_obligations": report.total_obligations,
                "covered": report.covered,
                "partial": report.partial,
                "gaps": report.gaps,
                "coverage_pct": report.coverage_pct,
                "priority_gaps": report.priority_gaps,
            },
            "results": [
                {
                    "obligation_id": r.obligation_id,
                    "obligation_desc": r.obligation_desc,
                    "priority": r.priority,
                    "status": r.status,
                    "matching_capabilities": r.matching_capabilities,
                    "gap_description": r.gap_description,
                    "recommendation": r.recommendation,
                    "effort_estimate": r.effort_estimate,
                }
                for r in report.results
            ],
        }

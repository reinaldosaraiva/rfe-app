"""Traceability Matrix Generator - Requirements traceability.

Produces traceability matrix linking:
- Legal Obligation → User Story → Requirements → Test Cases
"""

from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger()


@dataclass
class TraceabilityItem:
    """Single traceability item."""

    obligation_id: str
    artigo: str
    fonte: str
    tipo: str
    prioridade: str
    story_id: str
    requirement_ids: list[str]  # RF001, RF002...
    test_case_ids: list[str]  # TC001, TC002...
    status: str  # mapped, partial, unmapped


@dataclass
class TraceabilityMatrix:
    """Complete traceability matrix."""

    items: list[TraceabilityItem]
    total_obligations: int
    total_stories: int
    total_requirements: int
    total_tests: int
    coverage_forward: float  # % obligations with stories
    coverage_backward: float  # % tests linked to requirements


class TraceabilityMatrixGenerator:
    """Generates traceability matrix from obligations."""

    def __init__(self):
        self._story_counter = 0
        self._rf_counter = 0
        self._tc_counter = 0

    def _next_story_id(self) -> str:
        self._story_counter += 1
        return f"US-{self._story_counter:04d}"

    def _generate_rf_ids(self, obligation: dict) -> list[str]:
        """Generate RF IDs for obligation."""
        tipo = obligation.get("tipo", "")
        rfs = []

        # Base RF
        self._rf_counter += 1
        rfs.append(f"RF{self._rf_counter:03d}")

        # Additional RFs based on type
        if tipo == "IMPLEMENTACAO":
            for _ in range(3):
                self._rf_counter += 1
                rfs.append(f"RF{self._rf_counter:03d}")
        elif tipo == "PROCEDIMENTO":
            for _ in range(3):
                self._rf_counter += 1
                rfs.append(f"RF{self._rf_counter:03d}")
        elif tipo == "VEDACAO":
            for _ in range(2):
                self._rf_counter += 1
                rfs.append(f"RF{self._rf_counter:03d}")
        elif tipo == "AUTORIZACAO":
            for _ in range(2):
                self._rf_counter += 1
                rfs.append(f"RF{self._rf_counter:03d}")

        return rfs

    def _generate_tc_ids(self, obligation: dict) -> list[str]:
        """Generate TC IDs for obligation."""
        tipo = obligation.get("tipo", "")
        tcs = []

        # Positive test
        self._tc_counter += 1
        tcs.append(f"TC{self._tc_counter:03d}")

        # Negative test for certain types
        if tipo in ["IMPLEMENTACAO", "PROCEDIMENTO"]:
            self._tc_counter += 1
            tcs.append(f"TC{self._tc_counter:03d}")

        return tcs

    def generate(self, obligations: list[dict]) -> TraceabilityMatrix:
        """Generate traceability matrix."""
        items = []

        for obr in obligations:
            story_id = self._next_story_id()
            rf_ids = self._generate_rf_ids(obr)
            tc_ids = self._generate_tc_ids(obr)

            items.append(TraceabilityItem(
                obligation_id=obr.get("obrigacao_id", ""),
                artigo=obr.get("artigo_referencia", ""),
                fonte=obr.get("fonte_doc", ""),
                tipo=obr.get("tipo", ""),
                prioridade=obr.get("prioridade", ""),
                story_id=story_id,
                requirement_ids=rf_ids,
                test_case_ids=tc_ids,
                status="mapped",
            ))

        total_reqs = sum(len(i.requirement_ids) for i in items)
        total_tests = sum(len(i.test_case_ids) for i in items)

        logger.info(
            "Traceability matrix generated",
            obligations=len(items),
            requirements=total_reqs,
            tests=total_tests,
        )

        return TraceabilityMatrix(
            items=items,
            total_obligations=len(obligations),
            total_stories=len(items),
            total_requirements=total_reqs,
            total_tests=total_tests,
            coverage_forward=100.0,
            coverage_backward=100.0,
        )

    def to_markdown(self, matrix: TraceabilityMatrix) -> str:
        """Convert to Markdown format."""
        lines = [
            "# Matriz de Rastreabilidade",
            "",
            "## Sumário",
            "",
            f"- **Obrigações Legais:** {matrix.total_obligations}",
            f"- **User Stories:** {matrix.total_stories}",
            f"- **Requisitos Funcionais:** {matrix.total_requirements}",
            f"- **Casos de Teste:** {matrix.total_tests}",
            f"- **Cobertura Forward:** {matrix.coverage_forward:.0f}%",
            f"- **Cobertura Backward:** {matrix.coverage_backward:.0f}%",
            "",
            "---",
            "",
            "## Matriz",
            "",
            "| Obrigação | Artigo | Story | Requisitos | Testes | Status |",
            "|-----------|--------|-------|------------|--------|--------|",
        ]

        for item in matrix.items:
            rfs = ", ".join(item.requirement_ids[:3])
            if len(item.requirement_ids) > 3:
                rfs += "..."
            tcs = ", ".join(item.test_case_ids)

            lines.append(
                f"| {item.obligation_id} | {item.artigo[:20]} | {item.story_id} | {rfs} | {tcs} | {item.status} |"
            )

        lines.extend([
            "",
            "---",
            "",
            "## Detalhamento por Obrigação",
            "",
        ])

        for item in matrix.items:
            lines.extend([
                f"### {item.obligation_id}",
                "",
                f"**Artigo:** {item.artigo}",
                f"**Fonte:** {item.fonte}",
                f"**Tipo:** {item.tipo}",
                f"**Prioridade:** {item.prioridade}",
                "",
                f"**User Story:** {item.story_id}",
                "",
                f"**Requisitos:** {', '.join(item.requirement_ids)}",
                "",
                f"**Testes:** {', '.join(item.test_case_ids)}",
                "",
                "---",
                "",
            ])

        return "\n".join(lines)

    def to_dict(self, matrix: TraceabilityMatrix) -> dict:
        """Convert to dictionary."""
        return {
            "summary": {
                "total_obligations": matrix.total_obligations,
                "total_stories": matrix.total_stories,
                "total_requirements": matrix.total_requirements,
                "total_tests": matrix.total_tests,
                "coverage_forward": matrix.coverage_forward,
                "coverage_backward": matrix.coverage_backward,
            },
            "matrix": [
                {
                    "obligation_id": i.obligation_id,
                    "artigo": i.artigo,
                    "fonte": i.fonte,
                    "tipo": i.tipo,
                    "prioridade": i.prioridade,
                    "story_id": i.story_id,
                    "requirement_ids": i.requirement_ids,
                    "test_case_ids": i.test_case_ids,
                    "status": i.status,
                }
                for i in matrix.items
            ],
        }

    def to_csv(self, matrix: TraceabilityMatrix) -> str:
        """Convert to CSV format."""
        lines = ["Obrigação,Artigo,Fonte,Tipo,Prioridade,Story,Requisitos,Testes,Status"]

        for item in matrix.items:
            rfs = "; ".join(item.requirement_ids)
            tcs = "; ".join(item.test_case_ids)
            lines.append(
                f"{item.obligation_id},{item.artigo},{item.fonte},{item.tipo},"
                f"{item.prioridade},{item.story_id},\"{rfs}\",\"{tcs}\",{item.status}"
            )

        return "\n".join(lines)

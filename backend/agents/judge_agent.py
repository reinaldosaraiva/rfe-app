"""Judge Agent - L-MARS validation for extracted obligations.

Validates obligations using Legal Multi-Agent Review System (L-MARS) criteria:
- Legal Accuracy: Does it correctly interpret the law?
- Completeness: Are all required elements present?
- Actionability: Can it be implemented?
- Relevance: Is it relevant to the system context?
- Specificity: Is it specific enough?
"""

import json
from dataclasses import dataclass, field
from enum import Enum

import structlog

logger = structlog.get_logger()


class ValidationStatus(Enum):
    """Validation status."""

    VALID = "valid"
    NEEDS_REVIEW = "needs_review"
    INVALID = "invalid"


@dataclass
class LMARSScore:
    """L-MARS validation score."""

    legal_accuracy: float  # 0-1: Correct interpretation of law
    completeness: float  # 0-1: All required fields present
    actionability: float  # 0-1: Can be implemented
    relevance: float  # 0-1: Relevant to system context
    specificity: float  # 0-1: Specific enough for implementation

    @property
    def overall(self) -> float:
        """Calculate overall score (weighted average)."""
        weights = {
            "legal_accuracy": 0.30,
            "completeness": 0.20,
            "actionability": 0.25,
            "relevance": 0.15,
            "specificity": 0.10,
        }
        return (
            self.legal_accuracy * weights["legal_accuracy"]
            + self.completeness * weights["completeness"]
            + self.actionability * weights["actionability"]
            + self.relevance * weights["relevance"]
            + self.specificity * weights["specificity"]
        )


@dataclass
class ValidationResult:
    """Result of obligation validation."""

    obligation_id: str
    status: ValidationStatus
    score: LMARSScore
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


@dataclass
class JudgeReport:
    """Complete validation report."""

    total_obligations: int
    valid: int
    needs_review: int
    invalid: int
    avg_score: float
    results: list[ValidationResult]
    score_distribution: dict[str, float]


class JudgeAgent:
    """Validates obligations using L-MARS criteria."""

    # Required fields for completeness check
    REQUIRED_FIELDS = [
        "obrigacao_id",
        "tipo",
        "descricao",
        "artigo_referencia",
        "prioridade",
        "fonte_doc",
    ]

    # Valid types
    VALID_TYPES = ["IMPLEMENTACAO", "PROCEDIMENTO", "VEDACAO", "AUTORIZACAO"]

    # Valid priorities
    VALID_PRIORITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

    # Minimum description length
    MIN_DESC_LENGTH = 50

    # Keywords indicating actionable content
    ACTION_KEYWORDS = [
        "deve",
        "deverá",
        "obrigatório",
        "necessário",
        "proibido",
        "vedado",
        "permitido",
        "autorizado",
        "garantir",
        "assegurar",
        "implementar",
        "realizar",
    ]

    def __init__(self, strict_mode: bool = False):
        """Initialize judge agent.

        Args:
            strict_mode: If True, use stricter validation criteria
        """
        self.strict_mode = strict_mode
        self.threshold_valid = 0.8 if strict_mode else 0.7
        self.threshold_review = 0.6 if strict_mode else 0.5

    def _check_legal_accuracy(self, obligation: dict) -> tuple[float, list[str]]:
        """Check legal accuracy of obligation."""
        issues = []
        score = 1.0

        # Check article reference format
        artigo = obligation.get("artigo_referencia", "")
        if not artigo:
            issues.append("Artigo de referência ausente")
            score -= 0.4
        elif not any(x in artigo.lower() for x in ["art", "§", "inciso", "alínea"]):
            issues.append("Referência legal mal formatada")
            score -= 0.2

        # Check source document
        fonte = obligation.get("fonte_doc", "")
        if not fonte:
            issues.append("Fonte do documento ausente")
            score -= 0.3
        elif not any(x in fonte.upper() for x in ["LEI", "DECRETO", "PORTARIA", "IN"]):
            issues.append("Fonte do documento não reconhecida")
            score -= 0.1

        return max(0, score), issues

    def _check_completeness(self, obligation: dict) -> tuple[float, list[str]]:
        """Check completeness of obligation."""
        issues = []
        missing = []

        for field in self.REQUIRED_FIELDS:
            if not obligation.get(field):
                missing.append(field)

        if missing:
            issues.append(f"Campos obrigatórios ausentes: {', '.join(missing)}")

        score = 1.0 - (len(missing) / len(self.REQUIRED_FIELDS))

        # Bonus for optional fields
        if obligation.get("titulo"):
            score = min(1.0, score + 0.05)
        if obligation.get("sistemas_afetados"):
            score = min(1.0, score + 0.05)
        if obligation.get("prazo"):
            score = min(1.0, score + 0.03)

        return score, issues

    def _check_actionability(self, obligation: dict) -> tuple[float, list[str]]:
        """Check if obligation is actionable."""
        issues = []
        score = 0.5  # Base score

        descricao = obligation.get("descricao", "").lower()

        # Check for action keywords
        action_count = sum(1 for kw in self.ACTION_KEYWORDS if kw in descricao)
        if action_count >= 2:
            score += 0.3
        elif action_count == 1:
            score += 0.15

        # Check for systems affected
        sistemas = obligation.get("sistemas_afetados", [])
        if sistemas:
            score += 0.2
        else:
            issues.append("Sistemas afetados não identificados")

        # Check type validity
        tipo = obligation.get("tipo", "")
        if tipo in self.VALID_TYPES:
            score += 0.1
        else:
            issues.append(f"Tipo inválido: {tipo}")
            score -= 0.2

        return min(1.0, max(0, score)), issues

    def _check_relevance(self, obligation: dict) -> tuple[float, list[str]]:
        """Check relevance to system context."""
        issues = []
        score = 0.7  # Base assumption of relevance

        # Check if systems are identified
        sistemas = obligation.get("sistemas_afetados", [])
        if sistemas:
            # Known system modules
            known_systems = {
                "contratos",
                "fiscalizacao",
                "licitacoes",
                "cadastro_fornecedores",
                "penalidades",
                "publicacao",
                "pagamentos",
                "recebimento",
            }
            matched = sum(1 for s in sistemas if s.lower() in known_systems)
            if matched > 0:
                score += 0.3 * (matched / len(sistemas))
            else:
                issues.append("Sistemas afetados não correspondem a módulos conhecidos")
                score -= 0.1

        # Check confidence score
        confianca = obligation.get("confianca", 0)
        if confianca >= 0.9:
            score = min(1.0, score + 0.1)
        elif confianca < 0.7:
            issues.append(f"Baixa confiança na extração: {confianca:.2f}")
            score -= 0.1

        return min(1.0, max(0, score)), issues

    def _check_specificity(self, obligation: dict) -> tuple[float, list[str]]:
        """Check specificity of obligation."""
        issues = []
        score = 0.5  # Base score

        descricao = obligation.get("descricao", "")

        # Check description length
        if len(descricao) >= self.MIN_DESC_LENGTH:
            score += 0.2
        else:
            issues.append(f"Descrição muito curta ({len(descricao)} chars)")

        # Check for specific terms
        specific_terms = [
            "prazo",
            "dia",
            "hora",
            "valor",
            "percentual",
            "%",
            "limite",
            "mínimo",
            "máximo",
            "até",
            "partir de",
        ]
        specific_count = sum(1 for term in specific_terms if term in descricao.lower())
        if specific_count >= 2:
            score += 0.2
        elif specific_count == 1:
            score += 0.1

        # Check for deadline/penalty
        if obligation.get("prazo"):
            score += 0.1
        if obligation.get("penalidade"):
            score += 0.1

        return min(1.0, max(0, score)), issues

    def validate(self, obligation: dict) -> ValidationResult:
        """Validate a single obligation."""
        all_issues = []
        all_suggestions = []

        # Run all checks
        legal_score, legal_issues = self._check_legal_accuracy(obligation)
        all_issues.extend(legal_issues)

        complete_score, complete_issues = self._check_completeness(obligation)
        all_issues.extend(complete_issues)

        action_score, action_issues = self._check_actionability(obligation)
        all_issues.extend(action_issues)

        relevance_score, relevance_issues = self._check_relevance(obligation)
        all_issues.extend(relevance_issues)

        specific_score, specific_issues = self._check_specificity(obligation)
        all_issues.extend(specific_issues)

        # Create score
        score = LMARSScore(
            legal_accuracy=legal_score,
            completeness=complete_score,
            actionability=action_score,
            relevance=relevance_score,
            specificity=specific_score,
        )

        # Determine status
        overall = score.overall
        if overall >= self.threshold_valid:
            status = ValidationStatus.VALID
        elif overall >= self.threshold_review:
            status = ValidationStatus.NEEDS_REVIEW
            all_suggestions.append("Revisar manualmente antes de implementar")
        else:
            status = ValidationStatus.INVALID
            all_suggestions.append("Obrigação precisa ser reescrita ou removida")

        # Add specific suggestions
        if legal_score < 0.7:
            all_suggestions.append("Verificar referência legal")
        if complete_score < 0.7:
            all_suggestions.append("Completar campos obrigatórios")
        if action_score < 0.7:
            all_suggestions.append("Tornar mais acionável")
        if relevance_score < 0.7:
            all_suggestions.append("Verificar relevância para o sistema")
        if specific_score < 0.7:
            all_suggestions.append("Adicionar mais detalhes específicos")

        return ValidationResult(
            obligation_id=obligation.get("obrigacao_id", "?"),
            status=status,
            score=score,
            issues=all_issues,
            suggestions=all_suggestions,
        )

    def validate_all(self, obligations: list[dict]) -> JudgeReport:
        """Validate all obligations."""
        results: list[ValidationResult] = []
        valid_count = 0
        review_count = 0
        invalid_count = 0
        total_score = 0.0

        for obr in obligations:
            result = self.validate(obr)
            results.append(result)
            total_score += result.score.overall

            if result.status == ValidationStatus.VALID:
                valid_count += 1
            elif result.status == ValidationStatus.NEEDS_REVIEW:
                review_count += 1
            else:
                invalid_count += 1

        avg_score = total_score / len(obligations) if obligations else 0

        # Calculate score distribution
        score_distribution = {
            "legal_accuracy": sum(r.score.legal_accuracy for r in results) / len(results) if results else 0,
            "completeness": sum(r.score.completeness for r in results) / len(results) if results else 0,
            "actionability": sum(r.score.actionability for r in results) / len(results) if results else 0,
            "relevance": sum(r.score.relevance for r in results) / len(results) if results else 0,
            "specificity": sum(r.score.specificity for r in results) / len(results) if results else 0,
        }

        logger.info(
            "Validation complete",
            total=len(obligations),
            valid=valid_count,
            needs_review=review_count,
            invalid=invalid_count,
            avg_score=f"{avg_score:.2f}",
        )

        return JudgeReport(
            total_obligations=len(obligations),
            valid=valid_count,
            needs_review=review_count,
            invalid=invalid_count,
            avg_score=avg_score,
            results=results,
            score_distribution=score_distribution,
        )

    def to_dict(self, report: JudgeReport) -> dict:
        """Convert report to dictionary."""
        return {
            "summary": {
                "total_obligations": report.total_obligations,
                "valid": report.valid,
                "needs_review": report.needs_review,
                "invalid": report.invalid,
                "avg_score": report.avg_score,
                "valid_pct": (report.valid / report.total_obligations * 100)
                if report.total_obligations
                else 0,
            },
            "score_distribution": report.score_distribution,
            "results": [
                {
                    "obligation_id": r.obligation_id,
                    "status": r.status.value,
                    "overall_score": r.score.overall,
                    "scores": {
                        "legal_accuracy": r.score.legal_accuracy,
                        "completeness": r.score.completeness,
                        "actionability": r.score.actionability,
                        "relevance": r.score.relevance,
                        "specificity": r.score.specificity,
                    },
                    "issues": r.issues,
                    "suggestions": r.suggestions,
                }
                for r in report.results
            ],
        }

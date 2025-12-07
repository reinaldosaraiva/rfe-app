"""Business Rules Generator - Generate BR documents from obligations.

Produces structured business rules with:
- Rule ID (BR001, BR002...)
- Category (validation, calculation, authorization, etc.)
- Description
- Conditions (IF/WHEN)
- Actions (THEN)
- Exceptions
- Legal Reference
"""

from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger()


@dataclass
class BusinessRule:
    """Business Rule specification."""

    id: str  # BR001, BR002...
    name: str
    category: str  # validation, calculation, authorization, workflow, restriction
    description: str
    conditions: list[str]  # IF/WHEN conditions
    actions: list[str]  # THEN actions
    exceptions: list[str]  # ELSE/EXCEPT
    priority: str
    obligation_id: str
    artigo_referencia: str
    fonte_legal: str


@dataclass
class BusinessRulesResult:
    """Result of business rules generation."""

    total: int
    rules: list[BusinessRule]
    by_category: dict[str, int]
    by_priority: dict[str, int]


class BusinessRulesGenerator:
    """Generates business rules from legal obligations."""

    CATEGORY_MAP = {
        "IMPLEMENTACAO": "validation",
        "PROCEDIMENTO": "workflow",
        "VEDACAO": "restriction",
        "AUTORIZACAO": "authorization",
    }

    def __init__(self):
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"BR{self._counter:03d}"

    def _extract_conditions(self, obligation: dict) -> list[str]:
        """Extract IF/WHEN conditions from obligation."""
        tipo = obligation.get("tipo", "")
        descricao = obligation.get("descricao", "")
        sistemas = obligation.get("sistemas_afetados", [])

        conditions = []

        if tipo == "IMPLEMENTACAO":
            conditions.append(f"QUANDO o usuário acessar o módulo de {sistemas[0] if sistemas else 'sistema'}")
            conditions.append("E solicitar cadastro/alteração de registro")
        elif tipo == "PROCEDIMENTO":
            conditions.append("QUANDO um procedimento for iniciado")
            conditions.append("E existirem etapas obrigatórias a cumprir")
        elif tipo == "VEDACAO":
            conditions.append("QUANDO o usuário tentar executar uma ação")
            conditions.append("E a ação estiver na lista de vedações legais")
        elif tipo == "AUTORIZACAO":
            conditions.append("QUANDO uma ação requerer autorização prévia")
            conditions.append("E o usuário não possuir autorização válida")

        return conditions

    def _extract_actions(self, obligation: dict) -> list[str]:
        """Extract THEN actions from obligation."""
        tipo = obligation.get("tipo", "")
        descricao = obligation.get("descricao", "")

        actions = []

        if tipo == "IMPLEMENTACAO":
            actions.append(f"ENTÃO o sistema deve {descricao}")
            actions.append("E registrar a operação no log de auditoria")
            actions.append("E exibir mensagem de confirmação ao usuário")
        elif tipo == "PROCEDIMENTO":
            actions.append(f"ENTÃO o sistema deve guiar o usuário pelo procedimento: {descricao}")
            actions.append("E validar cada etapa antes de permitir avanço")
            actions.append("E gerar comprovante ao final")
        elif tipo == "VEDACAO":
            actions.append("ENTÃO o sistema deve BLOQUEAR a ação")
            actions.append(f"E exibir mensagem: 'Ação vedada conforme {obligation.get('artigo_referencia', '')}'")
            actions.append("E registrar tentativa de violação no log")
        elif tipo == "AUTORIZACAO":
            actions.append("ENTÃO o sistema deve BLOQUEAR a ação temporariamente")
            actions.append("E encaminhar solicitação para autoridade competente")
            actions.append("E notificar o solicitante sobre o encaminhamento")

        return actions

    def _extract_exceptions(self, obligation: dict) -> list[str]:
        """Extract ELSE/EXCEPT conditions."""
        tipo = obligation.get("tipo", "")

        exceptions = []

        if tipo == "VEDACAO":
            exceptions.append("EXCETO se existir autorização expressa da autoridade competente")
        elif tipo == "AUTORIZACAO":
            exceptions.append("EXCETO se o usuário possuir perfil com autorização permanente")
        elif tipo == "PROCEDIMENTO":
            exceptions.append("EXCETO em casos de urgência devidamente justificados")

        return exceptions

    def generate_rule(self, obligation: dict) -> BusinessRule:
        """Generate a business rule from an obligation."""
        tipo = obligation.get("tipo", "IMPLEMENTACAO")

        return BusinessRule(
            id=self._next_id(),
            name=obligation.get("titulo") or obligation.get("descricao", ""),
            category=self.CATEGORY_MAP.get(tipo, "validation"),
            description=obligation.get("descricao", ""),
            conditions=self._extract_conditions(obligation),
            actions=self._extract_actions(obligation),
            exceptions=self._extract_exceptions(obligation),
            priority=obligation.get("prioridade", "MEDIUM"),
            obligation_id=obligation.get("obrigacao_id", ""),
            artigo_referencia=obligation.get("artigo_referencia", ""),
            fonte_legal=obligation.get("fonte_doc", ""),
        )

    def generate_all(self, obligations: list[dict]) -> BusinessRulesResult:
        """Generate business rules for all obligations."""
        rules = [self.generate_rule(o) for o in obligations]

        by_category = {}
        by_priority = {}
        for r in rules:
            by_category[r.category] = by_category.get(r.category, 0) + 1
            by_priority[r.priority] = by_priority.get(r.priority, 0) + 1

        logger.info("Business rules generated", total=len(rules))

        return BusinessRulesResult(
            total=len(rules),
            rules=rules,
            by_category=by_category,
            by_priority=by_priority,
        )

    def to_markdown(self, result: BusinessRulesResult) -> str:
        """Convert to Markdown format."""
        lines = [
            "# Documento de Regras de Negócio",
            "",
            "## Sumário",
            "",
            f"- **Total de Regras:** {result.total}",
            "",
            "### Por Categoria",
            "",
        ]

        for cat, count in sorted(result.by_category.items(), key=lambda x: -x[1]):
            lines.append(f"| {cat.title()} | {count} |")

        lines.extend(["", "---", ""])

        # Group by category
        by_cat: dict[str, list[BusinessRule]] = {}
        for rule in result.rules:
            if rule.category not in by_cat:
                by_cat[rule.category] = []
            by_cat[rule.category].append(rule)

        for category, rules in sorted(by_cat.items()):
            lines.extend([f"## Regras de {category.title()}", ""])

            for rule in rules:
                lines.extend([
                    f"### {rule.id}: {rule.name}",
                    "",
                    f"**Prioridade:** {rule.priority} | **Obrigação:** {rule.obligation_id}",
                    f"**Base Legal:** {rule.artigo_referencia} - {rule.fonte_legal}",
                    "",
                    f"**Descrição:** {rule.description}",
                    "",
                    "**Condições:**",
                    "",
                ])

                for cond in rule.conditions:
                    lines.append(f"- {cond}")

                lines.extend(["", "**Ações:**", ""])

                for action in rule.actions:
                    lines.append(f"- {action}")

                if rule.exceptions:
                    lines.extend(["", "**Exceções:**", ""])
                    for exc in rule.exceptions:
                        lines.append(f"- {exc}")

                lines.extend(["", "---", ""])

        return "\n".join(lines)

    def to_dict(self, result: BusinessRulesResult) -> dict:
        """Convert to dictionary."""
        return {
            "summary": {
                "total": result.total,
                "by_category": result.by_category,
                "by_priority": result.by_priority,
            },
            "rules": [
                {
                    "id": r.id,
                    "name": r.name,
                    "category": r.category,
                    "description": r.description,
                    "conditions": r.conditions,
                    "actions": r.actions,
                    "exceptions": r.exceptions,
                    "priority": r.priority,
                    "obligation_id": r.obligation_id,
                    "artigo_referencia": r.artigo_referencia,
                    "fonte_legal": r.fonte_legal,
                }
                for r in result.rules
            ],
        }

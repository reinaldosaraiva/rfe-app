"""User Story Generator - Generate stories from obligations.

Transforms legal obligations into actionable user stories for development teams.
"""

import json
from dataclasses import dataclass, field

import structlog

logger = structlog.get_logger()


@dataclass
class UserStory:
    """Represents a user story."""

    story_id: str
    obligation_id: str
    title: str
    as_a: str  # Role
    i_want: str  # Feature
    so_that: str  # Benefit
    acceptance_criteria: list[str]
    priority: str
    story_points: int | None = None
    epic: str | None = None
    labels: list[str] = field(default_factory=list)


@dataclass
class StoryGenerationResult:
    """Result of story generation."""

    total_obligations: int
    total_stories: int
    stories: list[UserStory]
    by_epic: dict[str, int]
    by_priority: dict[str, int]


class StoryGenerator:
    """Generates user stories from legal obligations."""

    # Role mapping based on obligation type
    ROLE_MAP = {
        "IMPLEMENTACAO": "administrador do sistema",
        "PROCEDIMENTO": "fiscal de contrato",
        "VEDACAO": "gestor de licitações",
        "AUTORIZACAO": "autoridade competente",
    }

    # Epic mapping based on affected systems
    EPIC_MAP = {
        "contratos": "Gestão de Contratos",
        "fiscalizacao": "Fiscalização",
        "licitacoes": "Licitações",
        "cadastro_fornecedores": "Cadastro de Fornecedores",
        "penalidades": "Sanções e Penalidades",
        "publicacao": "Publicações Legais",
        "recebimento": "Recebimento de Bens/Serviços",
        "pagamentos": "Gestão de Pagamentos",
        "editais": "Elaboração de Editais",
    }

    # Story points estimation based on effort
    POINTS_MAP = {
        "CRITICAL": 8,
        "HIGH": 5,
        "MEDIUM": 3,
        "LOW": 2,
    }

    def __init__(self):
        """Initialize generator."""
        self._story_counter = 0

    def _generate_story_id(self) -> str:
        """Generate unique story ID."""
        self._story_counter += 1
        return f"US-{self._story_counter:04d}"

    def _determine_epic(self, sistemas: list[str]) -> str:
        """Determine epic based on affected systems."""
        for sistema in sistemas:
            sistema_lower = sistema.lower()
            if sistema_lower in self.EPIC_MAP:
                return self.EPIC_MAP[sistema_lower]
        return "Backlog Geral"

    def _determine_role(self, tipo: str) -> str:
        """Determine user role based on obligation type."""
        return self.ROLE_MAP.get(tipo, "usuário do sistema")

    def _generate_acceptance_criteria(self, obligation: dict) -> list[str]:
        """Generate acceptance criteria from obligation."""
        criteria = []
        tipo = obligation.get("tipo", "")
        descricao = obligation.get("descricao", "")
        artigo = obligation.get("artigo_referencia", "")
        prazo = obligation.get("prazo")
        penalidade = obligation.get("penalidade")

        # Base criterion
        criteria.append(f"DADO que o requisito do {artigo} deve ser atendido")

        if tipo == "IMPLEMENTACAO":
            criteria.append("QUANDO a funcionalidade for acessada")
            criteria.append("ENTÃO o sistema deve executar conforme especificado")
        elif tipo == "PROCEDIMENTO":
            criteria.append("QUANDO o procedimento for iniciado")
            criteria.append("ENTÃO o sistema deve guiar o usuário pelas etapas")
        elif tipo == "VEDACAO":
            criteria.append("QUANDO uma ação vedada for tentada")
            criteria.append("ENTÃO o sistema deve bloquear e alertar o usuário")
        elif tipo == "AUTORIZACAO":
            criteria.append("QUANDO autorização for necessária")
            criteria.append("ENTÃO o sistema deve solicitar aprovação do responsável")

        if prazo:
            criteria.append(f"E o prazo de '{prazo}' deve ser respeitado")

        if penalidade:
            criteria.append("E alertas de conformidade devem ser exibidos")

        return criteria

    def _extract_feature_description(self, obligation: dict) -> str:
        """Extract concise feature description."""
        descricao = obligation.get("descricao", "")
        # Truncate and clean
        if len(descricao) > 150:
            descricao = descricao[:147] + "..."
        return descricao

    def _generate_benefit(self, obligation: dict) -> str:
        """Generate benefit statement."""
        tipo = obligation.get("tipo", "")
        artigo = obligation.get("artigo_referencia", "")

        benefits = {
            "IMPLEMENTACAO": f"garantir conformidade com {artigo}",
            "PROCEDIMENTO": f"seguir o procedimento legal conforme {artigo}",
            "VEDACAO": f"evitar irregularidades previstas no {artigo}",
            "AUTORIZACAO": f"cumprir requisito de autorização do {artigo}",
        }

        return benefits.get(tipo, f"atender requisito legal ({artigo})")

    def _generate_labels(self, obligation: dict) -> list[str]:
        """Generate labels for the story."""
        labels = ["compliance", "lei-14133"]

        tipo = obligation.get("tipo", "")
        if tipo:
            labels.append(tipo.lower())

        priority = obligation.get("prioridade", "")
        if priority == "CRITICAL":
            labels.append("critical")

        return labels

    def generate_story(self, obligation: dict) -> UserStory:
        """Generate a user story from an obligation."""
        tipo = obligation.get("tipo", "IMPLEMENTACAO")
        sistemas = obligation.get("sistemas_afetados", [])
        priority = obligation.get("prioridade", "MEDIUM")

        # Generate title
        titulo = obligation.get("titulo") or self._extract_feature_description(obligation)[:60]

        story = UserStory(
            story_id=self._generate_story_id(),
            obligation_id=obligation.get("obrigacao_id", "?"),
            title=titulo,
            as_a=self._determine_role(tipo),
            i_want=self._extract_feature_description(obligation),
            so_that=self._generate_benefit(obligation),
            acceptance_criteria=self._generate_acceptance_criteria(obligation),
            priority=priority,
            story_points=self.POINTS_MAP.get(priority, 3),
            epic=self._determine_epic(sistemas),
            labels=self._generate_labels(obligation),
        )

        return story

    def generate_all(self, obligations: list[dict]) -> StoryGenerationResult:
        """Generate stories for all obligations."""
        stories: list[UserStory] = []
        by_epic: dict[str, int] = {}
        by_priority: dict[str, int] = {}

        for obr in obligations:
            story = self.generate_story(obr)
            stories.append(story)

            # Count by epic
            by_epic[story.epic or "Other"] = by_epic.get(story.epic or "Other", 0) + 1

            # Count by priority
            by_priority[story.priority] = by_priority.get(story.priority, 0) + 1

        logger.info(
            "Story generation complete",
            total_obligations=len(obligations),
            total_stories=len(stories),
        )

        return StoryGenerationResult(
            total_obligations=len(obligations),
            total_stories=len(stories),
            stories=stories,
            by_epic=by_epic,
            by_priority=by_priority,
        )

    def to_dict(self, result: StoryGenerationResult) -> dict:
        """Convert result to dictionary."""
        return {
            "summary": {
                "total_obligations": result.total_obligations,
                "total_stories": result.total_stories,
                "by_epic": result.by_epic,
                "by_priority": result.by_priority,
                "total_story_points": sum(
                    s.story_points or 0 for s in result.stories
                ),
            },
            "stories": [
                {
                    "story_id": s.story_id,
                    "obligation_id": s.obligation_id,
                    "title": s.title,
                    "as_a": s.as_a,
                    "i_want": s.i_want,
                    "so_that": s.so_that,
                    "acceptance_criteria": s.acceptance_criteria,
                    "priority": s.priority,
                    "story_points": s.story_points,
                    "epic": s.epic,
                    "labels": s.labels,
                }
                for s in result.stories
            ],
        }

    def to_markdown(self, result: StoryGenerationResult) -> str:
        """Convert result to Markdown format."""
        lines = [
            "# User Stories - Lei 14.133/2021",
            "",
            "## Sumário",
            "",
            f"- **Total de Obrigações:** {result.total_obligations}",
            f"- **Total de Histórias:** {result.total_stories}",
            f"- **Story Points Total:** {sum(s.story_points or 0 for s in result.stories)}",
            "",
            "### Por Epic",
            "",
        ]

        for epic, count in sorted(result.by_epic.items(), key=lambda x: -x[1]):
            lines.append(f"- {epic}: {count}")

        lines.extend(["", "### Por Prioridade", ""])

        for prio in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            if prio in result.by_priority:
                lines.append(f"- {prio}: {result.by_priority[prio]}")

        lines.extend(["", "---", "", "## Histórias", ""])

        # Group by epic
        by_epic: dict[str, list[UserStory]] = {}
        for story in result.stories:
            epic = story.epic or "Other"
            if epic not in by_epic:
                by_epic[epic] = []
            by_epic[epic].append(story)

        for epic, stories in sorted(by_epic.items()):
            lines.extend([f"### {epic}", ""])

            for story in stories:
                lines.extend([
                    f"#### [{story.story_id}] {story.title}",
                    "",
                    f"**Obrigação:** {story.obligation_id}",
                    f"**Prioridade:** {story.priority} | **Points:** {story.story_points}",
                    "",
                    f"**Como** {story.as_a},",
                    f"**Eu quero** {story.i_want},",
                    f"**Para que** {story.so_that}.",
                    "",
                    "**Critérios de Aceite:**",
                    "",
                ])

                for i, ac in enumerate(story.acceptance_criteria, 1):
                    lines.append(f"{i}. {ac}")

                lines.extend([
                    "",
                    f"**Labels:** {', '.join(story.labels)}",
                    "",
                    "---",
                    "",
                ])

        return "\n".join(lines)

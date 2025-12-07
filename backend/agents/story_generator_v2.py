"""User Story Generator V2 - Complete format for development teams.

Generates detailed stories with:
- Description (Objetivo, Como, Preciso, Para)
- Main Flow (numbered steps)
- Sequence Diagrams (PNG via Kroki)
- BDD Scenarios (Given/When/Then)
- Functional Requirements (RFxxx)
- Non-Functional Requirements (RNFxxx)
- Acceptance Criteria (CAxxx)
"""

import json
import httpx
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import structlog

logger = structlog.get_logger()


@dataclass
class Scenario:
    """BDD Scenario."""

    name: str
    given: str
    when: str
    then: str


@dataclass
class FunctionalRequirement:
    """Functional Requirement."""

    id: str  # RF001, RF002, etc.
    description: str


@dataclass
class NonFunctionalRequirement:
    """Non-Functional Requirement."""

    id: str  # RNF001, RNF002, etc.
    description: str
    category: str  # performance, security, usability, etc.


@dataclass
class AcceptanceCriteria:
    """Acceptance Criteria."""

    id: str  # CA001, CA002, etc.
    description: str


@dataclass
class DetailedUserStory:
    """Complete User Story for development teams."""

    # Identifiers
    story_id: str
    obligation_id: str
    title: str

    # Description block
    objetivo: str
    como: str  # Role
    preciso: str  # Need
    para: str  # Benefit

    # Flow
    fluxo_principal: list[str]
    fluxo_alternativo: list[str] = field(default_factory=list)

    # BDD Scenarios
    cenarios: list[Scenario] = field(default_factory=list)

    # Requirements
    requisitos_funcionais: list[FunctionalRequirement] = field(default_factory=list)
    requisitos_nao_funcionais: list[NonFunctionalRequirement] = field(default_factory=list)

    # Acceptance
    criterios_aceitacao: list[AcceptanceCriteria] = field(default_factory=list)

    # Metadata
    priority: str = "MEDIUM"
    story_points: int = 3
    epic: str = ""
    labels: list[str] = field(default_factory=list)

    # Legal reference
    artigo_referencia: str = ""
    fonte_legal: str = ""


@dataclass
class StoryGenerationResultV2:
    """Result of story generation V2."""

    total_obligations: int
    total_stories: int
    stories: list[DetailedUserStory]
    by_epic: dict[str, int]
    by_priority: dict[str, int]
    total_requirements: int
    total_rfs: int = 0  # Total Requisitos Funcionais
    total_rnfs: int = 0  # Total Requisitos Não-Funcionais
    total_cas: int = 0  # Total Critérios de Aceitação
    total_story_points: int = 0


class StoryGeneratorV2:
    """Generates detailed user stories from legal obligations."""

    # Role mapping based on obligation type
    ROLE_MAP = {
        "IMPLEMENTACAO": "Administrador do Sistema",
        "PROCEDIMENTO": "Fiscal de Contrato",
        "VEDACAO": "Gestor de Licitações",
        "AUTORIZACAO": "Autoridade Competente",
    }

    # Epic mapping based on affected systems
    EPIC_MAP = {
        "contratos": "Gestão de Contratos",
        "fiscalizacao": "Fiscalização de Contratos",
        "licitacoes": "Gestão de Licitações",
        "cadastro_fornecedores": "Cadastro de Fornecedores",
        "penalidades": "Sanções e Penalidades",
        "publicacao": "Publicações Legais",
        "recebimento": "Recebimento de Bens/Serviços",
        "pagamentos": "Gestão de Pagamentos",
        "editais": "Elaboração de Editais",
        "termo_referencia": "Termo de Referência",
        "empenhos": "Gestão de Empenhos",
    }

    # Story points estimation
    POINTS_MAP = {
        "CRITICAL": 13,
        "HIGH": 8,
        "MEDIUM": 5,
        "LOW": 3,
    }

    def __init__(self):
        """Initialize generator."""
        self._story_counter = 0
        self._rf_counter = 0
        self._rnf_counter = 0
        self._ca_counter = 0

    def _reset_counters(self):
        """Reset requirement counters for each story."""
        self._rf_counter = 0
        self._rnf_counter = 0
        self._ca_counter = 0

    def _next_rf_id(self) -> str:
        """Generate next RF ID."""
        self._rf_counter += 1
        return f"RF{self._rf_counter:03d}"

    def _next_rnf_id(self) -> str:
        """Generate next RNF ID."""
        self._rnf_counter += 1
        return f"RNF{self._rnf_counter:03d}"

    def _next_ca_id(self) -> str:
        """Generate next CA ID."""
        self._ca_counter += 1
        return f"CA{self._ca_counter:03d}"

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
        return self.ROLE_MAP.get(tipo, "Usuário do Sistema")

    def _generate_objetivo(self, obligation: dict) -> str:
        """Generate objective from obligation."""
        tipo = obligation.get("tipo", "")
        descricao = obligation.get("descricao", "")

        if tipo == "IMPLEMENTACAO":
            return f"Implementar funcionalidade para {descricao[:200]}"
        elif tipo == "PROCEDIMENTO":
            return f"Estabelecer procedimento para {descricao[:200]}"
        elif tipo == "VEDACAO":
            return f"Implementar controle para impedir {descricao[:200]}"
        elif tipo == "AUTORIZACAO":
            return f"Implementar fluxo de autorização para {descricao[:200]}"
        else:
            return f"Atender requisito legal: {descricao[:200]}"

    def _generate_preciso(self, obligation: dict) -> str:
        """Generate 'Preciso' (need) statement."""
        tipo = obligation.get("tipo", "")
        sistemas = obligation.get("sistemas_afetados", [])

        sistemas_str = ", ".join(sistemas[:3]) if sistemas else "sistema"

        if tipo == "IMPLEMENTACAO":
            return f"Ter acesso a funcionalidade no módulo de {sistemas_str}"
        elif tipo == "PROCEDIMENTO":
            return f"Seguir fluxo estruturado no módulo de {sistemas_str}"
        elif tipo == "VEDACAO":
            return f"Ser impedido de realizar ações vedadas no módulo de {sistemas_str}"
        elif tipo == "AUTORIZACAO":
            return f"Solicitar e obter autorização através do módulo de {sistemas_str}"
        else:
            return f"Utilizar funcionalidade no módulo de {sistemas_str}"

    def _generate_para(self, obligation: dict) -> str:
        """Generate 'Para' (benefit) statement."""
        artigo = obligation.get("artigo_referencia", "")
        fonte = obligation.get("fonte_doc", "")

        return f"Garantir conformidade com {artigo} da {fonte} e evitar sanções legais"

    def _generate_fluxo_principal(self, obligation: dict) -> list[str]:
        """Generate main flow steps."""
        tipo = obligation.get("tipo", "")
        sistemas = obligation.get("sistemas_afetados", [])

        modulo = sistemas[0] if sistemas else "sistema"

        fluxo = [
            f"O usuário acessa o módulo de {modulo}.",
        ]

        if tipo == "IMPLEMENTACAO":
            fluxo.extend([
                "O sistema exibe a tela principal com as opções disponíveis.",
                "O usuário seleciona a funcionalidade desejada.",
                "O sistema exibe formulário com os campos obrigatórios.",
                "O usuário preenche os campos conforme requisitos legais.",
                "O usuário clica em 'Salvar'.",
                "O sistema valida os dados preenchidos.",
                "O sistema salva o registro e gera identificador único.",
                "O sistema exibe mensagem de sucesso.",
            ])
        elif tipo == "PROCEDIMENTO":
            fluxo.extend([
                "O sistema exibe o fluxo de trabalho a ser seguido.",
                "O usuário inicia o procedimento clicando em 'Iniciar'.",
                "O sistema apresenta as etapas sequenciais do procedimento.",
                "O usuário executa cada etapa conforme orientações do sistema.",
                "O sistema valida a conclusão de cada etapa antes de avançar.",
                "Ao concluir todas as etapas, o sistema finaliza o procedimento.",
                "O sistema gera registro de conclusão com data/hora e responsável.",
            ])
        elif tipo == "VEDACAO":
            fluxo.extend([
                "O usuário tenta executar uma ação no sistema.",
                "O sistema verifica se a ação está dentro das permissões do usuário.",
                "O sistema verifica se a ação viola alguma vedação legal.",
                "Se vedação detectada, o sistema bloqueia a ação.",
                "O sistema exibe mensagem explicando a vedação e a base legal.",
                "O sistema registra a tentativa no log de auditoria.",
            ])
        elif tipo == "AUTORIZACAO":
            fluxo.extend([
                "O usuário solicita autorização para executar a ação.",
                "O sistema verifica os pré-requisitos para a solicitação.",
                "O sistema encaminha solicitação para autoridade competente.",
                "A autoridade competente analisa a solicitação.",
                "A autoridade registra parecer (aprovado/rejeitado) com justificativa.",
                "O sistema notifica o solicitante sobre a decisão.",
                "Se aprovado, o sistema libera a execução da ação.",
            ])

        return fluxo

    def _generate_cenarios(self, obligation: dict) -> list[Scenario]:
        """Generate BDD scenarios."""
        tipo = obligation.get("tipo", "")
        cenarios = []

        # Success scenario
        if tipo == "IMPLEMENTACAO":
            cenarios.append(Scenario(
                name="Cadastro realizado com sucesso",
                given="que o usuário preencheu todos os campos obrigatórios corretamente",
                when="clicar em 'Salvar'",
                then="o sistema deve salvar o registro, gerar ID único e exibir mensagem de sucesso",
            ))
            cenarios.append(Scenario(
                name="Validação de campos obrigatórios",
                given="que o usuário não preencheu todos os campos obrigatórios",
                when="clicar em 'Salvar'",
                then="o sistema deve exibir mensagem de erro indicando os campos pendentes",
            ))
            cenarios.append(Scenario(
                name="Edição de registro existente",
                given="que existe um registro cadastrado no sistema",
                when="o usuário alterar os campos editáveis e clicar em 'Salvar'",
                then="o sistema deve atualizar o registro e exibir mensagem de sucesso",
            ))
        elif tipo == "PROCEDIMENTO":
            cenarios.append(Scenario(
                name="Procedimento concluído com sucesso",
                given="que o usuário iniciou o procedimento",
                when="completar todas as etapas obrigatórias",
                then="o sistema deve finalizar o procedimento e gerar comprovante",
            ))
            cenarios.append(Scenario(
                name="Etapa não concluída",
                given="que o usuário está em uma etapa do procedimento",
                when="tentar avançar sem completar os requisitos da etapa",
                then="o sistema deve bloquear o avanço e informar os requisitos pendentes",
            ))
        elif tipo == "VEDACAO":
            cenarios.append(Scenario(
                name="Ação vedada bloqueada",
                given="que existe uma vedação legal para determinada ação",
                when="o usuário tentar executar a ação vedada",
                then="o sistema deve bloquear a ação e exibir a base legal da vedação",
            ))
            cenarios.append(Scenario(
                name="Registro de tentativa de violação",
                given="que uma ação vedada foi tentada",
                when="o sistema bloquear a ação",
                then="deve registrar a tentativa no log de auditoria com usuário, data/hora e ação tentada",
            ))
        elif tipo == "AUTORIZACAO":
            cenarios.append(Scenario(
                name="Autorização aprovada",
                given="que o usuário solicitou autorização e os requisitos foram atendidos",
                when="a autoridade competente aprovar a solicitação",
                then="o sistema deve liberar a ação e notificar o solicitante",
            ))
            cenarios.append(Scenario(
                name="Autorização rejeitada",
                given="que o usuário solicitou autorização",
                when="a autoridade competente rejeitar a solicitação",
                then="o sistema deve manter o bloqueio e notificar o solicitante com a justificativa",
            ))

        return cenarios

    def _generate_requisitos_funcionais(self, obligation: dict) -> list[FunctionalRequirement]:
        """Generate functional requirements."""
        tipo = obligation.get("tipo", "")
        sistemas = obligation.get("sistemas_afetados", [])
        artigo = obligation.get("artigo_referencia", "")

        rfs = []

        # Base RF from obligation
        rfs.append(FunctionalRequirement(
            id=self._next_rf_id(),
            description=f"O sistema deve implementar a funcionalidade conforme {artigo}.",
        ))

        if tipo == "IMPLEMENTACAO":
            rfs.extend([
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve validar todos os campos obrigatórios antes de salvar.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve gerar identificador único automaticamente ao salvar.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve permitir consulta e edição de registros existentes.",
                ),
            ])
        elif tipo == "PROCEDIMENTO":
            rfs.extend([
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve exibir as etapas do procedimento de forma sequencial.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve validar a conclusão de cada etapa antes de permitir avanço.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve registrar data/hora e responsável em cada etapa.",
                ),
            ])
        elif tipo == "VEDACAO":
            rfs.extend([
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve bloquear ações que violem vedações legais.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve exibir a base legal quando uma ação for bloqueada.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve registrar tentativas de violação no log de auditoria.",
                ),
            ])
        elif tipo == "AUTORIZACAO":
            rfs.extend([
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve encaminhar solicitações para autoridade competente.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve permitir registro de parecer com justificativa.",
                ),
                FunctionalRequirement(
                    id=self._next_rf_id(),
                    description="O sistema deve notificar solicitante sobre a decisão.",
                ),
            ])

        return rfs

    def _generate_requisitos_nao_funcionais(self, obligation: dict) -> list[NonFunctionalRequirement]:
        """Generate non-functional requirements."""
        rnfs = [
            NonFunctionalRequirement(
                id=self._next_rnf_id(),
                description="O layout deve seguir o padrão visual do sistema.",
                category="usabilidade",
            ),
            NonFunctionalRequirement(
                id=self._next_rnf_id(),
                description="O tempo de resposta não deve exceder 3 segundos.",
                category="performance",
            ),
            NonFunctionalRequirement(
                id=self._next_rnf_id(),
                description="Todas as ações devem ser registradas no log de auditoria.",
                category="auditoria",
            ),
            NonFunctionalRequirement(
                id=self._next_rnf_id(),
                description="O acesso deve respeitar o perfil de permissões do usuário.",
                category="seguranca",
            ),
        ]

        # Add compliance NFR
        artigo = obligation.get("artigo_referencia", "")
        fonte = obligation.get("fonte_doc", "")
        if artigo and fonte:
            rnfs.append(NonFunctionalRequirement(
                id=self._next_rnf_id(),
                description=f"A funcionalidade deve estar em conformidade com {artigo} da {fonte}.",
                category="compliance",
            ))

        return rnfs

    def _generate_criterios_aceitacao(self, obligation: dict) -> list[AcceptanceCriteria]:
        """Generate acceptance criteria."""
        tipo = obligation.get("tipo", "")

        cas = [
            AcceptanceCriteria(
                id=self._next_ca_id(),
                description="O sistema deve exibir todos os campos e layout conforme especificado.",
            ),
        ]

        if tipo == "IMPLEMENTACAO":
            cas.extend([
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve permitir inserção de novos registros.",
                ),
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve validar campos obrigatórios e exibir mensagens de erro claras.",
                ),
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve permitir edição de registros conforme regras de negócio.",
                ),
            ])
        elif tipo == "PROCEDIMENTO":
            cas.extend([
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve guiar o usuário através de todas as etapas do procedimento.",
                ),
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve gerar comprovante ao final do procedimento.",
                ),
            ])
        elif tipo == "VEDACAO":
            cas.extend([
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve bloquear efetivamente todas as ações vedadas.",
                ),
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve exibir mensagem clara com a base legal da vedação.",
                ),
            ])
        elif tipo == "AUTORIZACAO":
            cas.extend([
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve permitir solicitação de autorização.",
                ),
                AcceptanceCriteria(
                    id=self._next_ca_id(),
                    description="O sistema deve notificar todas as partes envolvidas.",
                ),
            ])

        return cas

    def _generate_labels(self, obligation: dict) -> list[str]:
        """Generate labels for the story."""
        labels = ["compliance", "lei-14133"]

        tipo = obligation.get("tipo", "")
        if tipo:
            labels.append(tipo.lower())

        priority = obligation.get("prioridade", "")
        if priority == "CRITICAL":
            labels.append("critical")
        elif priority == "HIGH":
            labels.append("high-priority")

        return labels

    def generate_story(self, obligation: dict) -> DetailedUserStory:
        """Generate a detailed user story from an obligation."""
        self._reset_counters()

        tipo = obligation.get("tipo", "IMPLEMENTACAO")
        sistemas = obligation.get("sistemas_afetados", [])
        priority = obligation.get("prioridade", "MEDIUM")

        titulo = obligation.get("titulo") or obligation.get("descricao", "")

        story = DetailedUserStory(
            story_id=self._generate_story_id(),
            obligation_id=obligation.get("obrigacao_id", "?"),
            title=titulo,
            objetivo=self._generate_objetivo(obligation),
            como=self._determine_role(tipo),
            preciso=self._generate_preciso(obligation),
            para=self._generate_para(obligation),
            fluxo_principal=self._generate_fluxo_principal(obligation),
            cenarios=self._generate_cenarios(obligation),
            requisitos_funcionais=self._generate_requisitos_funcionais(obligation),
            requisitos_nao_funcionais=self._generate_requisitos_nao_funcionais(obligation),
            criterios_aceitacao=self._generate_criterios_aceitacao(obligation),
            priority=priority,
            story_points=self.POINTS_MAP.get(priority, 5),
            epic=self._determine_epic(sistemas),
            labels=self._generate_labels(obligation),
            artigo_referencia=obligation.get("artigo_referencia", ""),
            fonte_legal=obligation.get("fonte_doc", ""),
        )

        return story

    def generate_all(self, obligations: list[dict]) -> StoryGenerationResultV2:
        """Generate stories for all obligations."""
        stories: list[DetailedUserStory] = []
        by_epic: dict[str, int] = {}
        by_priority: dict[str, int] = {}
        total_reqs = 0
        total_rfs = 0
        total_rnfs = 0
        total_cas = 0
        total_story_points = 0

        for obr in obligations:
            story = self.generate_story(obr)
            stories.append(story)

            by_epic[story.epic] = by_epic.get(story.epic, 0) + 1
            by_priority[story.priority] = by_priority.get(story.priority, 0) + 1
            total_rfs += len(story.requisitos_funcionais)
            total_rnfs += len(story.requisitos_nao_funcionais)
            total_cas += len(story.criterios_aceitacao)
            total_story_points += story.story_points
            total_reqs += len(story.requisitos_funcionais) + len(story.requisitos_nao_funcionais)

        logger.info(
            "Story generation V2 complete",
            total_obligations=len(obligations),
            total_stories=len(stories),
            total_requirements=total_reqs,
        )

        return StoryGenerationResultV2(
            total_obligations=len(obligations),
            total_stories=len(stories),
            stories=stories,
            by_epic=by_epic,
            by_priority=by_priority,
            total_requirements=total_reqs,
            total_rfs=total_rfs,
            total_rnfs=total_rnfs,
            total_cas=total_cas,
            total_story_points=total_story_points,
        )

    def to_markdown(self, result: StoryGenerationResultV2, diagrams_dir: Optional[Path] = None) -> str:
        """Convert result to detailed Markdown format.

        Args:
            result: Story generation result
            diagrams_dir: Directory to save rendered PNG diagrams. If provided,
                         diagrams are rendered via Kroki and saved as PNG files.
                         If None, inline PlantUML code is used.
        """
        # Create diagrams directory if provided
        if diagrams_dir:
            diagrams_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Rendering diagrams to PNG", diagrams_dir=str(diagrams_dir))

        lines = [
            "# Especificação de Requisitos - Lei 14.133/2021",
            "",
            "## Sumário Executivo",
            "",
            f"- **Total de User Stories:** {result.total_stories}",
            f"- **Total de Story Points:** {sum(s.story_points for s in result.stories)}",
            f"- **Total de Requisitos:** {result.total_requirements}",
            "",
            "### Por Epic",
            "",
        ]

        for epic, count in sorted(result.by_epic.items(), key=lambda x: -x[1]):
            lines.append(f"| {epic} | {count} |")

        lines.extend(["", "---", ""])

        # Group by epic
        by_epic: dict[str, list[DetailedUserStory]] = {}
        for story in result.stories:
            if story.epic not in by_epic:
                by_epic[story.epic] = []
            by_epic[story.epic].append(story)

        rendered_count = 0
        for epic, stories in sorted(by_epic.items()):
            lines.extend([f"# {epic}", ""])

            for story in stories:
                lines.extend(self._story_to_markdown(story, diagrams_dir))
                rendered_count += 1

        if diagrams_dir:
            logger.info("Diagrams rendered", count=rendered_count)

        return "\n".join(lines)

    def _generate_sequence_puml(self, story: DetailedUserStory) -> str:
        """Generate PlantUML sequence diagram code for the story flow."""
        # Map role to actor type
        actor_map = {
            "Administrador do Sistema": "Admin",
            "Fiscal de Contrato": "Fiscal",
            "Gestor de Licitações": "Gestor",
            "Autoridade Competente": "Autoridade",
        }
        actor = actor_map.get(story.como, "Usuario")

        # Build sequence diagram with full title
        lines = [
            "@startuml",
            f"title {story.story_id}: {story.title}",
            "skinparam sequenceMessageAlign center",
            "",
            f'actor "{story.como}" as {actor}',
            'participant "Sistema" as Sistema',
            'database "Base de Dados" as DB',
            "",
        ]

        # Convert flow steps to sequence messages
        for i, step in enumerate(story.fluxo_principal, 1):
            step_lower = step.lower()

            if "usuário" in step_lower or "acessa" in step_lower or "seleciona" in step_lower or "preenche" in step_lower or "clica" in step_lower:
                lines.append(f'{actor} -> Sistema: {i}. {step[:60]}')
            elif "sistema" in step_lower and ("salva" in step_lower or "registra" in step_lower or "grava" in step_lower):
                lines.append(f'Sistema -> DB: {i}. {step[:60]}')
                lines.append(f'DB --> Sistema: Confirmação')
            elif "sistema" in step_lower and ("valida" in step_lower or "verifica" in step_lower):
                lines.append(f'Sistema -> Sistema: {i}. {step[:60]}')
            elif "sistema" in step_lower and ("exibe" in step_lower or "retorna" in step_lower or "apresenta" in step_lower):
                lines.append(f'Sistema --> {actor}: {i}. {step[:60]}')
            elif "sistema" in step_lower and ("notifica" in step_lower or "envia" in step_lower):
                lines.append(f'Sistema --> {actor}: {i}. {step[:60]}')
            elif "sistema" in step_lower and "bloqueia" in step_lower:
                lines.append(f'Sistema -[#red]-> {actor}: {i}. {step[:60]}')
            elif "autoridade" in step_lower or "aprova" in step_lower:
                lines.append(f'{actor} -> Sistema: {i}. {step[:60]}')
            else:
                # Default: user action
                lines.append(f'{actor} -> Sistema: {i}. {step[:60]}')

        lines.extend([
            "",
            "@enduml",
        ])

        return "\n".join(lines)

    def _render_diagram_to_png(self, puml_code: str, output_path: Path) -> bool:
        """Render PlantUML diagram to PNG via Kroki."""
        try:
            response = httpx.post(
                "https://kroki.io/plantuml/png",
                content=puml_code.encode("utf-8"),
                headers={"Content-Type": "text/plain"},
                timeout=30.0,
            )
            if response.status_code == 200 and len(response.content) > 100:
                output_path.write_bytes(response.content)
                return True
            else:
                logger.warning(
                    "Failed to render diagram",
                    status=response.status_code,
                    size=len(response.content),
                )
                return False
        except Exception as e:
            logger.error("Kroki render error", error=str(e))
            return False

    def _story_to_markdown(self, story: DetailedUserStory, diagrams_dir: Optional[Path] = None) -> list[str]:
        """Convert single story to Markdown."""
        lines = [
            f"## [{story.story_id}] {story.title}",
            "",
            f"**Obrigação:** {story.obligation_id} | **Prioridade:** {story.priority} | **Points:** {story.story_points}",
            f"**Base Legal:** {story.artigo_referencia} - {story.fonte_legal}",
            "",
            "---",
            "",
            "### Descrição",
            "",
            f"**Objetivo:** {story.objetivo}",
            "",
            f"**Como:** {story.como}",
            f"**Preciso:** {story.preciso}",
            f"**Para:** {story.para}",
            "",
            "---",
            "",
            "### Diagrama de Sequência",
            "",
        ]

        # Generate and render diagram
        if diagrams_dir:
            diagram_file = f"seq-{story.story_id.lower().replace('-', '_')}.png"
            diagram_path = diagrams_dir / diagram_file
            puml_code = self._generate_sequence_puml(story)

            if self._render_diagram_to_png(puml_code, diagram_path):
                # Reference rendered PNG (relative path from data/)
                lines.append(f"![Diagrama de Sequência {story.story_id}](diagrams/{diagram_file})")
            else:
                # Fallback to inline PlantUML code
                lines.extend([
                    "```plantuml",
                    puml_code,
                    "```",
                ])
        else:
            # No diagrams_dir, use inline PlantUML
            lines.extend([
                "```plantuml",
                self._generate_sequence_puml(story),
                "```",
            ])

        lines.extend([
            "",
            "---",
            "",
            "### Fluxo Principal",
            "",
        ])

        for i, step in enumerate(story.fluxo_principal, 1):
            lines.append(f"{i}. {step}")

        lines.extend(["", "---", "", "### Cenários", ""])

        for cenario in story.cenarios:
            lines.extend([
                f"**{cenario.name}**",
                "",
                f"- **Dado** {cenario.given}",
                f"- **Quando** {cenario.when}",
                f"- **Então** {cenario.then}",
                "",
            ])

        lines.extend(["---", "", "### Requisitos Funcionais", ""])

        for rf in story.requisitos_funcionais:
            lines.append(f"- **{rf.id}:** {rf.description}")

        lines.extend(["", "### Requisitos Não Funcionais", ""])

        for rnf in story.requisitos_nao_funcionais:
            lines.append(f"- **{rnf.id}:** {rnf.description} *({rnf.category})*")

        lines.extend(["", "### Critérios de Aceitação", ""])

        for ca in story.criterios_aceitacao:
            lines.append(f"- **{ca.id}:** {ca.description}")

        lines.extend([
            "",
            f"**Labels:** `{', '.join(story.labels)}`",
            "",
            "---",
            "",
        ])

        return lines

    def to_dict(self, result: StoryGenerationResultV2) -> dict:
        """Convert result to dictionary."""
        return {
            "summary": {
                "total_obligations": result.total_obligations,
                "total_stories": result.total_stories,
                "total_requirements": result.total_requirements,
                "total_story_points": sum(s.story_points for s in result.stories),
                "by_epic": result.by_epic,
                "by_priority": result.by_priority,
            },
            "stories": [
                {
                    "story_id": s.story_id,
                    "obligation_id": s.obligation_id,
                    "title": s.title,
                    "priority": s.priority,
                    "story_points": s.story_points,
                    "epic": s.epic,
                    "labels": s.labels,
                    "descricao": {
                        "objetivo": s.objetivo,
                        "como": s.como,
                        "preciso": s.preciso,
                        "para": s.para,
                    },
                    "fluxo_principal": s.fluxo_principal,
                    "cenarios": [
                        {
                            "name": c.name,
                            "given": c.given,
                            "when": c.when,
                            "then": c.then,
                        }
                        for c in s.cenarios
                    ],
                    "requisitos_funcionais": [
                        {"id": rf.id, "description": rf.description}
                        for rf in s.requisitos_funcionais
                    ],
                    "requisitos_nao_funcionais": [
                        {"id": rnf.id, "description": rnf.description, "category": rnf.category}
                        for rnf in s.requisitos_nao_funcionais
                    ],
                    "criterios_aceitacao": [
                        {"id": ca.id, "description": ca.description}
                        for ca in s.criterios_aceitacao
                    ],
                    "base_legal": {
                        "artigo": s.artigo_referencia,
                        "fonte": s.fonte_legal,
                    },
                }
                for s in result.stories
            ],
        }

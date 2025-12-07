"""Test Cases Generator - Generate TC documents from obligations.

Produces structured test cases with:
- Test Case ID (TC001, TC002...)
- Test Type (functional, integration, regression)
- Preconditions
- Test Steps
- Expected Results
- Test Data
"""

from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger()


@dataclass
class TestStep:
    """Single test step."""

    step_number: int
    action: str
    expected_result: str


@dataclass
class TestCase:
    """Test Case specification."""

    id: str  # TC001, TC002...
    name: str
    test_type: str  # functional, integration, regression, security
    priority: str
    preconditions: list[str]
    steps: list[TestStep]
    postconditions: list[str]
    test_data: dict[str, str]
    obligation_id: str
    story_id: str
    requirement_ids: list[str]  # RF001, RF002...


@dataclass
class TestCasesResult:
    """Result of test case generation."""

    total: int
    test_cases: list[TestCase]
    by_type: dict[str, int]
    by_priority: dict[str, int]
    coverage: float  # % of obligations with tests


class TestCasesGenerator:
    """Generates test cases from legal obligations."""

    def __init__(self):
        self._counter = 0
        self._story_counter = 0

    def _next_tc_id(self) -> str:
        self._counter += 1
        return f"TC{self._counter:03d}"

    def _next_story_id(self) -> str:
        self._story_counter += 1
        return f"US-{self._story_counter:04d}"

    def _determine_test_type(self, obligation: dict) -> str:
        """Determine test type based on obligation."""
        tipo = obligation.get("tipo", "")
        if tipo == "VEDACAO":
            return "security"
        elif tipo == "AUTORIZACAO":
            return "integration"
        else:
            return "functional"

    def _generate_preconditions(self, obligation: dict) -> list[str]:
        """Generate test preconditions."""
        sistemas = obligation.get("sistemas_afetados", [])
        modulo = sistemas[0] if sistemas else "sistema"

        return [
            "Usuário autenticado no sistema",
            f"Usuário com permissão de acesso ao módulo de {modulo}",
            "Ambiente de teste configurado",
            "Dados de teste disponíveis",
        ]

    def _generate_steps(self, obligation: dict) -> list[TestStep]:
        """Generate test steps."""
        tipo = obligation.get("tipo", "")
        sistemas = obligation.get("sistemas_afetados", [])
        modulo = sistemas[0] if sistemas else "sistema"

        steps = []

        if tipo == "IMPLEMENTACAO":
            steps = [
                TestStep(1, f"Acessar o módulo de {modulo}", "Sistema exibe tela principal"),
                TestStep(2, "Clicar em 'Novo' para criar registro", "Sistema exibe formulário de cadastro"),
                TestStep(3, "Preencher campos obrigatórios com dados válidos", "Campos preenchidos sem erro"),
                TestStep(4, "Clicar em 'Salvar'", "Sistema valida e salva registro"),
                TestStep(5, "Verificar mensagem de sucesso", "Mensagem 'Registro salvo com sucesso' exibida"),
                TestStep(6, "Verificar registro na listagem", "Registro aparece na lista com ID gerado"),
            ]
        elif tipo == "PROCEDIMENTO":
            steps = [
                TestStep(1, f"Acessar o módulo de {modulo}", "Sistema exibe tela do procedimento"),
                TestStep(2, "Clicar em 'Iniciar Procedimento'", "Sistema inicia fluxo de trabalho"),
                TestStep(3, "Completar etapa 1 do procedimento", "Sistema valida e libera próxima etapa"),
                TestStep(4, "Completar etapas subsequentes", "Sistema avança nas etapas"),
                TestStep(5, "Finalizar procedimento", "Sistema gera comprovante de conclusão"),
            ]
        elif tipo == "VEDACAO":
            steps = [
                TestStep(1, f"Acessar o módulo de {modulo}", "Sistema exibe tela principal"),
                TestStep(2, "Tentar executar ação vedada", "Sistema bloqueia a ação"),
                TestStep(3, "Verificar mensagem de bloqueio", "Mensagem com base legal exibida"),
                TestStep(4, "Verificar log de auditoria", "Tentativa registrada no log"),
            ]
        elif tipo == "AUTORIZACAO":
            steps = [
                TestStep(1, f"Acessar o módulo de {modulo}", "Sistema exibe tela principal"),
                TestStep(2, "Solicitar ação que requer autorização", "Sistema identifica necessidade"),
                TestStep(3, "Verificar solicitação criada", "Solicitação encaminhada para aprovador"),
                TestStep(4, "Aprovar solicitação (como aprovador)", "Sistema libera a ação"),
                TestStep(5, "Executar ação autorizada", "Ação executada com sucesso"),
            ]

        return steps

    def _generate_test_data(self, obligation: dict) -> dict[str, str]:
        """Generate test data suggestions."""
        return {
            "usuario_teste": "usuario.teste@org.gov.br",
            "perfil": "Fiscal de Contrato",
            "data_teste": "2025-01-15",
            "valor_teste": "R$ 10.000,00",
            "documento_teste": "DOC-2025-001",
        }

    def generate_test_cases(self, obligation: dict) -> list[TestCase]:
        """Generate test cases for an obligation (positive and negative)."""
        story_id = self._next_story_id()
        test_cases = []

        # Positive test case
        test_cases.append(TestCase(
            id=self._next_tc_id(),
            name=f"[Positivo] {obligation.get('titulo') or obligation.get('descricao', '')}",
            test_type=self._determine_test_type(obligation),
            priority=obligation.get("prioridade", "MEDIUM"),
            preconditions=self._generate_preconditions(obligation),
            steps=self._generate_steps(obligation),
            postconditions=["Sistema em estado consistente", "Dados de teste limpos"],
            test_data=self._generate_test_data(obligation),
            obligation_id=obligation.get("obrigacao_id", ""),
            story_id=story_id,
            requirement_ids=[f"RF{self._counter:03d}"],
        ))

        # Negative test case (validation)
        tipo = obligation.get("tipo", "")
        if tipo in ["IMPLEMENTACAO", "PROCEDIMENTO"]:
            sistemas = obligation.get("sistemas_afetados", [])
            modulo = sistemas[0] if sistemas else "sistema"

            test_cases.append(TestCase(
                id=self._next_tc_id(),
                name=f"[Negativo] Validação de campos obrigatórios",
                test_type="functional",
                priority="HIGH",
                preconditions=self._generate_preconditions(obligation),
                steps=[
                    TestStep(1, f"Acessar o módulo de {modulo}", "Sistema exibe formulário"),
                    TestStep(2, "Deixar campos obrigatórios em branco", "Campos vazios"),
                    TestStep(3, "Clicar em 'Salvar'", "Sistema bloqueia salvamento"),
                    TestStep(4, "Verificar mensagens de erro", "Mensagens indicam campos pendentes"),
                ],
                postconditions=["Registro não foi salvo", "Sistema em estado consistente"],
                test_data={},
                obligation_id=obligation.get("obrigacao_id", ""),
                story_id=story_id,
                requirement_ids=[f"RF{self._counter:03d}"],
            ))

        return test_cases

    def generate_all(self, obligations: list[dict]) -> TestCasesResult:
        """Generate test cases for all obligations."""
        all_tests = []
        for obr in obligations:
            all_tests.extend(self.generate_test_cases(obr))

        by_type = {}
        by_priority = {}
        for tc in all_tests:
            by_type[tc.test_type] = by_type.get(tc.test_type, 0) + 1
            by_priority[tc.priority] = by_priority.get(tc.priority, 0) + 1

        logger.info("Test cases generated", total=len(all_tests))

        return TestCasesResult(
            total=len(all_tests),
            test_cases=all_tests,
            by_type=by_type,
            by_priority=by_priority,
            coverage=100.0,  # All obligations have at least one test
        )

    def to_markdown(self, result: TestCasesResult) -> str:
        """Convert to Markdown format."""
        lines = [
            "# Plano de Testes - Lei 14.133/2021",
            "",
            "## Sumário",
            "",
            f"- **Total de Casos de Teste:** {result.total}",
            f"- **Cobertura:** {result.coverage:.0f}%",
            "",
            "### Por Tipo",
            "",
        ]

        for t, count in sorted(result.by_type.items(), key=lambda x: -x[1]):
            lines.append(f"| {t.title()} | {count} |")

        lines.extend(["", "---", ""])

        for tc in result.test_cases:
            lines.extend([
                f"## {tc.id}: {tc.name}",
                "",
                f"**Tipo:** {tc.test_type} | **Prioridade:** {tc.priority}",
                f"**Obrigação:** {tc.obligation_id} | **Story:** {tc.story_id}",
                "",
                "### Pré-condições",
                "",
            ])

            for pre in tc.preconditions:
                lines.append(f"- {pre}")

            lines.extend(["", "### Passos", "", "| # | Ação | Resultado Esperado |", "|---|------|-------------------|"])

            for step in tc.steps:
                lines.append(f"| {step.step_number} | {step.action} | {step.expected_result} |")

            lines.extend(["", "### Pós-condições", ""])

            for post in tc.postconditions:
                lines.append(f"- {post}")

            if tc.test_data:
                lines.extend(["", "### Dados de Teste", ""])
                for k, v in tc.test_data.items():
                    lines.append(f"- **{k}:** {v}")

            lines.extend(["", "---", ""])

        return "\n".join(lines)

    def to_dict(self, result: TestCasesResult) -> dict:
        """Convert to dictionary."""
        return {
            "summary": {
                "total": result.total,
                "by_type": result.by_type,
                "by_priority": result.by_priority,
                "coverage": result.coverage,
            },
            "test_cases": [
                {
                    "id": tc.id,
                    "name": tc.name,
                    "test_type": tc.test_type,
                    "priority": tc.priority,
                    "preconditions": tc.preconditions,
                    "steps": [
                        {"step": s.step_number, "action": s.action, "expected": s.expected_result}
                        for s in tc.steps
                    ],
                    "postconditions": tc.postconditions,
                    "test_data": tc.test_data,
                    "obligation_id": tc.obligation_id,
                    "story_id": tc.story_id,
                    "requirement_ids": tc.requirement_ids,
                }
                for tc in result.test_cases
            ],
        }

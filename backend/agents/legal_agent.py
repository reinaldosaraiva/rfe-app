"""LEGAL_AGENT - Extract obligations from legal documents."""

import json
import os
from dataclasses import asdict, dataclass, field
from typing import Literal

import structlog

from ..agents.embedder import Embedder

log = structlog.get_logger()

ProviderType = Literal["ollama", "claude_code", "anthropic"]


@dataclass
class Obrigacao:
    """Extracted obligation from legal document."""

    obrigacao_id: str
    tipo: str  # IMPLEMENTACAO, PRAZO, VEDACAO, AUTORIZACAO, PROCEDIMENTO
    descricao: str
    prazo: str | None = None
    penalidade: str | None = None
    artigo_referencia: str = ""
    sistemas_afetados: list[str] = field(default_factory=list)
    prioridade: str = "MEDIUM"  # CRITICAL, HIGH, MEDIUM, LOW
    fonte_doc: str = ""
    confianca: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


class LegalAgent:
    """
    LEGAL_AGENT - Multi-provider legal document analyzer.

    Supports:
    - ollama: Local LLM via Ollama (free, ~85% accuracy)
    - claude_code: Claude CLI with Max subscription (free with Max, ~95% accuracy)
    - anthropic: Anthropic API with API key (paid per token)
    """

    EXTRACTION_PROMPT = """Você é um especialista em legislação de licitações e contratos administrativos brasileiros.

Analise o texto legal abaixo e extraia TODAS as obrigações concretas que impactam sistemas de gestão pública.

Para cada obrigação identificada, extraia:
1. tipo: IMPLEMENTACAO (novo campo/funcionalidade), PRAZO (deadline específico), VEDACAO (proibição), AUTORIZACAO (permissão), PROCEDIMENTO (processo obrigatório)
2. descricao: O que deve ser feito/implementado, em linguagem clara e objetiva
3. prazo: Data limite ou período (se especificado), formato "X dias" ou "YYYY-MM-DD"
4. penalidade: Consequência do não cumprimento (se mencionada)
5. artigo_referencia: Artigo/parágrafo/inciso de origem (ex: "Art. 5º, § 2º, III")
6. sistemas_afetados: Módulos do sistema impactados (contratos, licitacoes, pagamentos, fiscalizacao, etc)
7. prioridade: CRITICAL (segurança/repasse financeiro), HIGH (compliance obrigatório), MEDIUM (melhoria), LOW (opcional)
8. confianca: Score de 0.0 a 1.0 indicando certeza da extração

TEXTO LEGAL:
{context}

DOCUMENTO DE ORIGEM: {doc_info}

Responda APENAS com um JSON array válido. Exemplo:
[
  {{
    "tipo": "IMPLEMENTACAO",
    "descricao": "Sistema deve registrar data de assinatura do contrato",
    "prazo": null,
    "penalidade": "Nulidade do ato",
    "artigo_referencia": "Art. 89, § 1º",
    "sistemas_afetados": ["contratos"],
    "prioridade": "HIGH",
    "confianca": 0.95
  }}
]

Se não encontrar obrigações claras no texto, retorne um array vazio: []
"""

    def __init__(
        self,
        provider: ProviderType = "ollama",
        model: str | None = None,
        use_ollama: bool | None = None,  # Deprecated, for backward compat
    ):
        self.embedder = Embedder()

        # Backward compatibility
        if use_ollama is not None:
            provider = "ollama" if use_ollama else "anthropic"

        self.provider = provider
        self._provider_instance = None

        # Model defaults per provider
        self.model = model or self._default_model(provider)

        log.info(
            "legal_agent_initialized",
            provider=provider,
            model=self.model,
        )

    def _default_model(self, provider: ProviderType) -> str:
        """Get default model for provider."""
        defaults = {
            "ollama": os.getenv("OLLAMA_MODEL", "ministral-3:14b"),
            "claude_code": "opus",
            "anthropic": "claude-sonnet-4-20250514",
        }
        return defaults.get(provider, "ministral-3:14b")

    async def _call_ollama(self, prompt: str) -> str:
        """Call Ollama local LLM."""
        import httpx

        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 4096,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")

    async def _call_claude_code(self, prompt: str) -> str:
        """Call Claude via CLI (uses Max subscription)."""
        from ..providers.claude_code import ClaudeCodeProvider

        if self._provider_instance is None:
            self._provider_instance = ClaudeCodeProvider(
                model=self.model,
                timeout=180,
                max_tokens=4096,
            )

        response = await self._provider_instance.generate(prompt)

        if not response.success:
            raise RuntimeError(f"Claude Code error: {response.error}")

        return response.content

    async def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic API with Extended Thinking for better accuracy.

        Uses optimized configuration from settings:
        - model: claude-opus-4-5
        - max_tokens: 32000
        - thinking.budget_tokens: 16000

        Extended Thinking improves accuracy for complex legal analysis.
        See: https://docs.anthropic.com/en/docs/build-with-claude/extended-thinking
        """
        import httpx
        from ..config import settings, get_opus_api_payload

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not set")

        # Build payload with Extended Thinking
        messages = [{"role": "user", "content": prompt}]
        payload = get_opus_api_payload(messages)

        log.info(
            "anthropic_call_with_thinking",
            model=payload["model"],
            max_tokens=payload["max_tokens"],
            thinking_enabled=settings.OPUS_THINKING_ENABLED,
            thinking_budget=settings.OPUS_THINKING_BUDGET if settings.OPUS_THINKING_ENABLED else 0,
        )

        # Increased timeout for Extended Thinking (processing takes longer)
        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            # Extract text from response (skip thinking blocks)
            text_content = ""
            for block in data.get("content", []):
                if block.get("type") == "text":
                    text_content += block.get("text", "")

            return text_content

    async def _call_llm(self, prompt: str) -> str:
        """Call LLM based on configured provider."""
        if self.provider == "ollama":
            return await self._call_ollama(prompt)
        elif self.provider == "claude_code":
            return await self._call_claude_code(prompt)
        elif self.provider == "anthropic":
            return await self._call_anthropic(prompt)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def _parse_json_response(self, text: str) -> list[dict]:
        """Parse JSON from LLM response."""
        text = text.strip()

        # Handle markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            text = text[start:end].strip()

        # Find array bounds
        if "[" in text:
            start = text.find("[")
            end = text.rfind("]") + 1
            text = text[start:end]

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            log.error("json_parse_error", error=str(e), text=text[:200])
            return []

    async def analyze(
        self,
        query: str = "obrigações prazos penalidades procedimentos",
        doc_id: str | None = None,
        limit: int = 15,
    ) -> list[Obrigacao]:
        """
        Analyze documents and extract obligations.

        Args:
            query: Search query for relevant chunks
            doc_id: Filter by specific document ID
            limit: Number of chunks to analyze

        Returns:
            List of extracted obligations
        """
        log.info("analyzing_documents", query=query, doc_id=doc_id)

        # Search for relevant chunks
        results = self.embedder.search(query=query, limit=limit, doc_id=doc_id)

        if not results:
            log.warning("no_chunks_found", query=query)
            return []

        # Group by document
        docs = {}
        for r in results:
            d_id = r.get("doc_id", "unknown")
            if d_id not in docs:
                docs[d_id] = {
                    "chunks": [],
                    "doc_tipo": r.get("doc_tipo", ""),
                    "doc_numero": r.get("doc_numero", ""),
                }
            docs[d_id]["chunks"].append(r)

        all_obrigacoes = []

        for d_id, doc_data in docs.items():
            # Concatenate chunks
            context = "\n\n---\n\n".join([
                f"[{c.get('hierarquia', [])}]\n{c['texto']}"
                for c in doc_data["chunks"]
            ])

            doc_info = f"{doc_data['doc_tipo']} {doc_data['doc_numero']}"

            # Call LLM
            log.info(
                "calling_llm",
                provider=self.provider,
                model=self.model,
                doc_id=d_id,
                chunks=len(doc_data["chunks"]),
            )

            prompt = self.EXTRACTION_PROMPT.format(
                context=context,
                doc_info=doc_info,
            )

            try:
                response = await self._call_llm(prompt)
                items = self._parse_json_response(response)

                for i, item in enumerate(items):
                    obr = Obrigacao(
                        obrigacao_id=f"OBR-{d_id[:10]}-{i+1:03d}",
                        tipo=item.get("tipo", "PROCEDIMENTO"),
                        descricao=item.get("descricao", ""),
                        prazo=item.get("prazo"),
                        penalidade=item.get("penalidade"),
                        artigo_referencia=item.get("artigo_referencia", ""),
                        sistemas_afetados=item.get("sistemas_afetados", []),
                        prioridade=item.get("prioridade", "MEDIUM"),
                        fonte_doc=doc_info,
                        confianca=item.get("confianca", 0.8),
                    )
                    all_obrigacoes.append(obr)

                log.info(
                    "obligations_extracted",
                    doc_id=d_id,
                    count=len(items),
                )

            except Exception as e:
                log.error("llm_error", doc_id=d_id, error=str(e))

        log.info("analysis_complete", total_obligations=len(all_obrigacoes))
        return all_obrigacoes

    async def analyze_by_topic(self, topic: str) -> list[Obrigacao]:
        """Analyze documents for a specific topic."""
        queries = {
            "contratos": "contratos administrativos obrigações requisitos",
            "pagamentos": "pagamento liquidação prazo fatura",
            "fiscalizacao": "fiscal contrato obrigações deveres",
            "licitacao": "licitação modalidade procedimento",
            "reajuste": "reajuste repactuação preços índice",
            "locacao": "locação imóveis contratação dispensa",
        }

        query = queries.get(topic, topic)
        return await self.analyze(query=query)

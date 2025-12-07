"""HyDE - Hypothetical Document Embeddings for query expansion."""

import asyncio

import numpy as np
import structlog

logger = structlog.get_logger()


HYDE_PROMPT_PT = """Você é especialista em licitações públicas e contratos administrativos no Brasil.

Dado a seguinte pergunta, escreva um trecho de documento legal que responderia adequadamente.
O documento deve ser técnico, usar linguagem jurídica e citar artigos quando relevante.

Pergunta: {query}

Documento hipotético:"""


class HyDERetriever:
    """Hypothetical Document Embeddings for improved retrieval."""

    def __init__(
        self,
        llm_fn,
        embed_fn,
        n_hypothetical: int = 3,
        prompt_template: str = HYDE_PROMPT_PT,
    ):
        """Initialize HyDE retriever.

        Args:
            llm_fn: Async function to call LLM (query -> response)
            embed_fn: Function to embed text (text -> vector)
            n_hypothetical: Number of hypothetical docs to generate
            prompt_template: Prompt template with {query} placeholder
        """
        self.llm_fn = llm_fn
        self.embed_fn = embed_fn
        self.n_hypothetical = n_hypothetical
        self.prompt_template = prompt_template

    async def generate_hypothetical(self, query: str) -> str:
        """Generate single hypothetical document."""
        prompt = self.prompt_template.format(query=query)
        return await self.llm_fn(prompt)

    async def generate_hypothetical_docs(self, query: str) -> list[str]:
        """Generate multiple hypothetical documents in parallel."""
        tasks = [
            self.generate_hypothetical(query)
            for _ in range(self.n_hypothetical)
        ]
        docs = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out errors
        valid_docs = [d for d in docs if isinstance(d, str) and len(d) > 50]

        logger.info(
            "hyde_generated",
            requested=self.n_hypothetical,
            valid=len(valid_docs),
        )

        return valid_docs

    def compute_hyde_embedding(self, hypothetical_docs: list[str]) -> np.ndarray:
        """Compute averaged embedding from hypothetical documents.

        Args:
            hypothetical_docs: List of generated hypothetical documents

        Returns:
            Averaged embedding vector
        """
        if not hypothetical_docs:
            raise ValueError("No hypothetical documents to embed")

        embeddings = [self.embed_fn(doc) for doc in hypothetical_docs]
        avg_embedding = np.mean(embeddings, axis=0)

        return avg_embedding

    async def get_query_embedding(
        self,
        query: str,
        use_hyde: bool = True,
    ) -> np.ndarray:
        """Get query embedding, optionally using HyDE.

        Args:
            query: Original query
            use_hyde: Whether to use HyDE expansion

        Returns:
            Query embedding (either direct or HyDE-expanded)
        """
        if not use_hyde:
            return self.embed_fn(query)

        # Generate hypothetical documents
        hyp_docs = await self.generate_hypothetical_docs(query)

        if not hyp_docs:
            logger.warning("hyde_fallback", reason="no valid hypothetical docs")
            return self.embed_fn(query)

        # Compute averaged embedding
        return self.compute_hyde_embedding(hyp_docs)


class SimpleHyDE:
    """Simplified HyDE that generates one hypothetical doc synchronously."""

    def __init__(self, llm_fn, embed_fn):
        """Initialize simple HyDE.

        Args:
            llm_fn: Sync function to call LLM
            embed_fn: Function to embed text
        """
        self.llm_fn = llm_fn
        self.embed_fn = embed_fn

    def expand_query(self, query: str) -> str:
        """Expand query to hypothetical document."""
        prompt = HYDE_PROMPT_PT.format(query=query)
        return self.llm_fn(prompt)

    def get_embedding(self, query: str, expand: bool = True) -> np.ndarray:
        """Get embedding for query.

        Args:
            query: Original query
            expand: Whether to expand with HyDE

        Returns:
            Embedding vector
        """
        if expand:
            try:
                expanded = self.expand_query(query)
                if expanded and len(expanded) > 50:
                    return self.embed_fn(expanded)
            except Exception as e:
                logger.warning("hyde_error", error=str(e))

        return self.embed_fn(query)

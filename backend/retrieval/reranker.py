"""Cross-encoder reranking for improved precision."""

import structlog
from sentence_transformers import CrossEncoder

from .hybrid import RetrievalResult

logger = structlog.get_logger()


class Reranker:
    """Reranks retrieval results using cross-encoder model."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3"):
        """Initialize reranker.

        Args:
            model_name: Cross-encoder model to use.
                Options:
                - BAAI/bge-reranker-v2-m3 (best quality, slower)
                - cross-encoder/ms-marco-MiniLM-L-6-v2 (faster, good quality)
        """
        self.model_name = model_name
        self._model: CrossEncoder | None = None

    @property
    def model(self) -> CrossEncoder:
        """Lazy load model."""
        if self._model is None:
            logger.info("loading_reranker", model=self.model_name)
            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: int = 15,
    ) -> list[RetrievalResult]:
        """Rerank results using cross-encoder.

        Args:
            query: Original search query
            results: List of retrieval results to rerank
            top_k: Number of top results to return

        Returns:
            Reranked list of RetrievalResult objects
        """
        if not results:
            return []

        # Create query-document pairs
        pairs = [[query, r.text] for r in results]

        # Get cross-encoder scores
        scores = self.model.predict(pairs)

        # Combine with results and sort
        scored_results = list(zip(results, scores))
        scored_results.sort(key=lambda x: -x[1])

        # Update scores and return top_k
        reranked = []
        for result, score in scored_results[:top_k]:
            reranked.append(
                RetrievalResult(
                    id=result.id,
                    text=result.text,
                    score=float(score),
                    metadata=result.metadata,
                )
            )

        logger.info(
            "reranked",
            input_count=len(results),
            output_count=len(reranked),
            top_score=reranked[0].score if reranked else 0,
        )

        return reranked


class LightReranker:
    """Lightweight reranker without heavy model loading.

    Uses simple heuristics for faster processing when
    cross-encoder is not available or too slow.
    """

    def __init__(self, boost_keywords: list[str] | None = None):
        """Initialize light reranker.

        Args:
            boost_keywords: Keywords that boost relevance score
        """
        self.boost_keywords = boost_keywords or [
            "fiscal",
            "contrato",
            "obrigação",
            "dever",
            "responsabilidade",
            "atribuição",
            "competência",
            "prazo",
            "vedado",
            "proibido",
        ]

    def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: int = 15,
    ) -> list[RetrievalResult]:
        """Rerank using keyword boosting.

        Args:
            query: Original search query
            results: List of retrieval results
            top_k: Number of results to return

        Returns:
            Reranked results
        """
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        scored = []
        for result in results:
            text_lower = result.text.lower()

            # Base score
            score = result.score

            # Boost for query term matches
            for term in query_terms:
                if term in text_lower:
                    score += 0.1

            # Boost for important keywords
            for kw in self.boost_keywords:
                if kw in text_lower:
                    score += 0.05

            scored.append((result, score))

        # Sort and return
        scored.sort(key=lambda x: -x[1])

        return [
            RetrievalResult(
                id=r.id,
                text=r.text,
                score=s,
                metadata=r.metadata,
            )
            for r, s in scored[:top_k]
        ]

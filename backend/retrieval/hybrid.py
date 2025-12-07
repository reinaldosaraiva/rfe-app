"""Hybrid retrieval combining BM25 and semantic search."""

import re
from dataclasses import dataclass

import structlog
from rank_bm25 import BM25Okapi

logger = structlog.get_logger()


@dataclass
class RetrievalResult:
    """Result from retrieval."""

    id: str
    text: str
    score: float
    metadata: dict


class HybridRetriever:
    """Combines BM25 (keyword) and semantic (vector) search with RRF fusion."""

    def __init__(
        self,
        bm25_weight: float = 0.3,
        semantic_weight: float = 0.7,
        rrf_k: int = 60,
    ):
        """Initialize hybrid retriever.

        Args:
            bm25_weight: Weight for BM25 scores (0-1)
            semantic_weight: Weight for semantic scores (0-1)
            rrf_k: RRF constant (higher = smoother ranking)
        """
        self.bm25_weight = bm25_weight
        self.semantic_weight = semantic_weight
        self.rrf_k = rrf_k
        self.bm25: BM25Okapi | None = None
        self.corpus: list[dict] = []
        self._tokenized: list[list[str]] = []

    def _tokenize(self, text: str) -> list[str]:
        """Simple tokenization for Portuguese legal text."""
        text = text.lower()
        text = re.sub(r"[^\w\sáéíóúâêîôûãõç]", " ", text)
        tokens = text.split()
        # Remove stopwords básicas
        stopwords = {"de", "da", "do", "das", "dos", "e", "ou", "a", "o", "as", "os", "em", "no", "na", "nos", "nas", "por", "para", "com", "que", "se", "ao", "aos", "à", "às"}
        return [t for t in tokens if t not in stopwords and len(t) > 2]

    def index(self, documents: list[dict]) -> None:
        """Index documents for BM25 search.

        Args:
            documents: List of dicts with 'id', 'text', 'metadata'
        """
        self.corpus = documents
        self._tokenized = [self._tokenize(doc["text"]) for doc in documents]
        self.bm25 = BM25Okapi(self._tokenized)
        logger.info("bm25_indexed", num_docs=len(documents))

    def search_bm25(self, query: str, top_k: int = 100) -> list[tuple[int, float]]:
        """BM25 keyword search.

        Returns:
            List of (doc_index, score) tuples
        """
        if not self.bm25:
            return []

        query_tokens = self._tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        # Get top-k by score
        indexed_scores = list(enumerate(scores))
        indexed_scores.sort(key=lambda x: -x[1])
        return indexed_scores[:top_k]

    def rrf_fusion(
        self,
        bm25_results: list[tuple[int, float]],
        semantic_results: list[tuple[int, float]],
    ) -> list[tuple[int, float]]:
        """Reciprocal Rank Fusion to combine results.

        Args:
            bm25_results: List of (doc_index, score) from BM25
            semantic_results: List of (doc_index, score) from semantic search

        Returns:
            Fused and sorted list of (doc_index, rrf_score)
        """
        scores: dict[int, float] = {}

        # Add BM25 scores
        for rank, (idx, _) in enumerate(bm25_results):
            rrf_score = self.bm25_weight / (self.rrf_k + rank + 1)
            scores[idx] = scores.get(idx, 0) + rrf_score

        # Add semantic scores
        for rank, (idx, _) in enumerate(semantic_results):
            rrf_score = self.semantic_weight / (self.rrf_k + rank + 1)
            scores[idx] = scores.get(idx, 0) + rrf_score

        # Sort by fused score
        fused = sorted(scores.items(), key=lambda x: -x[1])
        return fused

    def search(
        self,
        query: str,
        semantic_results: list[tuple[int, float]],
        top_k: int = 50,
    ) -> list[RetrievalResult]:
        """Hybrid search combining BM25 and semantic results.

        Args:
            query: Search query
            semantic_results: Pre-computed semantic search results as (doc_index, score)
            top_k: Number of results to return

        Returns:
            List of RetrievalResult objects
        """
        # BM25 search
        bm25_results = self.search_bm25(query, top_k=100)

        # RRF fusion
        fused = self.rrf_fusion(bm25_results, semantic_results)

        # Build results
        results = []
        for idx, score in fused[:top_k]:
            if idx < len(self.corpus):
                doc = self.corpus[idx]
                results.append(
                    RetrievalResult(
                        id=doc.get("id", str(idx)),
                        text=doc["text"],
                        score=score,
                        metadata=doc.get("metadata", {}),
                    )
                )

        logger.info(
            "hybrid_search",
            query_len=len(query),
            bm25_hits=len(bm25_results),
            semantic_hits=len(semantic_results),
            fused_results=len(results),
        )

        return results

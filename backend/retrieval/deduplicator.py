"""Semantic deduplication for extracted obligations.

Uses sentence-transformers to compute embeddings and identify
near-duplicate obligations based on cosine similarity.
"""

import numpy as np
from dataclasses import dataclass
from sentence_transformers import SentenceTransformer

import structlog

logger = structlog.get_logger()


@dataclass
class DeduplicationResult:
    """Result of deduplication process."""

    unique_obligations: list[dict]
    duplicates: list[dict]
    duplicate_groups: list[list[int]]  # Groups of duplicate indices
    similarity_matrix: np.ndarray | None
    stats: dict


class ObligationDeduplicator:
    """Semantic deduplication for obligations."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-m3",
        similarity_threshold: float = 0.85,
    ):
        """Initialize deduplicator.

        Args:
            model_name: Sentence transformer model for embeddings
            similarity_threshold: Cosine similarity threshold for duplicates
                                 (0.85 = 85% similar = likely duplicate)
        """
        self.model_name = model_name
        self.similarity_threshold = similarity_threshold
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load model."""
        if self._model is None:
            logger.info("Loading deduplication model", model=self.model_name)
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def _get_obligation_text(self, obligation: dict) -> str:
        """Extract text representation for comparison.

        Combines titulo and descricao for semantic comparison.
        """
        titulo = obligation.get("titulo", "")
        descricao = obligation.get("descricao", "")
        return f"{titulo}. {descricao}"

    def _compute_embeddings(self, texts: list[str]) -> np.ndarray:
        """Compute embeddings for texts."""
        logger.info("Computing embeddings", count=len(texts))
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        return embeddings

    def _compute_similarity_matrix(self, embeddings: np.ndarray) -> np.ndarray:
        """Compute pairwise cosine similarity matrix."""
        # Since embeddings are normalized, dot product = cosine similarity
        similarity = np.dot(embeddings, embeddings.T)
        return similarity

    def _find_duplicate_groups(
        self,
        similarity_matrix: np.ndarray,
    ) -> list[list[int]]:
        """Find groups of duplicate obligations using Union-Find."""
        n = len(similarity_matrix)
        parent = list(range(n))

        def find(x: int) -> int:
            if parent[x] != x:
                parent[x] = find(parent[x])
            return parent[x]

        def union(x: int, y: int) -> None:
            px, py = find(x), find(y)
            if px != py:
                parent[px] = py

        # Union similar obligations
        for i in range(n):
            for j in range(i + 1, n):
                if similarity_matrix[i, j] >= self.similarity_threshold:
                    union(i, j)

        # Group by root
        groups: dict[int, list[int]] = {}
        for i in range(n):
            root = find(i)
            if root not in groups:
                groups[root] = []
            groups[root].append(i)

        # Return only groups with >1 member (actual duplicates)
        return [g for g in groups.values() if len(g) > 1]

    def deduplicate(
        self,
        obligations: list[dict],
        keep_strategy: str = "highest_confidence",
    ) -> DeduplicationResult:
        """Deduplicate obligations based on semantic similarity.

        Args:
            obligations: List of obligation dicts
            keep_strategy: Which duplicate to keep:
                - "highest_confidence": Keep obligation with highest confianca
                - "first": Keep first occurrence
                - "longest": Keep longest description

        Returns:
            DeduplicationResult with unique obligations and stats
        """
        if not obligations:
            return DeduplicationResult(
                unique_obligations=[],
                duplicates=[],
                duplicate_groups=[],
                similarity_matrix=None,
                stats={"total": 0, "unique": 0, "duplicates": 0},
            )

        # Extract texts
        texts = [self._get_obligation_text(o) for o in obligations]

        # Compute embeddings
        embeddings = self._compute_embeddings(texts)

        # Compute similarity matrix
        similarity_matrix = self._compute_similarity_matrix(embeddings)

        # Find duplicate groups
        duplicate_groups = self._find_duplicate_groups(similarity_matrix)

        # Determine which to keep
        indices_to_remove: set[int] = set()

        for group in duplicate_groups:
            # Select which one to keep based on strategy
            if keep_strategy == "highest_confidence":
                # Keep the one with highest confidence
                best_idx = max(
                    group,
                    key=lambda i: obligations[i].get("confianca", 0),
                )
            elif keep_strategy == "longest":
                # Keep the one with longest description
                best_idx = max(
                    group,
                    key=lambda i: len(obligations[i].get("descricao", "")),
                )
            else:  # first
                best_idx = min(group)

            # Mark others for removal
            for idx in group:
                if idx != best_idx:
                    indices_to_remove.add(idx)

        # Split into unique and duplicates
        unique_obligations = []
        duplicates = []

        for i, obligation in enumerate(obligations):
            if i in indices_to_remove:
                duplicates.append(obligation)
            else:
                unique_obligations.append(obligation)

        # Compute stats
        stats = {
            "total": len(obligations),
            "unique": len(unique_obligations),
            "duplicates_removed": len(duplicates),
            "duplicate_groups": len(duplicate_groups),
            "reduction_pct": (len(duplicates) / len(obligations) * 100)
            if obligations
            else 0,
            "similarity_threshold": self.similarity_threshold,
            "keep_strategy": keep_strategy,
        }

        logger.info(
            "Deduplication complete",
            total=stats["total"],
            unique=stats["unique"],
            removed=stats["duplicates_removed"],
        )

        return DeduplicationResult(
            unique_obligations=unique_obligations,
            duplicates=duplicates,
            duplicate_groups=duplicate_groups,
            similarity_matrix=similarity_matrix,
            stats=stats,
        )

    def find_most_similar(
        self,
        obligations: list[dict],
        top_k: int = 10,
    ) -> list[tuple[int, int, float]]:
        """Find most similar pairs of obligations.

        Useful for manual review of potential duplicates.

        Returns:
            List of (idx1, idx2, similarity) tuples, sorted by similarity desc
        """
        texts = [self._get_obligation_text(o) for o in obligations]
        embeddings = self._compute_embeddings(texts)
        similarity_matrix = self._compute_similarity_matrix(embeddings)

        # Get upper triangle (avoid self-similarity and duplicates)
        pairs = []
        n = len(similarity_matrix)
        for i in range(n):
            for j in range(i + 1, n):
                pairs.append((i, j, similarity_matrix[i, j]))

        # Sort by similarity descending
        pairs.sort(key=lambda x: x[2], reverse=True)

        return pairs[:top_k]

"""Embedder agent using sentence-transformers."""

import structlog
from sentence_transformers import SentenceTransformer

from ..config import settings
from ..parsers.legal_chunker import LegalChunk
from ..storage.qdrant_store import QdrantStore

log = structlog.get_logger()


class Embedder:
    """
    EMBEDDER Agent - BGE-M3

    Generates embeddings for legal document chunks and stores in Qdrant.
    """

    def __init__(self, store: QdrantStore | None = None):
        log.info("loading_embedding_model", model=settings.EMBEDDING_MODEL)
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.store = store or QdrantStore()

    def embed_text(self, text: str) -> list[float]:
        """Generate embedding for single text."""
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return [e.tolist() for e in embeddings]

    def embed_and_store(self, chunks: list[LegalChunk], batch_size: int = 50) -> int:
        """
        Embed chunks and store in Qdrant.

        Args:
            chunks: List of document chunks
            batch_size: Number of chunks to process at once

        Returns:
            Number of chunks stored
        """
        if not chunks:
            return 0

        # Ensure collection exists
        self.store.ensure_collection()

        total_stored = 0

        # Process in batches to avoid timeout
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]

            # Extract texts
            texts = [chunk.texto for chunk in batch]

            # Generate embeddings in batch
            log.info("generating_embeddings", batch=i // batch_size + 1, count=len(texts))
            embeddings = self.embed_batch(texts)

            # Prepare payloads
            payloads = [chunk.to_payload() for chunk in batch]

            # Store in Qdrant
            count = self.store.upsert_batch(payloads, embeddings)
            total_stored += count

        log.info("chunks_stored", total=total_stored)
        return total_stored

    def search(
        self,
        query: str,
        limit: int = 10,
        doc_id: str | None = None,
    ) -> list[dict]:
        """
        Search for similar chunks.

        Args:
            query: Search query
            limit: Max results
            doc_id: Filter by document ID

        Returns:
            List of matching chunks with scores
        """
        # Generate query embedding
        query_vector = self.embed_text(query)

        # Build filter
        filter_conditions = None
        if doc_id:
            filter_conditions = {
                "must": [{"key": "doc_id", "match": {"value": doc_id}}]
            }

        # Search
        results = self.store.search(
            query_vector=query_vector,
            limit=limit,
            filter_conditions=filter_conditions,
        )

        return [
            {
                "chunk_id": r.chunk_id,
                "score": r.score,
                "texto": r.texto,
                **r.metadata,
            }
            for r in results
        ]

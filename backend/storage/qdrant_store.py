"""Qdrant vector store client."""

from dataclasses import dataclass

import structlog
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from ..config import settings

log = structlog.get_logger()


@dataclass
class SearchResult:
    """Result from vector search."""

    chunk_id: str
    score: float
    texto: str
    metadata: dict


class QdrantStore:
    """Qdrant vector store for legal documents."""

    def __init__(self):
        self.client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
        )
        self.collection = settings.QDRANT_COLLECTION
        log.info("qdrant_connected", url=settings.QDRANT_URL[:50])

    def ensure_collection(self) -> bool:
        """Create collection if not exists."""
        collections = self.client.get_collections().collections
        exists = any(c.name == self.collection for c in collections)

        if not exists:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(
                    size=settings.EMBEDDING_DIMENSION,
                    distance=Distance.COSINE,
                ),
            )
            log.info("collection_created", name=self.collection)
            return True

        log.info("collection_exists", name=self.collection)
        return False

    def upsert(
        self,
        chunk_id: str,
        vector: list[float],
        payload: dict,
    ) -> None:
        """Insert or update a vector."""
        self.client.upsert(
            collection_name=self.collection,
            points=[
                PointStruct(
                    id=chunk_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )

    def upsert_batch(
        self,
        chunks: list[dict],
        vectors: list[list[float]],
    ) -> int:
        """Insert multiple vectors in batch."""
        points = [
            PointStruct(
                id=chunk["chunk_id"],
                vector=vector,
                payload=chunk,
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        self.client.upsert(
            collection_name=self.collection,
            points=points,
        )

        log.info("batch_upserted", count=len(points))
        return len(points)

    def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        filter_conditions: dict | None = None,
    ) -> list[SearchResult]:
        """Search for similar vectors."""
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            limit=limit,
            query_filter=filter_conditions,
        )

        return [
            SearchResult(
                chunk_id=str(r.id),
                score=r.score,
                texto=r.payload.get("texto", ""),
                metadata=r.payload,
            )
            for r in results.points
        ]

    def count(self) -> int:
        """Count documents in collection."""
        info = self.client.get_collection(self.collection)
        return info.points_count

    def delete_collection(self) -> None:
        """Delete collection."""
        self.client.delete_collection(self.collection)
        log.info("collection_deleted", name=self.collection)

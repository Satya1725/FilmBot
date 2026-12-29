import logging
import os
from typing import Any
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

load_dotenv()

logger = logging.getLogger(__name__)

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_PATH = os.getenv("QDRANT_PATH")
COLLECTION = "movies"
DIM = 384  # all-MiniLM-L6-v2

client = QdrantClient(path=QDRANT_PATH) if QDRANT_PATH else QdrantClient(url=QDRANT_URL)
_model: Any = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model


def ensure_collection() -> bool:
    try:
        existing = [c.name for c in client.get_collections().collections]
        if COLLECTION not in existing:
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=qm.VectorParams(size=DIM, distance=qm.Distance.COSINE),
            )
        return True
    except Exception as exc:
        logger.warning(
            "Qdrant is unavailable at %s (%s). Vector search will be skipped until Qdrant is running.",
            QDRANT_PATH or QDRANT_URL,
            exc,
        )
        return False


def embed_text(text: str):
    return _get_model().encode(text).tolist()


def upsert_movie(tmdb_id: int, text: str, payload: dict):
    vec = embed_text(text)
    client.upsert(
        collection_name=COLLECTION,
        points=[qm.PointStruct(id=tmdb_id, vector=vec, payload=payload)],
    )


def search(query: str, limit: int = 5, score_threshold: float | None = None):
    """
    score_threshold is optional here (unlike search_similar_by_id) because
    callers may want the raw ranked list and decide what to do with low
    scores themselves (e.g. fall back to keyword search instead of just
    returning nothing).
    """
    try:
        # Check Qdrant connectivity before loading/running the embedding model
        client.get_collections()
        vec = embed_text(query)

        if hasattr(client, "query_points"):
            res = client.query_points(
                collection_name=COLLECTION,
                query=vec,
                limit=limit,
                with_payload=True,
                score_threshold=score_threshold,
            )
            return res.points

        if hasattr(client, "search"):
            return client.search(
                collection_name=COLLECTION,
                query_vector=vec,
                limit=limit,
                score_threshold=score_threshold,
            )
    except Exception as exc:
        logger.warning("Qdrant search failed (%s); returning empty hits.", exc)
        return []

    raise RuntimeError("Your qdrant-client version doesn't support query_points/search. Please upgrade qdrant-client.")


def delete_movie(tmdb_id: int):
    client.delete(
        collection_name=COLLECTION,
        points=[tmdb_id],
    )


def count_movies() -> int:
    stats = client.get_collection_stats(collection_name=COLLECTION)
    return stats.points_count


def clear_collection():
    client.delete_collection(collection_name=COLLECTION)
    ensure_collection()


def get_collection_info():
    return client.get_collection(collection_name=COLLECTION)


def search_similar_by_id(tmdb_id: int, limit: int = 12, score_threshold: float = 0.65):
    try:
        point = client.retrieve(collection_name=COLLECTION, ids=[tmdb_id], with_vectors=True)
        if not point:
            return []
        vec = point[0].vector

        if hasattr(client, "query_points"):
            res = client.query_points(
                collection_name=COLLECTION,
                query=vec,
                limit=limit,
                with_payload=True,
                score_threshold=score_threshold,
            )
            return res.points

        if hasattr(client, "search"):
            return client.search(collection_name=COLLECTION, query_vector=vec, limit=limit)
    except Exception as exc:
        logger.warning("Qdrant similar search failed (%s); returning empty list.", exc)
        return []

    raise RuntimeError("qdrant-client missing query/search methods")

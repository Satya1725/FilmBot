import os
from qdrant_client import QdrantClient
from qdrant_client.http import models as qm
from sentence_transformers import SentenceTransformer

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION = "movies"
DIM = 384  # all-MiniLM-L6-v2

client = QdrantClient(url=QDRANT_URL)
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def ensure_collection():
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION not in existing:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=qm.VectorParams(size=DIM, distance=qm.Distance.COSINE),
        )

def embed_text(text: str):
    return model.encode(text).tolist()

def upsert_movie(tmdb_id: int, text: str, payload: dict):
    vec = embed_text(text)
    client.upsert(
        collection_name=COLLECTION,
        points=[qm.PointStruct(id=tmdb_id, vector=vec, payload=payload)],
    )

def search(query: str, limit: int = 5):
    vec = embed_text(query)

    # Newer qdrant-client uses query_points
    if hasattr(client, "query_points"):
        res = client.query_points(
            collection_name=COLLECTION,
            query=vec,
            limit=limit,
            with_payload=True,
        )
        # qdrant-client returns an object with .points
        return res.points

    # Older clients might have search in a different place
    if hasattr(client, "search"):
        return client.search(collection_name=COLLECTION, query_vector=vec, limit=limit)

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
    # Qdrant supports "recommend" in some versions, but to keep it compatible,
    # we do a vector fetch then normal search.
    point = client.retrieve(collection_name=COLLECTION, ids=[tmdb_id], with_vectors=True)
    if not point:
        return []
    vec = point[0].vector

    # Newer client:
    if hasattr(client, "query_points"):
        res = client.query_points(
            collection_name=COLLECTION,
            query=vec,
            limit=limit,
            with_payload=True,
            score_threshold=score_threshold,
        )
        return res.points

    # Older fallback:
    if hasattr(client, "search"):
        return client.search(collection_name=COLLECTION, query_vector=vec, limit=limit)

    raise RuntimeError("qdrant-client missing query/search methods")

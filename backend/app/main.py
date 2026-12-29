from dotenv import load_dotenv

load_dotenv()

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.movie_finder import router as movie_finder_router
from app.routes.chat import router as chat_router
from app.routes.metrics import router as metrics_router
from app.routes.movies import router as movies_router
from app.routes.boxoffice_tools import router as boxoffice_tools_router
from app.routes.movie_details import router as movie_details_router
from app.routes.metrics_stream import router as metrics_stream_router
from app.routes.movie_by_id import router as movie_by_id_router
from app.routes.admin_ingest import router as admin_ingest_router
from app.services.vector_service import ensure_collection, QDRANT_URL

logger = logging.getLogger(__name__)

app = FastAPI(title="Film Bot API", version="0.1.0")


@app.on_event("startup")
async def startup_event():
    try:
        if ensure_collection():
            print("Qdrant collection 'movies' is ready")
    except Exception as exc:
        logger.warning(
            "Could not connect to Qdrant at %s (%s). Continuing without vector search.",
            QDRANT_URL,
            exc,
        )


# Allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(movie_finder_router, prefix="/api", tags=["movie-finder"])
app.include_router(chat_router, prefix="/api", tags=["chat"])
app.include_router(metrics_router, prefix="/api", tags=["metrics"])
app.include_router(movies_router, prefix="/api", tags=["movies"])
app.include_router(boxoffice_tools_router, prefix="/api", tags=["boxoffice-tools"])
app.include_router(movie_details_router, prefix="/api", tags=["movie-details"])
app.include_router(metrics_stream_router, prefix="/api", tags=["metrics-stream"])
app.include_router(movie_by_id_router, prefix="/api", tags=["movie-details"])
app.include_router(admin_ingest_router, prefix="/api", tags=["admin"])


@app.get("/health")
def health():
    return {"status": "ok"}

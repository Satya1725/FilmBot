from typing import List, Dict
from app.services.vector_service import search
from app.db import SessionLocal
from app.models import Movie

FILM_SYSTEM_PROMPT = """You are FilmBot, a cinema-only assistant.
Rules:
- Only answer film/cinema/TV-series questions.
- If user asks non-film topics, politely refuse and redirect to film topics.
- When using movie facts, prefer the provided context.
- If unsure, say you’re not sure rather than inventing.
Style:
- Friendly, conversational, helpful like ChatGPT.
- Use bullets and sections when useful.
"""

def retrieve_context(query: str, limit: int = 8) -> List[Dict]:
    hits = search(query, limit=limit)
    db = SessionLocal()
    try:
        out = []
        for h in hits:
            m = db.query(Movie).filter(Movie.tmdb_id == int(h.id)).first()
            if not m:
                continue
            out.append({
                "tmdb_id": m.tmdb_id,
                "title": m.title,
                "year": m.release_year,
                "overview": m.overview or "",
                "score": float(getattr(h, "score", 0.0)),
                "poster_path": m.poster_path
            })
        return out
    finally:
        db.close()

def build_context_block(movies: List[Dict]) -> str:
    lines = []
    for m in movies:
        lines.append(
            f"- {m['title']} ({m['year']}): {m['overview'][:300]}"
        )
    return "\n".join(lines)

# --- Plug your generator here ---
def generate_with_llm(messages: List[Dict], context: str) -> str:
    """
    Replace this with your actual LLM call.
    For now it's a stub that shows structure.
    """
    user_last = [m["content"] for m in messages if m["role"] == "user"][-1]
    return (
        "🎬 Here’s what I found based on your question:\n\n"
        f"**Your ask:** {user_last}\n\n"
        f"**Relevant movies from my library:**\n{context}\n\n"
        "Tell me what vibe you want (dark / fun / romantic / action-heavy) and I’ll narrow it down."
    )

def rag_answer(messages: List[Dict], max_results: int = 8):
    user_query = [m["content"] for m in messages if m["role"] == "user"][-1]
    movies = retrieve_context(user_query, limit=max_results)
    context = build_context_block(movies)
    answer = generate_with_llm(messages, context)

    return {
        "answer": answer,
        "citations": [{"tmdb_id": m["tmdb_id"], "title": m["title"]} for m in movies]
    }

/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState, useRef, useEffect } from "react";
import { postJSON, getJSON } from "../api/client";
import "../styles/chat.css";
import Breadcrumb from "../components/Breadcrumb";
import Loader from "../components/Loader";

type TableResp = {
  type: "table";
  title: string;
  highest_grosser: { movie: string; gross: number; currency: string };
  rows: { movie: string; gross: number; currency: string }[];
};
type Card = {
  tmdb_id: number;
  title: string;
  year: number;
  overview: string;
  poster_url: string | null;
  rating: number;
  votes: number;
  source: string;
  trailer_url?: string | null;
};

type CardsResp = {
  type: "cards";
  title?: string;
  cards: Card[];
};
type SourceItem = { tmdb_id?: number; title?: string; score?: number };

type RagCardsResp = {
  type: "rag_cards";
  title?: string;
  answer: string;
  cards: Card[];
  sources: SourceItem[];
};

type MoviesTableResp = {
  type: "table_movies";
  title: string;
  rows: { tmdb_id: number; movie: string; year: number; rating: number; votes: number }[];
};

type TextResp = { type: "text"; answer: string };

type ErrorResp = { type: "error"; answer: string };

type Resp = TableResp | TextResp | ErrorResp | CardsResp | RagCardsResp | MoviesTableResp;

type ChatMessage = {
  id: number;
  userQuery: string;
  response: Resp | null;
  error?: string;
};

const SUGGESTIONS = [
  "Suggest a sci-fi movie",
  "Rajamouli movies",
  "Interstellar trailer",
  "Movies in 2024",
  "Best thriller movies",
  "Pushpa 2",
];

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [trailerModal, setTrailerModal] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const nextId = useRef(0);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send(overrideMsg?: string) {
    const msg = (overrideMsg ?? message).trim();
    if (!msg) return;
    setMessage("");
    const id = nextId.current++;
    setMessages((prev) => [...prev, { id, userQuery: msg, response: null }]);
    setLoading(true);
    try {
      const r = await postJSON<Resp>("/chat", { message: msg });
      setMessages((prev) =>
        prev.map((m) => (m.id === id ? { ...m, response: r } : m))
      );
    } catch (error: any) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === id
            ? { ...m, error: error?.message ?? "Something went wrong" }
            : m
        )
      );
    } finally {
      setLoading(false);
    }
  }

  async function openTrailer(card: Card) {
    if (card.trailer_url) {
      setTrailerModal(card.trailer_url);
      return;
    }
    try {
      const res = await getJSON<any>(`/movie/${card.tmdb_id}/details`);
      if (res?.movie?.trailer?.url) {
        setTrailerModal(res.movie.trailer.url);
      } else {
        alert("No trailer available for this movie.");
      }
    } catch {
      alert("Could not load trailer.");
    }
  }

  function youtubeEmbedUrl(url: string): string {
    const match = url.match(/[?&]v=([^&]+)/);
    if (match) return `https://www.youtube.com/embed/${match[1]}?autoplay=1`;
    const embedMatch = url.match(/youtu\.be\/([^?&]+)/);
    if (embedMatch) return `https://www.youtube.com/embed/${embedMatch[1]}?autoplay=1`;
    return url;
  }

  function renderCard(c: Card) {
    return (
      <div key={c.tmdb_id} className="chat-card">
        <a className="chat-card-poster" href={`/movie/${c.tmdb_id}`}>
          {c.poster_url ? (
            <img src={c.poster_url} alt={c.title} />
          ) : (
            <div className="poster-fallback">No Poster</div>
          )}
        </a>

        <div className="chat-card-info">
          <a className="chat-card-title-link" href={`/movie/${c.tmdb_id}`}>
            <div className="chat-card-title">
              {c.title} <span className="muted">({c.year})</span>
            </div>
          </a>

          <div className="meta-row">
            <span className="badge">⭐ {c.rating.toFixed(1)}</span>
            <span className="muted">Votes: {c.votes.toLocaleString()}</span>
          </div>

          <div className="chat-card-overview">{c.overview}</div>

          <button
            className="trailer-play-btn"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              openTrailer(c);
            }}
          >
            ▶ Play Trailer
          </button>
        </div>
      </div>
    );
  }

  function renderResponse(resp: Resp) {
    switch (resp.type) {
      case "text":
        return <div className="answer">{resp.answer}</div>;

      case "error":
        return <div className="error-box">{resp.answer}</div>;
        {
          resp.type === "error" && (
            <div className="answer error-box">{resp.answer}</div>
          )
        }

      case "table_movies":
        return (
          <>
            <div className="table-title">{resp.title}</div>
            <div className="table-wrap">
              <table className="film-table">
                <thead>
                  <tr>
                    <th>Movie</th>
                    <th>Year</th>
                    <th>Rating</th>
                    <th>Votes</th>
                  </tr>
                </thead>
                <tbody>
                  {resp.rows.map((r) => (
                    <tr key={r.tmdb_id}>
                      <td>
                        <a
                          href={`/movie/${r.tmdb_id}`}
                          style={{ color: "inherit", textDecoration: "underline" }}
                        >
                          {r.movie}
                        </a>
                      </td>
                      <td>{r.year}</td>
                      <td>{r.rating.toFixed(1)}</td>
                      <td>{r.votes.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        );

      case "table":
        return (
          <>
            <div className="table-title">{resp.title}</div>
            <div className="table-wrap">
              <table className="film-table">
                <thead>
                  <tr>
                    <th>Movie</th>
                    <th>Collection</th>
                    <th>Currency</th>
                  </tr>
                </thead>
                <tbody>
                  {resp.rows.map((r) => {
                    const isTop = r.movie === resp.highest_grosser.movie;
                    return (
                      <tr key={r.movie} className={isTop ? "top-row" : ""}>
                        <td>
                          {r.movie} {isTop ? "🏆" : ""}
                        </td>
                        <td>{r.gross.toLocaleString()}</td>
                        <td>{r.currency}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="hint">
              Highest grosser: <b>{resp.highest_grosser.movie}</b> —{" "}
              {resp.highest_grosser.gross.toLocaleString()}{" "}
              {resp.highest_grosser.currency}
            </div>
          </>
        );

      case "cards":
        return (
          <>
            {resp.title && <div className="table-title">{resp.title}</div>}
            <div className="chat-cards">
              {resp.cards.map((c) => renderCard(c))}
            </div>
          </>
        );

      case "rag_cards":
        return (
          <>
            {resp.title && <div className="table-title">{resp.title}</div>}
            <div className="answer rag-answer">{resp.answer}</div>
            {resp.cards.length > 0 && (
              <div className="chat-cards" style={{ marginTop: 14 }}>
                {resp.cards.map((c) => renderCard(c))}
              </div>
            )}
            {resp.sources.length > 0 && (
              <div className="sources">
                <div className="sources-label">Sources</div>
                <div className="sources-list">
                  {resp.sources.map((s, i) => (
                    <span key={i} className="source-chip">
                      {s.title || `Source #${i + 1}`}
                      {s.score != null && (
                        <span className="source-score">
                          {(s.score * 100).toFixed(0)}%
                        </span>
                      )}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </>
        );

      default:
        return <div className="answer">Unsupported response type.</div>;
    }
  }

  return (
    <div className="page chat-page">
      <div className="page-header">
        <h1>🎬 Movie Chat</h1>
        <p>
          Ask anything about movies — names, characters, trailers,
          recommendations!
        </p>
      </div>

      {/* Messages thread */}
      <div className="chat-thread">
        {messages.map((msg) => (
          <div key={msg.id} className="chat-message-group">
            <div className="user-bubble">{msg.userQuery}</div>
            {msg.response ? (
              <div className="bot-bubble">{renderResponse(msg.response)}</div>
            ) : msg.error ? (
              <div className="bot-bubble">
                <div className="error-box">{msg.error}</div>
              </div>
            ) : null}
          </div>
        ))}
        {loading && (
          <div className="bot-bubble">
            <div className="loading-indicator">
              <span className="dot" />
              <span className="dot" />
              <span className="dot" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggestion chips (only when no messages) */}
      {messages.length === 0 && (
        <div className="suggestions">
          <div className="suggestions-label">Try asking:</div>
          <div className="suggestions-row">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                className="suggestion-chip"
                onClick={() => send(s)}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input bar */}
      <div className="chat-input-bar">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask about any movie..."
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button className="primary-btn" onClick={() => send()} disabled={loading}>
          {loading ? "..." : "Send"}
        </button>
      </div>

      {/* Trailer modal */}
      {trailerModal && (
        <div
          className="trailer-modal-overlay"
          onClick={() => setTrailerModal(null)}
        >
          <div className="trailer-modal" onClick={(e) => e.stopPropagation()}>
            <button
              className="trailer-close"
              onClick={() => setTrailerModal(null)}
            >
              ✕
            </button>
            <iframe
              src={youtubeEmbedUrl(trailerModal)}
              title="Trailer"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        </div>
      )}
    </div>
  );
}
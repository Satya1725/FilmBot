/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { postJSON } from "../api/client";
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

// type TextResp = { type: "text"; answer: string };
// type Resp = TableResp | TextResp;

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [resp, setResp] = useState<Resp | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function send() {
    const msg = message.trim();
    if (!msg) return;

    setLoading(true);
    setErr(null);
    setResp(null);

    try {
      const r = await postJSON<Resp>("/chat", { message: msg });
      setResp(r);
    } catch (error: any) {
      setErr(error?.message ?? "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page chat-page">
      <Breadcrumb
        items={[
          { label: "Home", href: "/" },
          { label: "ChatBot", href: "/chat" },
        ]}
      />
      <div className="page-header">
        <h1>Movie Chat</h1>
        <p>
          Ask anything about movies. Try: “list of movies in 2025 with box
          office”.
        </p>
      </div>

      <div className="chat-input">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder='Try: "list of movies in 2025 with box office"'
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button className="primary-btn" onClick={send} disabled={loading}>
          {loading ? "..." : "Send"}
        </button>
      </div>

      <div className="chat-response-area">
        {loading && <Loader label="Thinking..." />}

        {!loading && err && <div className="error">{err}</div>}

        {!loading && resp && (
          <div className="chat-box">
            {resp.type === "text" && <div className="answer">{resp.answer}</div>}

            {resp.type === "error" && (
              <div className="answer error-box">{resp.answer}</div>
            )}

            {resp.type === "table_movies" && (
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
                            <a href={`/movie/${r.tmdb_id}`} style={{ color: "inherit", textDecoration: "underline" }}>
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
            )}


            {resp.type === "table" && (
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
            )}
            {resp.type === "cards" && (
              <>
                {resp.title && <div className="table-title">{resp.title}</div>}
                <div className="chat-cards">
                  {resp.cards.map((c) => (
                    <a key={c.tmdb_id} className="chat-card" href={`/movie/${c.tmdb_id}`}>
                      <div className="chat-card-poster">
                        {c.poster_url ? <img src={c.poster_url} alt={c.title} /> : <div className="poster-fallback">No Poster</div>}
                      </div>

                      <div className="chat-card-info">
                        <div className="chat-card-title">
                          {c.title} <span className="muted">({c.year})</span>
                        </div>

                        <div className="meta-row">
                          <span className="badge">⭐ {c.rating.toFixed(1)}</span>
                          <span className="muted">Votes: {c.votes.toLocaleString()}</span>
                          <span className="muted">Source: {c.source}</span>
                        </div>

                        <div className="chat-card-overview">{c.overview}</div>

                        {c.trailer_url && (
                          <div className="trailer-link">
                            ▶ Trailer available <span className="gold">(open)</span>
                          </div>
                        )}
                      </div>
                    </a>
                  ))}
                </div>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
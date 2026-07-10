/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { postJSON } from "../api/client";
import "../styles/movieFinder.css";
import Breadcrumb from "../components/Breadcrumb";
import Loader from "../components/Loader";

type Match = {
  tmdb_id: number;
  title: string;
  year: number;
  summary: string;
  reason: string;
  poster_url?: string | null;
  score?: number;
};



type Resp = { matches: Match[] };

export default function MovieFinderPage() {
  const [genre, setGenre] = useState("Sci-Fi");
  const [character, setCharacter] = useState("");
  const [theme, setTheme] = useState("");
  const [data, setData] = useState<Resp | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setErr(null);
    setData(null);

    try {
      const res = await postJSON<Resp>("/movie-finder", { genre, character, theme });
      setData(res);
    } catch (error: any) {
      setErr(error?.message ?? "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <Breadcrumb items={[{ label: "Home" }]} /> 
      <div className="page-header">
        <h1>Find a Movie</h1>
        <p>Enter Genre + Character + Theme to discover the closest matching movies.</p>
      </div>

      <form className="finder-form" onSubmit={onSubmit}>
        <div className="field">
          <label>Genre</label>
          <input value={genre} onChange={(e) => setGenre(e.target.value)} />
        </div>

        <div className="field">
          <label>Character</label>
          <input
            placeholder="e.g., a dream thief, a time traveler, a cop"
            value={character}
            onChange={(e) => setCharacter(e.target.value)}
          />
        </div>

        <div className="field">
          <label>Theme</label>
          <input
            placeholder="e.g., revenge, redemption, survival"
            value={theme}
            onChange={(e) => setTheme(e.target.value)}
          />
        </div>

        <button className="primary-btn" disabled={loading}>
          {loading ? "Searching..." : "Find Movies"}
        </button>

        {err && <div className="error">{err}</div>}
      </form>
      {loading && <Loader label="Searching movie..." />}

      {data?.matches?.length ? (
        <div className="results">
          {data.matches.map((m, idx) => (
            <div className="movie-card" key={idx}>
              <div className="poster">
                {m.poster_url ? (
                  <img src={m.poster_url} alt={m.title} />
                ) : (
                  <div className="poster-fallback">No Poster</div>
                )}
              </div>

              <div className="movie-info">
                <div className="movie-title">
                  {m.title} <span className="muted">({m.year})</span>
                </div>

                <div className="movie-summary">{m.summary}</div>

                <div className="meta">
                  <span className="badge">Score: {typeof m.score === "number" ? m.score.toFixed(3) : "-"}</span>
                  <span className="muted small">{m.reason}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : data ? (
        <div className="empty">No matches found. Try different inputs.</div>
      ) : null}
    </div>
  );
}

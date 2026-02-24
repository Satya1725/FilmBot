/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { postJSON } from "../api/client";
import "../styles/movieDetails.css";
import { Link } from "react-router-dom";

type MovieDetailsResp = {
  found: boolean;
  source: "db" | "tmdb" | "none";
  movie: null | {
    tmdb_id: number;
    title: string;
    year: number;
    overview: string;
    vote_average: number;
    vote_count: number;
    poster_url: string | null;
  };
};

export default function MovieDetailsPage() {
  const [title, setTitle] = useState("");
  const [data, setData] = useState<MovieDetailsResp | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function search() {
    const q = title.trim();
    if (!q) return;

    setLoading(true);
    setErr(null);
    setData(null);

    try {
      const res = await postJSON<MovieDetailsResp>("/movie-details", { title: q });
      setData(res);
    } catch (e: any) {
      setErr(e?.message ?? "Failed to fetch movie details");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page movie-details-page">
      <div className="page-header">
        <h1>Movie Details</h1>
        <p>Enter a movie name to get full details and poster.</p>
      </div>

      <div className="details-search">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Enter movie name (e.g., Interstellar)"
          onKeyDown={(e) => e.key === "Enter" && search()}
        />
        <button className="primary-btn" onClick={search} disabled={loading}>
          {loading ? "..." : "Search"}
        </button>
      </div>

      {err && <div className="error">{err}</div>}

      {data && !data.found && (
        <div className="empty">No movie found. Try a different name.</div>
      )}

      {data?.found && data.movie && (
        <Link to={`/movie-details/${data.movie.tmdb_id}`} className="details-link">
        <div className="details-card">
          <div className="details-poster">
            {data.movie.poster_url ? (
              <img src={data.movie.poster_url} alt={data.movie.title} />
            ) : (
              <div className="poster-fallback">No Poster</div>
            )}
          </div>

          <div className="details-info">
            <div className="details-title">
              {data.movie.title} <span className="muted">({data.movie.year})</span>
            </div>

            <div className="rating-row">
              <span className="badge">⭐ {data.movie.vote_average}</span>
              <span className="muted">Votes: {data.movie.vote_count.toLocaleString()}</span>
              <span className="muted">Source: {data.source.toUpperCase()}</span>
            </div>

            <div className="details-overview">
              {data.movie.overview || "No overview available."}
            </div>
          </div>
        </div>
        </Link>
      )}
    </div>
  );
}

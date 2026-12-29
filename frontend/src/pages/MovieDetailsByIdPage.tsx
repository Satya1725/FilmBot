/* eslint-disable @typescript-eslint/no-explicit-any */
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getJSON } from "../api/client";
import Loader from "../components/Loader";
import "../styles/Moviedetailsbyid.css";
import Breadcrumb from "../components/Breadcrumb";

type Person = {
  id: number;
  name: string;
  job?: string;
  character?: string;
  profile_url: string | null;
};

type SimilarMovie = {
  tmdb_id: number;
  title: string;
  year: number;
  poster_url: string | null;
  vote_average: number;
};

type MovieDetails = {
  tmdb_id: number;
  title: string;
  tagline?: string;
  overview: string;
  release_date?: string;
  year: number;
  runtime?: number;
  genres: string[];
  vote_average: number;
  vote_count: number;
  poster_url: string | null;
  backdrop_url: string | null;
  cast: Person[];
  directors: Person[];
  writers: Person[];
  trailer: null | { name: string; url: string | null; type: string; site: string; key: string };
  similar: SimilarMovie[];
};

type MovieDetailsResp = {
  found: boolean;
  source: "tmdb" | "db" | "none";
  movie: MovieDetails | null;
};

function minsToHrs(mins?: number) {
  if (!mins || mins <= 0) return "—";
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return `${h}h ${m}m`;
}

export default function MovieDetailsByIdPage() {
  const { tmdbId } = useParams();
  const [data, setData] = useState<MovieDetailsResp | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!tmdbId) return;

    (async () => {
      setLoading(true);
      setErr(null);
      try {
        const res = await getJSON<MovieDetailsResp>(`/movie/${tmdbId}/details`);
        setData(res);
      } catch (e: any) {
        setErr(e?.message ?? "Failed to load movie");
      } finally {
        setLoading(false);
      }
    })();
  }, [tmdbId]);

  const movie = data?.movie;

  if (loading) return (
    <div className="page movie-details-page">
      <div className="loading-page">
        <div className="loading-spinner" />
        <div className="loading-text">Loading movie details...</div>
      </div>
    </div>
  );
  if (loading) return <Loader fullscreen label="Loading movie..." />;
  if (err) return <div className="page"><div className="error">{err}</div></div>;
  if (!movie) return <div className="page"><div className="empty">Movie not found.</div></div>;

  return (
    <div className="page movie-details-page">
      <Breadcrumb
        items={[
          { label: "Home", href: "/" },
          { label: "Movie Details", href: "/movie-details" },
          { label: movie.title },
        ]}
      />
      <div
        className="hero"
        style={{
          backgroundImage: movie.backdrop_url
            ? `linear-gradient(to right, rgba(5,5,9,0.95), rgba(5,5,9,0.60)), url(${movie.backdrop_url})`
            : `linear-gradient(to right, rgba(5,5,9,0.95), rgba(5,5,9,0.60))`,
        }}
      >
        <div className="hero-inner">
          <div className="hero-poster">
            {movie.poster_url ? <img src={movie.poster_url} alt={movie.title} /> : <div className="poster-fallback">No Poster</div>}
          </div>

          <div className="hero-info">
            <div className="hero-title">
              {movie.title} <span className="muted">({movie.year})</span>
            </div>

            {movie.tagline && <div className="tagline">"{movie.tagline}"</div>}

            <div className="meta-row">
              <span className="badge">⭐ {movie.vote_average.toFixed(1)}</span>
              <span className="muted">Votes: {movie.vote_count.toLocaleString()}</span>
              <span className="muted">Runtime: {minsToHrs(movie.runtime)}</span>
              {movie.release_date && <span className="muted">Release: {movie.release_date}</span>}
            </div>

            <div className="genre-row">
              {movie.genres.map((g) => (
                <span key={g} className="chip">{g}</span>
              ))}
            </div>

            {movie.trailer?.url && (
              <a className="trailer-btn" href={movie.trailer.url} target="_blank" rel="noreferrer">
                ▶ Watch Trailer
              </a>
            )}
          </div>
        </div>
      </div>

      <div className="section card">
        <div className="section-title">Overview</div>
        <div className="overview">{movie.overview || "No overview available."}</div>
      </div>

      <div className="section grid-2">
        <div className="card">
          <div className="section-title">Director</div>
          <div className="crew-list">
            {movie.directors.length ? movie.directors.map((p) => (
              <div key={p.id} className="crew-item">
                {p.profile_url ? <img src={p.profile_url} alt={p.name} /> : <div className="avatar-fallback" />}
                <div>
                  <div className="crew-name">{p.name}</div>
                  <div className="muted small">{p.job}</div>
                </div>
              </div>
            )) : <div className="muted">Not available</div>}
          </div>
        </div>

        <div className="card">
          <div className="section-title">Writers</div>
          <div className="crew-list">
            {movie.writers.length ? movie.writers.slice(0, 6).map((p) => (
              <div key={p.id} className="crew-item">
                {p.profile_url ? <img src={p.profile_url} alt={p.name} /> : <div className="avatar-fallback" />}
                <div>
                  <div className="crew-name">{p.name}</div>
                  <div className="muted small">{p.job}</div>
                </div>
              </div>
            )) : <div className="muted">Not available</div>}
          </div>
        </div>
      </div>

      <div className="section card">
        <div className="section-title">Top Cast</div>
        <div className="cast-grid">
          {movie.cast.map((c) => (
            <div key={c.id} className="cast-card">
              {c.profile_url ? <img src={c.profile_url} alt={c.name} /> : <div className="cast-fallback" />}
              <div className="cast-name">{c.name}</div>
              <div className="muted small">{c.character}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="section card">
        <div className="section-title">Similar Movies</div>
        <div className="similar-grid">
          {movie.similar.length ? movie.similar.map((sm) => (
            <Link key={sm.tmdb_id} className="similar-card" to={`/movie/${sm.tmdb_id}`}>
              {sm.poster_url ? <img src={sm.poster_url} alt={sm.title} /> : <div className="similar-fallback">No Poster</div>}
              <div className="similar-title">{sm.title}</div>
              <div className="muted small">{sm.year} • ⭐ {sm.vote_average.toFixed(1)}</div>
            </Link>
          )) : <div className="muted">No similar movies found.</div>}
        </div>
      </div>
    </div>
  );
}
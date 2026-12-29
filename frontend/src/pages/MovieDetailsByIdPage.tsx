/* eslint-disable @typescript-eslint/no-explicit-any */
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getJSON } from "../api/client";
import Loader from "../components/Loader";
import Breadcrumb from "../components/Breadcrumb";
import SpotlightCard from "../components/reactbits/SpotlightCard";
import TiltPoster from "../components/reactbits/TiltPoster";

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
  trailer: null | {
    name: string;
    url: string | null;
    type: string;
    site: string;
    key: string | null;
    official?: boolean;
    search_url?: string | null;
    production_house?: string | null;
  };
  similar: SimilarMovie[];
};

type MovieDetailsResp = {
  found: boolean;
  source: "tmdb" | "db" | "none";
  movie: MovieDetails | null;
};

function minsToHrs(mins?: number) {
  if (!mins || mins <= 0) return "N/A";
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return `${h}h ${m}m`;
}

export default function MovieDetailsByIdPage() {
  const { tmdbId } = useParams();
  const [data, setData] = useState<MovieDetailsResp | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [trailerOpen, setTrailerOpen] = useState(false);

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

  if (loading) return <Loader fullscreen label="Loading film details..." />;

  if (err) {
    return (
      <div className="mx-auto max-w-[1100px] px-4 py-10">
        <div className="rounded-xl border border-red-500/35 bg-red-500/15 p-4 text-center text-white/90">
          {err}
        </div>
      </div>
    );
  }

  if (!movie) {
    return (
      <div className="mx-auto max-w-[1100px] px-4 py-10 text-center text-white/65">
        We couldn&apos;t find that movie.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1100px] px-4 py-7 pb-12 text-white/95 animate-fade-in">
      <Breadcrumb
        items={[
          { label: "Home", href: "/home" },
          { label: "Movie Details", href: "/movie-details" },
          { label: movie.title },
        ]}
      />

      {/* Hero Backdrop Banner */}
      <div
        className="relative mb-7 overflow-hidden rounded-3xl border border-white/10 bg-cover bg-[center_20%] px-6 py-9 sm:px-8"
        style={{
          backgroundImage: movie.backdrop_url
            ? `linear-gradient(to right, rgba(5,5,9,0.96), rgba(5,5,9,0.62)), url(${movie.backdrop_url})`
            : "linear-gradient(to right, rgba(5,5,9,0.96), rgba(20,20,32,0.85))",
        }}
      >
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-[#05050a]/60" />

        <div className="relative z-10 flex flex-col items-center gap-8 text-center md:flex-row md:items-end md:text-left">
          <div className="shrink-0 animate-rise">
            <TiltPoster>
              {movie.poster_url ? (
                <img
                  src={movie.poster_url}
                  alt={movie.title}
                  className="h-[300px] w-[200px] rounded-2xl border border-white/20 object-cover shadow-[0_20px_40px_rgba(0,0,0,0.55)]"
                />
              ) : (
                <div className="grid h-[300px] w-[200px] place-items-center rounded-2xl border border-white/10 bg-white/[0.06] text-white/60">
                  No Poster
                </div>
              )}
            </TiltPoster>
          </div>

          <div className="min-w-0 flex-1 animate-rise">
            <h1 className="mb-2 text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl">
              {movie.title}{" "}
              <span className="text-xl font-medium text-white/60 sm:text-2xl">
                ({movie.year})
              </span>
            </h1>

            {movie.tagline && (
              <div className="mb-4 text-[15px] italic text-white/75">
                “{movie.tagline}”
              </div>
            )}

            <div className="mb-3.5 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 text-sm md:justify-start">
              <span className="rounded-full bg-gold px-3 py-1 text-xs font-bold text-[#1a1400]">
                ⭐ {movie.vote_average.toFixed(1)}
              </span>
              <span className="text-white/65">Votes: {movie.vote_count.toLocaleString()}</span>
              <span className="text-white/65">Runtime: {minsToHrs(movie.runtime)}</span>
              {movie.release_date && (
                <span className="text-white/65">Release: {movie.release_date}</span>
              )}
            </div>

            <div className="mb-5 flex flex-wrap justify-center gap-2 md:justify-start">
              {movie.genres.map((g) => (
                <span
                  key={g}
                  className="rounded-full border border-white/15 bg-white/[0.05] px-3.5 py-1 text-xs font-medium text-white/80 transition-colors hover:border-gold/40 hover:bg-gold/10"
                >
                  {g}
                </span>
              ))}
            </div>

            {movie.trailer && (movie.trailer.url || movie.trailer.search_url) && (
              <div className="flex flex-wrap justify-center gap-3 md:justify-start">
                {movie.trailer.official && movie.trailer.url ? (
                  <button
                    type="button"
                    onClick={() => setTrailerOpen(true)}
                    className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-gradient-to-r from-[#d4af37] via-[#f4d878] to-[#d4af37] bg-[length:220%_100%] px-6 py-2.5 text-sm font-bold text-[#1a1400] shadow-[0_8px_24px_rgba(212,175,55,0.28)] animate-shine transition-opacity hover:opacity-90"
                  >
                    ▶ Play official trailer
                  </button>
                ) : null}
                {(movie.trailer.search_url || movie.trailer.url) && (
                  <a
                    className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.06] px-4 py-2.5 text-xs font-semibold text-white/85 no-underline transition-colors hover:border-gold/40 hover:text-gold-light"
                    href={movie.trailer.search_url || movie.trailer.url || "#"}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {movie.trailer.official ? "Official channel search on YouTube" : "Find official trailer on YouTube"}
                  </a>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Overview */}
      <SpotlightCard className="mb-5 p-6">
        <div className="mb-3 border-l-[3px] border-gold pl-3 text-xs font-bold uppercase tracking-widest text-white/80">
          Summary
        </div>
        <div className="text-[15px] leading-relaxed text-white/80">
          {movie.overview || "No summary available yet."}
        </div>
      </SpotlightCard>

      {/* Directors & Writers */}
      <div className="mb-5 grid gap-5 md:grid-cols-2">
        <SpotlightCard className="p-6">
          <div className="mb-4 border-l-[3px] border-gold pl-3 text-xs font-bold uppercase tracking-widest text-white/80">
            Director
          </div>
          <div className="flex max-h-[340px] flex-col gap-3 overflow-y-auto pr-1">
            {movie.directors.length ? (
              movie.directors.map((p) => (
                <div
                  key={p.id}
                  className="flex items-center gap-3.5 rounded-xl p-2 transition-all hover:translate-x-0.5 hover:bg-white/[0.05]"
                >
                  {p.profile_url ? (
                    <img
                      src={p.profile_url}
                      alt={p.name}
                      className="h-[52px] w-[52px] shrink-0 rounded-full border border-white/20 object-cover"
                    />
                  ) : (
                    <div className="h-[52px] w-[52px] shrink-0 rounded-full border border-white/15 bg-white/[0.08]" />
                  )}
                  <div>
                    <div className="text-sm font-semibold">{p.name}</div>
                    <div className="text-xs text-white/60">{p.job}</div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-white/60">None listed</div>
            )}
          </div>
        </SpotlightCard>

        <SpotlightCard className="p-6">
          <div className="mb-4 border-l-[3px] border-gold pl-3 text-xs font-bold uppercase tracking-widest text-white/80">
            Writers
          </div>
          <div className="flex max-h-[340px] flex-col gap-3 overflow-y-auto pr-1">
            {movie.writers.length ? (
              movie.writers.slice(0, 6).map((p) => (
                <div
                  key={p.id}
                  className="flex items-center gap-3.5 rounded-xl p-2 transition-all hover:translate-x-0.5 hover:bg-white/[0.05]"
                >
                  {p.profile_url ? (
                    <img
                      src={p.profile_url}
                      alt={p.name}
                      className="h-[52px] w-[52px] shrink-0 rounded-full border border-white/20 object-cover"
                    />
                  ) : (
                    <div className="h-[52px] w-[52px] shrink-0 rounded-full border border-white/15 bg-white/[0.08]" />
                  )}
                  <div>
                    <div className="text-sm font-semibold">{p.name}</div>
                    <div className="text-xs text-white/60">{p.job}</div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-white/60">None listed</div>
            )}
          </div>
        </SpotlightCard>
      </div>

      {/* Top Cast */}
      <SpotlightCard className="mb-5 p-6">
        <div className="mb-4 border-l-[3px] border-gold pl-3 text-xs font-bold uppercase tracking-widest text-white/80">
          Top Cast
        </div>
        <div className="flex snap-x gap-4 overflow-x-auto pb-3">
          {movie.cast.map((c) => (
            <div
              key={c.id}
              className="w-[140px] shrink-0 snap-start rounded-2xl border border-white/10 bg-white/[0.05] p-3 text-center transition-all duration-200 hover:-translate-y-1.5 hover:border-gold/40 hover:shadow-xl"
            >
              {c.profile_url ? (
                <img
                  src={c.profile_url}
                  alt={c.name}
                  className="mb-2.5 h-[150px] w-full rounded-xl object-cover"
                />
              ) : (
                <div className="mb-2.5 h-[150px] w-full rounded-xl bg-white/[0.08]" />
              )}
              <div className="text-sm font-semibold leading-snug">{c.name}</div>
              <div className="mt-0.5 text-xs text-white/60">{c.character}</div>
            </div>
          ))}
        </div>
      </SpotlightCard>

      {/* Similar Movies */}
      <SpotlightCard className="p-6">
        <div className="mb-4 border-l-[3px] border-gold pl-3 text-xs font-bold uppercase tracking-widest text-white/80">
          Similar Movies
        </div>
        <div className="flex snap-x gap-4 overflow-x-auto pb-3">
          {movie.similar.length ? (
            movie.similar.map((sm) => (
              <Link
                key={sm.tmdb_id}
                to={`/movie-details/${sm.tmdb_id}`}
                className="w-[155px] shrink-0 snap-start rounded-2xl border border-white/10 bg-white/[0.05] p-2.5 text-inherit no-underline transition-all duration-200 hover:-translate-y-1.5 hover:scale-[1.02] hover:border-gold/40 hover:shadow-[0_16px_32px_rgba(0,0,0,0.45)]"
              >
                {sm.poster_url ? (
                  <img
                    src={sm.poster_url}
                    alt={sm.title}
                    className="mb-2.5 h-[200px] w-full rounded-xl object-cover"
                  />
                ) : (
                  <div className="mb-2.5 grid h-[200px] w-full place-items-center rounded-xl bg-white/[0.08] text-xs text-white/60">
                    No Poster
                  </div>
                )}
                <div className="truncate text-sm font-semibold">{sm.title}</div>
                <div className="mt-0.5 text-xs text-white/60">
                  {sm.year} • ⭐ {sm.vote_average.toFixed(1)}
                </div>
              </Link>
            ))
          ) : (
            <div className="text-sm text-white/60">No similar films listed.</div>
          )}
        </div>
      </SpotlightCard>

      {/* Embedded YouTube Trailer Modal */}
      {trailerOpen && movie.trailer?.key && (
        <div
          className="fixed inset-0 z-[1000] flex items-center justify-center bg-black/85 p-4 backdrop-blur-md animate-fade-in"
          onClick={() => setTrailerOpen(false)}
        >
          <div
            className="relative aspect-video w-full max-w-[900px] overflow-hidden rounded-2xl border border-white/15 bg-black shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              type="button"
              onClick={() => setTrailerOpen(false)}
              className="absolute top-3 right-3 z-10 grid h-9 w-9 cursor-pointer place-items-center rounded-full border-none bg-black/75 text-lg text-white hover:bg-red-500/70"
            >
              ✕
            </button>
            <iframe
              src={`https://www.youtube.com/embed/${movie.trailer.key}?autoplay=1`}
              title={movie.trailer.name || "Trailer"}
              className="h-full w-full border-none"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        </div>
      )}
    </div>
  );
}

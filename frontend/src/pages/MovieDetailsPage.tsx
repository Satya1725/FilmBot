/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { postJSON } from "../api/client";
import { useNavigate } from "react-router-dom";
import Breadcrumb from "../components/Breadcrumb";
import Loader from "../components/Loader";
import BlurText from "../components/reactbits/BlurText";
import SpotlightCard from "../components/reactbits/SpotlightCard";
import TiltPoster from "../components/reactbits/TiltPoster";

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
  const navigate = useNavigate();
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
    <div className="mx-auto max-w-[1100px] px-4 py-7">
      <Breadcrumb
        items={[
          { label: "Home", href: "/home" },
          { label: "Movie Details" },
        ]}
      />

      <div className="mb-5">
        <h1 className="m-0 text-3xl font-black tracking-tight">
          <BlurText text="Movie Details" />
        </h1>
        <p className="mt-1.5 text-sm text-white/70">
          Search by title to view a film&apos;s summary, rating, and full cast.
        </p>
      </div>

      <div className="mb-4 flex gap-2.5">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Search by title, like Interstellar"
          onKeyDown={(e) => e.key === "Enter" && search()}
          className="flex-1 rounded-xl border border-white/[0.12] bg-[#0a0a12]/90 p-3 text-white outline-none transition-colors placeholder:text-white/40 focus:border-gold/50"
        />
        <button
          type="button"
          className="cursor-pointer rounded-xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-5 py-3 text-sm font-bold text-black transition-all duration-200 hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-60"
          onClick={search}
          disabled={loading}
        >
          {loading ? "..." : "Search"}
        </button>
      </div>

      {err && (
        <div className="mt-2.5 rounded-xl border border-red-500/35 bg-red-500/15 px-3 py-2.5 text-sm text-white/90">
          {err}
        </div>
      )}

      {data && !data.found && (
        <div className="mt-4 rounded-2xl border border-white/10 bg-white/[0.05] p-4 text-sm text-white/75">
          No matching film found. Check the spelling or try another title.
        </div>
      )}

      {loading && <Loader label="Searching..." />}

      {!loading && data?.found && data.movie && (
        <SpotlightCard className="mt-4 p-5 animate-rise">
          <div className="flex flex-col gap-5 sm:flex-row">
            <div className="shrink-0 self-center sm:self-start">
              <TiltPoster>
                {data.movie.poster_url ? (
                  <img
                    src={data.movie.poster_url}
                    alt={data.movie.title}
                    className="h-[270px] w-[180px] rounded-2xl border border-white/10 object-cover shadow-xl"
                  />
                ) : (
                  <div className="grid h-[270px] w-[180px] place-items-center rounded-2xl border border-white/10 bg-white/[0.08] text-sm text-white/60">
                    No Poster
                  </div>
                )}
              </TiltPoster>
            </div>

            <div className="min-w-0 flex-1">
              <div className="mb-2.5 text-2xl font-black text-white">
                {data.movie.title} <span className="font-semibold text-white/60">({data.movie.year})</span>
              </div>

              <div className="mb-3 flex flex-wrap items-center gap-2.5">
                <span className="rounded-lg bg-gold/20 px-2.5 py-1 text-sm font-bold text-gold-light">
                  ⭐ {data.movie.vote_average}
                </span>
                <span className="text-sm text-white/65">
                  Votes: {data.movie.vote_count.toLocaleString()}
                </span>
                <span className="rounded-full border border-white/10 bg-white/[0.05] px-2.5 py-0.5 text-xs text-white/65">
                  Source: {data.source.toUpperCase()}
                </span>
              </div>

              <div className="text-[15px] leading-relaxed text-white/85">
                {data.movie.overview || "No summary available yet."}
              </div>

              <button
                type="button"
                className="mt-4 cursor-pointer rounded-xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-4 py-2.5 text-sm font-bold text-black transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[0_6px_20px_rgba(212,175,55,0.35)]"
                onClick={() => navigate(`/movie-details/${data.movie!.tmdb_id}`)}
              >
                View full details
              </button>
            </div>
          </div>
        </SpotlightCard>
      )}
    </div>
  );
}

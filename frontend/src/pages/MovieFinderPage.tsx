/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState } from "react";
import { Link } from "react-router-dom";
import { postJSON } from "../api/client";
import Breadcrumb from "../components/Breadcrumb";
import Loader from "../components/Loader";
import BlurText from "../components/reactbits/BlurText";
import SpotlightCard from "../components/reactbits/SpotlightCard";
import TiltPoster from "../components/reactbits/TiltPoster";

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
    <div className="mx-auto max-w-[1100px] px-4 py-7">
      <Breadcrumb items={[{ label: "Home" }]} />

      <div className="mb-5">
        <h1 className="m-0 text-3xl font-black tracking-tight">
          <BlurText text="Movie Finder" />
        </h1>
        <p className="mt-1.5 text-sm text-white/70">
          Enter a genre, character type, and theme to look up films that fit.
        </p>
      </div>

      <SpotlightCard className="p-5">
        <form className="grid gap-3.5" onSubmit={onSubmit}>
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-white/70">
              Genre
            </label>
            <input
              value={genre}
              onChange={(e) => setGenre(e.target.value)}
              className="w-full rounded-xl border border-white/[0.12] bg-[#0a0a12]/90 p-3 text-white outline-none transition-colors focus:border-gold/50"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-white/70">
              Character
            </label>
            <input
              placeholder="e.g., a dream thief, a time traveler, a cop"
              value={character}
              onChange={(e) => setCharacter(e.target.value)}
              className="w-full rounded-xl border border-white/[0.12] bg-[#0a0a12]/90 p-3 text-white outline-none transition-colors placeholder:text-white/40 focus:border-gold/50"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-white/70">
              Theme
            </label>
            <input
              placeholder="e.g., revenge, redemption, survival"
              value={theme}
              onChange={(e) => setTheme(e.target.value)}
              className="w-full rounded-xl border border-white/[0.12] bg-[#0a0a12]/90 p-3 text-white outline-none transition-colors placeholder:text-white/40 focus:border-gold/50"
            />
          </div>

          <button
            type="submit"
            className="cursor-pointer rounded-xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-4 py-3 text-sm font-bold text-black transition-all duration-200 hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={loading}
          >
            {loading ? "Searching..." : "Search movies"}
          </button>

          {err && (
            <div className="rounded-xl border border-red-500/35 bg-red-500/15 px-3 py-2.5 text-sm text-white/90">
              {err}
            </div>
          )}
        </form>
      </SpotlightCard>

      {loading && <Loader label="Looking for matches..." />}

      {data?.matches?.length ? (
        <div className="mt-5 grid gap-3.5">
          {data.matches.map((m, idx) => (
            <SpotlightCard key={idx} className="p-4 animate-rise">
              <div className="flex flex-col gap-4 sm:flex-row">
                <div className="shrink-0 self-center sm:self-start">
                  <TiltPoster>
                    {m.poster_url ? (
                      <img
                        src={m.poster_url}
                        alt={m.title}
                        className="h-[180px] w-[120px] rounded-xl border border-white/10 object-cover"
                      />
                    ) : (
                      <div className="grid h-[180px] w-[120px] place-items-center rounded-xl border border-white/10 bg-white/[0.08] text-xs text-white/60">
                        No Poster
                      </div>
                    )}
                  </TiltPoster>
                </div>

                <div className="min-w-0 flex-1">
                  <div className="mb-2 text-lg font-black text-white">
                    {m.tmdb_id ? (
                      <Link
                        to={`/movie-details/${m.tmdb_id}`}
                        className="text-inherit no-underline transition-colors hover:text-gold-light"
                      >
                        {m.title}
                      </Link>
                    ) : (
                      m.title
                    )}{" "}
                    <span className="font-semibold text-white/60">({m.year})</span>
                  </div>

                  <div className="leading-relaxed text-white/80">{m.summary}</div>

                  <div className="mt-3 grid gap-2">
                    <span className="inline-block w-fit rounded-full border border-gold/35 bg-gold/15 px-2.5 py-1 text-xs font-semibold text-white">
                      Score: {typeof m.score === "number" ? m.score.toFixed(3) : "-"}
                    </span>
                    <span className="text-xs text-white/65">{m.reason}</span>
                  </div>
                </div>
              </div>
            </SpotlightCard>
          ))}
        </div>
      ) : data ? (
        <div className="mt-4 rounded-2xl border border-white/10 bg-white/[0.05] p-4 text-sm text-white/75">
          Nothing matched that combination. Try broadening the character or theme.
        </div>
      ) : null}
    </div>
  );
}

/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import { postJSON, getJSON } from "../api/client";
import Breadcrumb from "../components/Breadcrumb";
import BlurText from "../components/reactbits/BlurText";
import SpotlightCard from "../components/reactbits/SpotlightCard";
import TiltPoster from "../components/reactbits/TiltPoster";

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
  trailer_official?: boolean;
  trailer_search_url?: string | null;
  production_house?: string | null;
};

type CardsResp = {
  type: "cards";
  title?: string;
  cards: Card[];
};

type PersonInfo = {
  id: number;
  name: string;
  department: string;
  birthday?: string | null;
  deathday?: string | null;
  place_of_birth?: string | null;
  biography: string;
  profile_url: string | null;
  movie_count: number;
};

type PersonResp = {
  type: "person";
  title?: string;
  person: PersonInfo;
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
type Resp = TableResp | TextResp | ErrorResp | CardsResp | RagCardsResp | MoviesTableResp | PersonResp;

type ChatMessage = {
  id: number;
  userQuery: string;
  response: Resp | null;
  error?: string;
};

type TrailerState = {
  title: string;
  embedUrl: string | null;
  searchUrl: string;
  productionHouse?: string | null;
};

const SUGGESTIONS = [
  "Hi",
  "S. S. Rajamouli",
  "Pushpa 2",
  "Best Telugu thriller movies",
  "Interstellar trailer",
  "Movies in 2024",
];

function buildYoutubeSearchUrl(title: string, productionHouse?: string | null): string {
  const parts = [title.trim()];
  if (productionHouse) parts.push(productionHouse.trim());
  parts.push("official trailer");
  return `https://www.youtube.com/results?search_query=${encodeURIComponent(parts.join(" "))}`;
}

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [trailerModal, setTrailerModal] = useState<TrailerState | null>(null);
  const [loadingTrailerId, setLoadingTrailerId] = useState<number | null>(null);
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

  function youtubeEmbedUrl(url: string): string {
    const match = url.match(/[?&]v=([^&]+)/);
    if (match) return `https://www.youtube.com/embed/${match[1]}?autoplay=1`;
    const embedMatch = url.match(/youtu\.be\/([^?&]+)/);
    if (embedMatch) return `https://www.youtube.com/embed/${embedMatch[1]}?autoplay=1`;
    return url;
  }

  async function openTrailer(card: Card) {
    const fallbackSearch =
      card.trailer_search_url || buildYoutubeSearchUrl(card.title, card.production_house);

    if (card.trailer_url && card.trailer_official !== false) {
      setTrailerModal({
        title: card.title,
        embedUrl: youtubeEmbedUrl(card.trailer_url),
        searchUrl: fallbackSearch,
        productionHouse: card.production_house,
      });
      return;
    }

    setLoadingTrailerId(card.tmdb_id);
    try {
      const res = await getJSON<any>(`/movie/${card.tmdb_id}/details`);
      const trailer = res?.movie?.trailer;
      const prodHouse = res?.movie?.production_house || card.production_house;
      const searchUrl =
        trailer?.search_url || fallbackSearch || buildYoutubeSearchUrl(card.title, prodHouse);

      if (trailer?.official && trailer?.url) {
        setTrailerModal({
          title: card.title,
          embedUrl: youtubeEmbedUrl(trailer.url),
          searchUrl,
          productionHouse: prodHouse,
        });
      } else {
        setTrailerModal({
          title: card.title,
          embedUrl: null,
          searchUrl,
          productionHouse: prodHouse,
        });
      }
    } catch {
      setTrailerModal({
        title: card.title,
        embedUrl: null,
        searchUrl: fallbackSearch,
        productionHouse: card.production_house,
      });
    } finally {
      setLoadingTrailerId(null);
    }
  }

  function renderCard(c: Card) {
    const isFetchingTrailer = loadingTrailerId === c.tmdb_id;
    return (
      <SpotlightCard key={c.tmdb_id} className="p-4">
        <div className="flex flex-col items-center gap-4 text-center sm:flex-row sm:items-start sm:text-left">
          <Link to={`/movie-details/${c.tmdb_id}`} className="shrink-0">
            <TiltPoster>
              {c.poster_url ? (
                <img
                  src={c.poster_url}
                  alt={c.title}
                  className="h-[200px] w-[135px] rounded-xl border border-white/10 object-cover sm:h-[180px] sm:w-[120px]"
                />
              ) : (
                <div className="grid h-[200px] w-[135px] place-items-center rounded-xl border border-white/10 bg-white/[0.08] text-xs text-white/60 sm:h-[180px] sm:w-[120px]">
                  No Poster
                </div>
              )}
            </TiltPoster>
          </Link>

          <div className="min-w-0 flex-1">
            <Link
              to={`/movie-details/${c.tmdb_id}`}
              className="group inline-block text-inherit no-underline"
            >
              <div className="mb-1.5 text-lg font-black leading-snug text-white transition-colors group-hover:text-gold-light">
                {c.title} <span className="font-semibold text-white/60">({c.year || "N/A"})</span>
              </div>
            </Link>

            <div className="mb-2 flex flex-wrap items-center justify-center gap-2.5 sm:justify-start">
              <span className="rounded-lg bg-gold/20 px-2.5 py-0.5 text-xs font-bold text-gold-light">
                ⭐ {c.rating.toFixed(1)}
              </span>
              <span className="text-xs text-white/65">
                Votes: {c.votes.toLocaleString()}
              </span>
              {c.production_house && (
                <span className="rounded-full border border-white/10 bg-white/[0.05] px-2 py-0.5 text-[11px] text-white/70">
                  {c.production_house}
                </span>
              )}
            </div>

            <p className="line-clamp-3 text-sm leading-relaxed text-white/80">
              {c.overview || "No summary available yet."}
            </p>

            <div className="mt-3 flex flex-wrap items-center justify-center gap-2.5 sm:justify-start">
              <button
                type="button"
                disabled={isFetchingTrailer}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-4 py-2 text-sm font-extrabold text-black transition-opacity hover:opacity-90 disabled:cursor-wait disabled:opacity-60"
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  openTrailer(c);
                }}
              >
                {isFetchingTrailer ? "Checking official trailer..." : "▶ Play official trailer"}
              </button>

              <Link
                to={`/movie-details/${c.tmdb_id}`}
                className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-white/[0.06] px-3.5 py-2 text-xs font-semibold text-white/85 no-underline transition-colors hover:border-gold/40 hover:text-gold-light"
              >
                More details
              </Link>
            </div>
          </div>
        </div>
      </SpotlightCard>
    );
  }

  function renderResponse(resp: Resp) {
    switch (resp.type) {
      case "text":
        return <div className="whitespace-pre-line leading-relaxed text-white/90">{resp.answer}</div>;

      case "error":
        return (
          <div className="whitespace-pre-line rounded-xl border border-red-500/35 bg-red-500/15 p-3 text-white/90">
            {resp.answer}
          </div>
        );

      case "person":
        return (
          <div className="space-y-4">
            <SpotlightCard className="p-4">
              <div className="flex flex-col items-center gap-4 text-center sm:flex-row sm:items-start sm:text-left">
                {resp.person.profile_url ? (
                  <img
                    src={resp.person.profile_url}
                    alt={resp.person.name}
                    className="h-[150px] w-[115px] shrink-0 rounded-xl border border-white/15 object-cover"
                  />
                ) : (
                  <div className="grid h-[150px] w-[115px] shrink-0 place-items-center rounded-xl border border-white/10 bg-white/[0.08] text-xs text-white/60">
                    No Photo
                  </div>
                )}

                <div className="min-w-0 flex-1">
                  <div className="text-xl font-black text-white">{resp.person.name}</div>
                  <div className="mt-1 flex flex-wrap items-center justify-center gap-2 text-xs text-white/65 sm:justify-start">
                    <span className="rounded-full bg-gold/20 px-2.5 py-0.5 font-semibold text-gold-light">
                      {resp.person.department}
                    </span>
                    <span>{resp.person.movie_count} films</span>
                    {resp.person.birthday && <span>Born: {resp.person.birthday}</span>}
                    {resp.person.place_of_birth && <span>{resp.person.place_of_birth}</span>}
                  </div>
                  <p className="mt-2.5 whitespace-pre-line text-sm leading-relaxed text-white/85">
                    {resp.person.biography}
                  </p>
                </div>
              </div>
            </SpotlightCard>

            {resp.title && <div className="text-base font-black text-white">{resp.title}</div>}
            <div className="grid gap-3.5">{resp.cards.map((c) => renderCard(c))}</div>
          </div>
        );

      case "table_movies":
        return (
          <>
            <div className="mb-3 text-base font-black text-white">{resp.title}</div>
            <div className="overflow-auto rounded-xl border border-white/10">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-white/[0.04] text-left text-xs uppercase tracking-wider text-white/75">
                    <th className="border-b border-white/10 p-3">Movie</th>
                    <th className="border-b border-white/10 p-3">Year</th>
                    <th className="border-b border-white/10 p-3">Rating</th>
                    <th className="border-b border-white/10 p-3">Votes</th>
                  </tr>
                </thead>
                <tbody>
                  {resp.rows.map((r) => (
                    <tr key={r.tmdb_id} className="transition-colors hover:bg-white/[0.04]">
                      <td className="border-b border-white/10 p-3">
                        <Link
                          to={`/movie-details/${r.tmdb_id}`}
                          className="font-medium text-gold-light underline decoration-gold/40 underline-offset-2 hover:text-white"
                        >
                          {r.movie}
                        </Link>
                      </td>
                      <td className="border-b border-white/10 p-3 text-white/80">{r.year}</td>
                      <td className="border-b border-white/10 p-3 text-white/80">{r.rating.toFixed(1)}</td>
                      <td className="border-b border-white/10 p-3 text-white/80">{r.votes.toLocaleString()}</td>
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
            <div className="mb-3 text-base font-black text-white">{resp.title}</div>
            <div className="overflow-auto rounded-xl border border-white/10">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-white/[0.04] text-left text-xs uppercase tracking-wider text-white/75">
                    <th className="border-b border-white/10 p-3">Movie</th>
                    <th className="border-b border-white/10 p-3">Collection</th>
                    <th className="border-b border-white/10 p-3">Currency</th>
                  </tr>
                </thead>
                <tbody>
                  {resp.rows.map((r) => {
                    const isTop = r.movie === resp.highest_grosser.movie;
                    return (
                      <tr key={r.movie} className={isTop ? "bg-gold/15" : "hover:bg-white/[0.04]"}>
                        <td className="border-b border-white/10 p-3 font-medium">
                          {r.movie} {isTop ? "🏆" : ""}
                        </td>
                        <td className="border-b border-white/10 p-3">{r.gross.toLocaleString()}</td>
                        <td className="border-b border-white/10 p-3">{r.currency}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="mt-3 text-sm text-white/75">
              Highest grosser: <b className="text-gold-light">{resp.highest_grosser.movie}</b>:{" "}
              {resp.highest_grosser.gross.toLocaleString()} {resp.highest_grosser.currency}
            </div>
          </>
        );

      case "cards":
        return (
          <>
            {resp.title && <div className="mb-3 text-base font-black text-white">{resp.title}</div>}
            <div className="grid gap-3.5">{resp.cards.map((c) => renderCard(c))}</div>
          </>
        );

      case "rag_cards":
        return (
          <>
            {resp.title && <div className="mb-2 text-base font-black text-white">{resp.title}</div>}
            <div className="mb-3.5 whitespace-pre-line leading-relaxed text-white/90">
              {resp.answer}
            </div>
            {resp.cards.length > 0 && (
              <div className="grid gap-3.5">{resp.cards.map((c) => renderCard(c))}</div>
            )}
            {resp.sources.length > 0 && (
              <div className="mt-4 border-t border-white/10 pt-3">
                <div className="mb-2 text-xs font-bold uppercase tracking-wider text-white/50">
                  Sources
                </div>
                <div className="flex flex-wrap gap-2">
                  {resp.sources.map((s, i) => (
                    <span
                      key={i}
                      className="inline-flex items-center gap-1.5 rounded-full border border-white/[0.12] bg-white/[0.08] px-3 py-1 text-xs text-white/80"
                    >
                      {s.title || `Source #${i + 1}`}
                      {s.score != null && (
                        <span className="text-[11px] font-bold text-gold">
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
        return <div className="text-white/90">That response format is not supported yet.</div>;
    }
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-68px)] max-w-[1100px] flex-col px-4 pt-6">
      <Breadcrumb items={[{ label: "Home", href: "/home" }, { label: "Chat" }]} />

      <div className="mb-4">
        <h1 className="m-0 text-3xl font-black tracking-tight">
          <BlurText text="Movie Chat" />
        </h1>
        <p className="mt-1.5 text-sm text-white/70">
          Say hi or ask about any movie, character, director, trailer, or genre.
        </p>
      </div>

      {/* Messages thread */}
      <div className="flex flex-1 flex-col gap-5 overflow-y-auto py-2 pr-1">
        {messages.map((msg) => (
          <div key={msg.id} className="flex flex-col gap-2.5 animate-rise">
            <div className="max-w-[85%] self-end break-words rounded-[18px_18px_4px_18px] bg-gradient-to-br from-[#d4af37] to-[#ffd56a] px-4 py-2.5 text-[15px] font-semibold text-black shadow-md sm:max-w-[75%]">
              {msg.userQuery}
            </div>
            {msg.response ? (
              <div className="max-w-full self-start rounded-[18px_18px_18px_4px] border border-white/10 bg-white/[0.06] px-5 py-4 text-[15px] leading-relaxed text-white/90 backdrop-blur-md sm:max-w-[92%]">
                {renderResponse(msg.response)}
              </div>
            ) : msg.error ? (
              <div className="max-w-full self-start rounded-[18px_18px_18px_4px] border border-white/10 bg-white/[0.06] px-5 py-4 sm:max-w-[90%]">
                <div className="rounded-xl border border-red-500/35 bg-red-500/15 p-3 text-sm text-white/90">
                  {msg.error}
                </div>
              </div>
            ) : null}
          </div>
        ))}

        {loading && (
          <div className="self-start rounded-[18px_18px_18px_4px] border border-white/10 bg-white/[0.06] px-5 py-4">
            <div className="flex items-center gap-1.5 py-1">
              <span className="h-2.5 w-2.5 animate-bounce rounded-full bg-gold [animation-delay:-0.3s]" />
              <span className="h-2.5 w-2.5 animate-bounce rounded-full bg-gold [animation-delay:-0.15s]" />
              <span className="h-2.5 w-2.5 animate-bounce rounded-full bg-gold" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggestion chips (when empty) */}
      {messages.length === 0 && (
        <div className="py-5 text-center">
          <div className="mb-3 text-sm font-semibold text-white/55">Try one of these, or ask anything:</div>
          <div className="flex flex-wrap justify-center gap-2.5">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                className="cursor-pointer rounded-full border border-white/[0.12] bg-white/[0.06] px-4 py-2 text-sm font-semibold text-white/85 transition-colors hover:border-gold/40 hover:bg-gold/15"
                onClick={() => send(s)}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Sticky Input bar */}
      <div className="sticky bottom-0 flex gap-2.5 border-t border-white/10 bg-[#050509]/80 py-3.5 backdrop-blur-md">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Say hi, or type any movie, director, character, or question..."
          onKeyDown={(e) => e.key === "Enter" && send()}
          className="flex-1 rounded-2xl border border-white/[0.12] bg-[#0a0a12]/90 px-4 py-3.5 text-[15px] text-white outline-none transition-colors placeholder:text-white/40 focus:border-gold/50"
        />
        <button
          type="button"
          className="cursor-pointer rounded-2xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-5 py-3 text-sm font-bold text-black transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
          onClick={() => send()}
          disabled={loading}
        >
          {loading ? "..." : "Send"}
        </button>
      </div>

      {/* Official Trailer modal */}
      {trailerModal && (
        <div
          className="fixed inset-0 z-[1000] flex items-center justify-center bg-black/85 p-4 backdrop-blur-md animate-fade-in"
          onClick={() => setTrailerModal(null)}
        >
          <div
            className="relative w-full max-w-[900px] overflow-hidden rounded-2xl border border-white/15 bg-[#0c0c14] shadow-[0_24px_80px_rgba(0,0,0,0.65)]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div className="min-w-0 pr-4">
                <div className="truncate text-sm font-bold text-white">
                  {trailerModal.title}
                </div>
                {trailerModal.productionHouse && (
                  <div className="text-xs text-white/60">
                    Production: {trailerModal.productionHouse}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2">
                <a
                  href={trailerModal.searchUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-lg border border-white/15 bg-white/[0.06] px-3 py-1.5 text-xs font-semibold text-gold-light no-underline hover:border-gold/40"
                >
                  Open official channel search
                </a>
                <button
                  type="button"
                  className="grid h-8 w-8 cursor-pointer place-items-center rounded-full border-none bg-white/10 text-sm text-white transition-colors hover:bg-red-500/70"
                  onClick={() => setTrailerModal(null)}
                >
                  ✕
                </button>
              </div>
            </div>

            {trailerModal.embedUrl ? (
              <div className="aspect-video w-full bg-black">
                <iframe
                  src={trailerModal.embedUrl}
                  title={`${trailerModal.title} Official Trailer`}
                  className="h-full w-full border-none"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                />
              </div>
            ) : (
              <div className="p-8 text-center">
                <p className="mb-4 text-sm text-white/80">
                  No verified official trailer video was found on TMDb for {trailerModal.title}.
                  Instead of playing a fan-made clip, open YouTube to watch directly from the
                  official production house or music partner channel.
                </p>
                <a
                  href={trailerModal.searchUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-5 py-2.5 text-sm font-bold text-black no-underline hover:opacity-90"
                >
                  Find official trailer on YouTube
                </a>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

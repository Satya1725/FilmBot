// import "./loader.css";
import "../styles/loader.css";

type LoaderProps = {
  /** Covers the whole viewport with a dim backdrop. Use on route/page loads. */
  fullscreen?: boolean;
  /** Text under the spinner, e.g. "Loading movie...", "Finding matches..." */
  label?: string;
  size?: "sm" | "md" | "lg";
};

/**
 * FilmBot's shared loader — a spinning "reel" of gold sprocket dots with
 * a soft pulsing label underneath. Drop this into any page:
 *
 *   if (loading) return <Loader fullscreen label="Loading movie..." />;
 *
 * For inline/small use (e.g. inside a button or a card):
 *
 *   <Loader size="sm" />
 */
export default function Loader({ fullscreen = false, label, size = "md" }: LoaderProps) {
  const dots = Array.from({ length: 8 });

  const content = (
    <div className={`fb-loader fb-loader--${size}`} role="status" aria-live="polite">
      <div className="fb-reel">
        {dots.map((_, i) => (
          <span
            key={i}
            className="fb-reel-dot"
            style={{ ["--i" as string]: i }}
          />
        ))}
        <div className="fb-reel-core" />
      </div>
      {label && <div className="fb-loader-label">{label}</div>}
      <span className="sr-only">Loading</span>
    </div>
  );

  if (!fullscreen) return content;

  return (
    <div className="fb-loader-overlay">
      {content}
    </div>
  );
}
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
 * FilmBot's shared loader — a clapping movie slate in gold + dark tones,
 * with a soft pulsing label underneath. Drop this into any page:
 *
 *   if (loading) return <Loader fullscreen label="Loading movie..." />;
 *
 * For inline/small use (e.g. inside a button or a card):
 *
 *   <Loader size="sm" />
 */
export default function Loader({ fullscreen = false, label, size = "md" }: LoaderProps) {
  const content = (
    <div className={`fb-loader fb-loader--${size}`} role="status" aria-live="polite">
      <div className="fb-clapper">
        <div className="fb-clapper-arm">
          <span className="fb-clapper-stripes" />
        </div>
        <div className="fb-clapper-body">
          <span className="fb-clapper-stripes" />
          <div className="fb-clapper-panel" />
        </div>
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
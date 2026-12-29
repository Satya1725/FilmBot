type LoaderProps = {
  /** Covers the whole viewport with a dim backdrop. Use on route/page loads. */
  fullscreen?: boolean;
  /** Text under the spinner, e.g. "Loading movie...", "Finding matches..." */
  label?: string;
  size?: "sm" | "md" | "lg";
};

const sizeMap = {
  sm: "h-[30px] w-[36px]",
  md: "h-[52px] w-[64px]",
  lg: "h-[78px] w-[96px]",
};

const stripesStyle = {
  background:
    "repeating-linear-gradient(-35deg, #d4af37 0, #d4af37 12%, #0e0c04 12%, #0e0c04 24%)",
};

/**
 * Shared clapperboard loader for Film Sense, styled with Tailwind CSS.
 */
export default function Loader({ fullscreen = false, label, size = "md" }: LoaderProps) {
  const content = (
    <div
      className="flex flex-col items-center justify-center gap-4 py-8"
      role="status"
      aria-live="polite"
    >
      <div className={`relative ${sizeMap[size]}`}>
        {/* Swinging top arm */}
        <div className="animate-clap absolute top-0 left-0 z-[2] h-[32%] w-full origin-[4%_100%] overflow-hidden rounded-[2px] border border-gold/40 bg-[#0e0c04]">
          <span className="absolute inset-0 opacity-90" style={stripesStyle} />
        </div>

        {/* Base slate body */}
        <div className="absolute bottom-0 left-0 h-[60%] w-full overflow-hidden rounded-[2px] border border-gold/40 bg-[#0e0c04]">
          <span className="absolute inset-0 opacity-90" style={stripesStyle} />
          <div
            className="absolute inset-x-[10%] inset-y-[22%] rounded-[1px] border border-gold/30"
            style={{ background: "radial-gradient(circle at 35% 30%, #2a2410, #0e0c04)" }}
          />
        </div>
      </div>

      {label && (
        <div className="animate-pulse text-[13.5px] font-semibold tracking-wide text-white/75">
          {label}
        </div>
      )}
      <span className="sr-only">Loading</span>
    </div>
  );

  if (!fullscreen) return content;

  return (
    <div className="fixed inset-0 z-[999] grid place-items-center bg-[#05050a]/75 backdrop-blur-sm animate-fade-in">
      {content}
    </div>
  );
}

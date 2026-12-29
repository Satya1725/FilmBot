import { useEffect, useState } from "react";

type BlurTextProps = {
  text: string;
  className?: string;
  delayMs?: number;
};

/**
 * ReactBits-inspired BlurText: word-by-word blur-to-sharp entrance animation.
 */
export default function BlurText({ text, className = "", delayMs = 45 }: BlurTextProps) {
  const [shown, setShown] = useState(false);

  useEffect(() => {
    const id = requestAnimationFrame(() => setShown(true));
    return () => cancelAnimationFrame(id);
  }, [text]);

  const words = text.split(" ");

  return (
    <span className={`inline-flex flex-wrap gap-x-[0.28em] ${className}`}>
      {words.map((word, idx) => (
        <span
          key={`${word}-${idx}`}
          className="inline-block transition-all duration-500 ease-out"
          style={{
            transitionDelay: `${idx * delayMs}ms`,
            opacity: shown ? 1 : 0,
            filter: shown ? "blur(0px)" : "blur(8px)",
            transform: shown ? "translateY(0px)" : "translateY(8px)",
          }}
        >
          {word}
        </span>
      ))}
    </span>
  );
}

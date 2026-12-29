import type { ReactNode } from "react";

type ShinyTextProps = {
  children: ReactNode;
  className?: string;
};

/**
 * ReactBits-inspired ShinyText: animated metallic gold shimmer over text.
 */
export default function ShinyText({ children, className = "" }: ShinyTextProps) {
  return (
    <span
      className={`inline-block bg-gradient-to-r from-[#d4af37] via-[#fff2b2] to-[#d4af37] bg-[length:220%_auto] bg-clip-text text-transparent animate-shine ${className}`}
    >
      {children}
    </span>
  );
}

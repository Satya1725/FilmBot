import type { ReactNode } from "react";

type SpotlightCardProps = {
  children: ReactNode;
  className?: string;
};

/**
 * Clean dark glass surface card with subtle static border highlight on hover.
 */
export default function SpotlightCard({
  children,
  className = "",
}: SpotlightCardProps) {
  return (
    <div
      className={`relative overflow-hidden rounded-2xl border border-white/10 bg-white/[0.05] backdrop-blur-md transition-colors duration-200 hover:border-gold/30 ${className}`}
    >
      {children}
    </div>
  );
}

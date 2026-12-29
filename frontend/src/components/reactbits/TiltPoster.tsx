import type { ReactNode } from "react";

type TiltPosterProps = {
  children: ReactNode;
  className?: string;
};

/**
 * Clean poster container without cursor-tracking tilt animations.
 */
export default function TiltPoster({ children, className = "" }: TiltPosterProps) {
  return <div className={className}>{children}</div>;
}

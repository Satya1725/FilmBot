import { Link, NavLink } from "react-router-dom";
import filmimg from "../assets/film.svg";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  isActive
    ? "rounded-full bg-gradient-to-r from-[#d4af37] to-[#ffd56a] px-4 py-2 text-sm font-extrabold text-black shadow-[0_4px_18px_rgba(212,175,55,0.3)] transition-all duration-200"
    : "rounded-full border border-white/[0.12] bg-white/[0.06] px-4 py-2 text-sm font-medium text-white/75 transition-all duration-200 hover:border-gold/35 hover:bg-white/10 hover:text-white";

export default function NavBar() {
  return (
    <header className="sticky top-0 z-50 border-b border-white/10 bg-black/60 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1100px] items-center justify-between gap-3 px-4 py-3.5 sm:px-5">
        <Link
          to="/movie-details"
          className="flex items-center gap-2 text-xl font-black tracking-wide text-white transition-opacity hover:opacity-90"
        >
          <img src={filmimg} alt="Film Sense" className="h-9 w-auto object-contain" />
        </Link>

        <nav className="flex flex-wrap items-center gap-2">
          <NavLink to="/home" className={navLinkClass}>
            Finder
          </NavLink>
          <NavLink to="/chat" className={navLinkClass}>
            Chat
          </NavLink>
          <NavLink to="/dashboard" className={navLinkClass}>
            Dashboard
          </NavLink>
          <NavLink to="/movie-details" className={navLinkClass}>
            Movie Details
          </NavLink>
        </nav>
      </div>
    </header>
  );
}

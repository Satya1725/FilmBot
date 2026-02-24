import { Link, NavLink } from "react-router-dom";
import "../styles/navbar.css";
// import filmimg from "../assets/Film.png";
import filmimg from "../assets/film-bot.svg";

export default function NavBar() {
  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/movie-details" className="logo">
          <img src={filmimg} alt="FilmBot" className="logo-icon" />
        
        </Link>

        <nav className="nav-links">
          <NavLink
            to="/"
            className={({ isActive }) =>
              isActive ? "nav-item active" : "nav-item inactive"
            }
            end
          >
            Finder
          </NavLink>

          <NavLink
            to="/chat"
            className={({ isActive }) =>
              isActive ? "nav-item active" : "nav-item inactive"
            }
          >
            Chat
          </NavLink>

          <NavLink
            to="/dashboard"
            className={({ isActive }) =>
              isActive ? "nav-item active" : "nav-item inactive"
            }
          >
            Dashboard
          </NavLink>
          <NavLink
            to="/movie-details"
            className={({ isActive }) =>
              isActive ? "nav-item active" : "nav-item inactive"
            }
          >
            Movie Details
          </NavLink>
        </nav>
      </div>
    </header>
  );
}

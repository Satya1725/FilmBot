import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import NavBar from "./components/NavBar";
import AuroraBg from "./components/reactbits/AuroraBg";
import MovieFinderPage from "./pages/MovieFinderPage";
import ChatPage from "./pages/ChatPage";
import DashboardPage from "./pages/DashboardPage";
import MovieDetailsPage from "./pages/MovieDetailsPage";
import MovieDetailsByIdPage from "./pages/MovieDetailsByIdPage";

export default function App() {
  return (
    <BrowserRouter>
      <AuroraBg />
      <NavBar />
      <Routes>
        <Route path="/" element={<Navigate to="/home" replace />} />
        <Route path="/home" element={<MovieFinderPage />} />
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/movie-details" element={<MovieDetailsPage />} />
        <Route path="/movie-details/:tmdbId" element={<MovieDetailsByIdPage />} />
        <Route path="/movie/:tmdbId" element={<MovieDetailsByIdPage />} />
      </Routes>
    </BrowserRouter>
  );
}

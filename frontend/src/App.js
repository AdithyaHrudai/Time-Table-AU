import { useState, useEffect } from "react";
import "@/App.css";
import "@/studio.css";
import { toast } from "sonner";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import axios from "axios";
import { Toaster } from "@/components/ui/sonner";

// Pages
import LandingPage from "@/pages/LandingPage";
import Dashboard from "@/pages/Dashboard";
import SessionSetup from "@/pages/SessionSetup";
import FacultyManagement from "@/pages/FacultyManagement";
import SectionsManagement from "@/pages/SectionsManagement";
import SubjectsManagement from "@/pages/SubjectsManagement";
import FacultyChoices from "@/pages/FacultyChoices";
import TimetableView from "@/pages/TimetableView";

// Single-origin: the React app is served by the FastAPI backend, so API calls
// are relative (same host). REACT_APP_BACKEND_URL is only used as an override
// for split local dev; default to "" (relative) which is what production uses.
const BACKEND_URL = (process.env.REACT_APP_BACKEND_URL || "").trim();

// Configure axios defaults
axios.defaults.baseURL = BACKEND_URL;
axios.defaults.withCredentials = true;

axios.defaults.headers.common["X-TG"] = "1";
axios.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401 && !error.config.url.startsWith("/api/auth")) {
    window.location.replace("/login");
  }
  return Promise.reject(error);
});

function Workspace() {
  const location = useLocation();
  const [theme, setTheme] = useState(() => localStorage.getItem("tg-theme") || "forest");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("tg-theme", theme);
  }, [theme]);
  const themeControl = <div className="themes" aria-label="Colour theme">
    {["forest", "ink", "clay"].map(name => <button key={name} type="button"
      aria-label={name + " theme"} title={name + " theme"} aria-pressed={theme === name}
      onClick={() => setTheme(name)} />)}
  </div>;
  const [user, setUser] = useState();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    axios.get("/api/auth/me").then(r => setUser(r.data)).catch(error => {
      if (error.response?.status === 401) setUser(null);
      else setFailed(true);
    });
  }, []);

  async function logout() {
    if (user.guest && !window.confirm("Leaving ends access to this guest workspace. Create an account first to keep it. Leave anyway?")) return;
    try {
      await axios.post("/api/auth/logout");
      window.location.replace("/");
    } catch {
      toast.error("Could not sign out. Please try again.");
    }
  }

  if (failed) return <div className="wait">Couldn’t reach the workspace. <button onClick={() => window.location.reload()}>Retry</button></div>;
  if (user === undefined) return <div className="wait">Opening TimetableGenius…</div>;
  const home = <LandingPage user={user} onAccess={setUser} themes={themeControl} />;
  const pages = {
    setup: SessionSetup, sections: SectionsManagement, subjects: SubjectsManagement,
    faculty: FacultyManagement, "faculty-choices": FacultyChoices, timetable: TimetableView,
  };
  return <>
    {user && location.pathname === "/dashboard" && <div className="workspace-themes">{themeControl}</div>}
    <Routes>
    <Route path="/" element={home} />
    <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : home} />
    <Route path="/register" element={user && !user.guest ? <Navigate to="/dashboard" replace /> : home} />
    <Route path="/dashboard" element={user ? <Dashboard user={user} logout={logout} /> : <Navigate to="/login" replace />} />
    {Object.entries(pages).map(([path, Page]) => (
      <Route key={path} path={"/session/:sessionId/" + path}
        element={user ? <Page user={user} logout={logout} /> : <Navigate to="/login" replace />} />
    ))}
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></>;
}

export default function App() {
  return <BrowserRouter><Workspace /><Toaster position="top-right" richColors /></BrowserRouter>;
}

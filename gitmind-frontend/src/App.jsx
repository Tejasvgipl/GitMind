import React, { useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import Home from "./pages/Home";
import LoginPage from "./pages/LoginPage";
import RepoDetails from "./pages/RepoDetails";
import SearchPage from "./pages/SearchPage";
import api, { TOKEN_STORAGE_KEY, clearAuthSession, getStoredUser, persistAuthSession } from "./services/api";

function ProtectedRoute({ isAuthenticated, children }) {
  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [authUser, setAuthUser] = useState(getStoredUser());

  useEffect(() => {
    const token = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setIsAuthenticated(false);
      setAuthReady(true);
      return;
    }

    api.get("/auth/me")
      .then((response) => {
        setAuthUser(response.data);
        setIsAuthenticated(true);
      })
      .catch(() => {
        clearAuthSession();
        setAuthUser(null);
        setIsAuthenticated(false);
      })
      .finally(() => {
        setAuthReady(true);
      });
  }, []);

  const handleAuthSuccess = ({ token, user }) => {
    persistAuthSession(token, user);
    setAuthUser(user);
    setIsAuthenticated(true);
    navigate("/app", { replace: true });
  };

  const handleLogout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Keep logout resilient even if the session is already invalid.
    }
    clearAuthSession();
    setAuthUser(null);
    setIsAuthenticated(false);
    navigate("/", { replace: true });
  };

  const handleAuthUserUpdate = (nextUser) => {
    setAuthUser(nextUser);
    const token = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token && nextUser) {
      persistAuthSession(token, nextUser);
    }
  };

  const showTopbar = location.pathname.startsWith("/app");

  if (!authReady) {
    return (
      <div className="app-shell">
        <div className="page">
          <div className="empty-state">Checking your session...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      {showTopbar ? (
        <nav className="topbar">
          <div className="brand-lockup">
            <div className="brand-mark" aria-hidden="true">
              <span className="brand-mark-stem" />
              <span className="brand-mark-leaf brand-mark-leaf-a" />
              <span className="brand-mark-leaf brand-mark-leaf-b" />
              <span className="brand-mark-pulse" />
              <span className="brand-mark-spark brand-mark-spark-a" />
              <span className="brand-mark-spark brand-mark-spark-b" />
            </div>
            <div className="brand-block">
              <span className="brand-title">
                <span className="brand-title-git">Git</span>
                <span className="brand-title-mind">Mind</span>
              </span>
              <span className="brand-subtitle">
                {authUser ? `Signed in as ${authUser.username}` : "Repository intelligence with a sharper visual pulse."}
              </span>
            </div>
          </div>
          <div className="nav-links">
            <NavLink to="/app" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`} end>
              Home
            </NavLink>
            <NavLink to="/app/search" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
              Search
            </NavLink>
            <button type="button" onClick={handleLogout} className="nav-link nav-action">
              Logout
            </button>
          </div>
        </nav>
      ) : null}

      <Routes>
        <Route
          path="/"
          element={
            isAuthenticated
              ? <Navigate to="/app" replace />
              : <LoginPage onAuthSuccess={handleAuthSuccess} />
          }
        />
        <Route
          path="/app"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated}>
              <Home authUser={authUser} onAuthUserUpdate={handleAuthUserUpdate} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/app/repos/:repoId"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated}>
              <RepoDetails />
            </ProtectedRoute>
          }
        />
        <Route
          path="/app/search"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated}>
              <SearchPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to={isAuthenticated ? "/app" : "/"} replace />} />
      </Routes>
    </div>
  );
}

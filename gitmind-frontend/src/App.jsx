import React from "react";
import { Link, Route, Routes } from "react-router-dom";

import Home from "./pages/Home";
import RepoDetails from "./pages/RepoDetails";
import SearchPage from "./pages/SearchPage";

export default function App() {
  return (
    <div style={{ minHeight: "100vh", background: "#f5f7fb", color: "#111827" }}>
      <nav
        style={{
          display: "flex",
          gap: "16px",
          padding: "20px 32px",
          borderBottom: "1px solid #dbe3f0",
          background: "#ffffff",
        }}
      >
        <Link to="/">Home</Link>
        <Link to="/search">Search</Link>
      </nav>

      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/repos/:repoId" element={<RepoDetails />} />
        <Route path="/search" element={<SearchPage />} />
      </Routes>
    </div>
  );
}

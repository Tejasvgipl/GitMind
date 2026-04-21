import React, { useState } from "react";

import api from "../services/api";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [error, setError] = useState("");

  const handleSearch = async () => {
    if (!query.trim()) {
      setError("Enter a search term.");
      return;
    }

    try {
      setError("");
      const res = await api.get(`/search/?q=${encodeURIComponent(query)}`);
      setResults(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Search failed.");
    }
  };

  return (
    <div className="page">
      <section className="search-hero">
        <span className="eyebrow">Semantic skim mode</span>
        <h1>Search Indexed Files</h1>
        <p className="hero-copy">Search by file path, language, or summary across everything GitMind has already indexed.</p>
        <div className="search-controls">
          <label className="input-shell">
            <span className="input-label">Query</span>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="search auth routes, vite config, schema, hooks..."
            />
          </label>
          <button onClick={handleSearch} className="primary-button">
            Search
          </button>
        </div>
        {error ? <div className="feedback">{error}</div> : null}
      </section>

      <section className="section">
        {results.length === 0 ? (
          <div className="empty-state">No search results yet. Run a query to surface indexed files.</div>
        ) : (
          <div className="search-grid">
            {results.map((file) => (
              <div key={file.id} className="search-card">
                <div style={{ fontWeight: 700 }}>{file.file_path}</div>
                <div className="tag-row" style={{ margin: "10px 0" }}>
                  <span className="tag">{file.language || "Unknown"}</span>
                </div>
                <p>{file.summary || "No summary available."}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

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
    <div style={{ padding: "32px", fontFamily: "Segoe UI, sans-serif" }}>
      <div style={{ maxWidth: "960px", margin: "0 auto" }}>
        <h1>Search Indexed Files</h1>
        <div style={{ display: "flex", gap: "12px", marginBottom: "20px" }}>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by file path, language, or summary"
            style={{
              flex: 1,
              padding: "12px",
              borderRadius: "10px",
              border: "1px solid #cbd5e1",
            }}
          />
          <button
            onClick={handleSearch}
            style={{
              padding: "12px 20px",
              borderRadius: "10px",
              border: "none",
              background: "#0f172a",
              color: "#ffffff",
            }}
          >
            Search
          </button>
        </div>

        {error ? <p>{error}</p> : null}

        <div style={{ display: "grid", gap: "12px" }}>
          {results.map((file) => (
            <div
              key={file.id}
              style={{
                padding: "16px",
                borderRadius: "12px",
                border: "1px solid #dbe3f0",
                background: "#ffffff",
              }}
            >
              <div style={{ fontWeight: 600 }}>{file.file_path}</div>
              <div style={{ color: "#475569", marginTop: "4px" }}>{file.language || "Unknown"}</div>
              <p style={{ marginBottom: 0 }}>{file.summary || "No summary available."}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

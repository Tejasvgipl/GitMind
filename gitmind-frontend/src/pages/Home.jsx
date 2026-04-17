import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";

export default function Home() {
  const [mode, setMode] = useState("github");
  const [githubUrl, setGithubUrl] = useState("");
  const [localPath, setLocalPath] = useState("");
  const [message, setMessage] = useState("");
  const [repos, setRepos] = useState([]);
  const [loading, setLoading] = useState(false);

  const loadRepos = async () => {
    const res = await api.get("/repos/");
    setRepos(res.data);
  };

  useEffect(() => {
    loadRepos().catch(() => {
      setMessage("Backend is not reachable yet.");
    });
  }, []);

  const handleSubmit = async () => {
    if (mode === "github" && !githubUrl.trim()) {
      setMessage("Enter a GitHub repository URL.");
      return;
    }
    if (mode === "local" && !localPath.trim()) {
      setMessage("Enter a local project folder path.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const res =
        mode === "github"
          ? await api.post("/repos/", { github_url: githubUrl })
          : await api.post("/repos/local", { local_path: localPath });
      setMessage(`Repo added successfully: ${res.data.name}`);
      setGithubUrl("");
      setLocalPath("");
      await loadRepos();
    } catch (err) {
      setMessage(err.response?.data?.detail || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: "32px", fontFamily: "Segoe UI, sans-serif" }}>
      <div
        style={{
          maxWidth: "860px",
          margin: "0 auto",
          background: "#ffffff",
          border: "1px solid #dbe3f0",
          borderRadius: "16px",
          padding: "24px",
          boxShadow: "0 12px 32px rgba(15, 23, 42, 0.08)",
        }}
      >
        <h1 style={{ marginTop: 0 }}>GitMind</h1>
        <p>Import a public GitHub repository or a local project folder and inspect the indexed files.</p>

        <div style={{ display: "flex", gap: "12px", marginBottom: "16px", flexWrap: "wrap" }}>
          <button
            onClick={() => setMode("github")}
            style={{
              padding: "10px 16px",
              borderRadius: "999px",
              border: mode === "github" ? "1px solid #0f172a" : "1px solid #cbd5e1",
              background: mode === "github" ? "#0f172a" : "#ffffff",
              color: mode === "github" ? "#ffffff" : "#0f172a",
              cursor: "pointer",
            }}
          >
            GitHub URL
          </button>
          <button
            onClick={() => setMode("local")}
            style={{
              padding: "10px 16px",
              borderRadius: "999px",
              border: mode === "local" ? "1px solid #0f172a" : "1px solid #cbd5e1",
              background: mode === "local" ? "#0f172a" : "#ffffff",
              color: mode === "local" ? "#ffffff" : "#0f172a",
              cursor: "pointer",
            }}
          >
            Local Folder
          </button>
        </div>

        <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
          {mode === "github" ? (
            <input
              type="text"
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
              placeholder="https://github.com/user/repo.git"
              style={{
                flex: "1 1 480px",
                padding: "12px",
                borderRadius: "10px",
                border: "1px solid #cbd5e1",
              }}
            />
          ) : (
            <input
              type="text"
              value={localPath}
              onChange={(e) => setLocalPath(e.target.value)}
              placeholder="C:\\Users\\DELL\\OneDrive\\Desktop\\GitMind\\gitmind-backend"
              style={{
                flex: "1 1 480px",
                padding: "12px",
                borderRadius: "10px",
                border: "1px solid #cbd5e1",
              }}
            />
          )}
          <button
            onClick={handleSubmit}
            disabled={loading}
            style={{
              padding: "12px 20px",
              borderRadius: "10px",
              border: "none",
              background: loading ? "#94a3b8" : "#0f172a",
              color: "#ffffff",
              cursor: loading ? "not-allowed" : "pointer",
            }}
          >
            {loading ? "Analyzing..." : "Analyze Repo"}
          </button>
        </div>

        {message ? <p style={{ marginTop: "16px" }}>{message}</p> : null}

        <h2 style={{ marginTop: "32px" }}>Imported Repositories</h2>
        {repos.length === 0 ? (
          <p>No repositories added yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "12px" }}>
            {repos.map((repo) => (
              <div
                key={repo.id}
                style={{
                  padding: "16px",
                  border: "1px solid #e2e8f0",
                  borderRadius: "12px",
                  background: "#f8fafc",
                }}
              >
                <div style={{ fontWeight: 600 }}>{repo.name}</div>
                <div style={{ color: "#475569", marginTop: "4px" }}>
                  {repo.source_type === "local" ? "Local folder" : "GitHub repo"}
                </div>
                <div style={{ color: "#475569", marginTop: "4px", wordBreak: "break-all" }}>
                  {repo.source_value}
                </div>
                <div style={{ marginTop: "12px" }}>
                  <Link to={`/repos/${repo.id}`}>View indexed files</Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import api from "../services/api";

export default function Home({ authUser, onAuthUserUpdate }) {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [mode, setMode] = useState("github");
  const [githubUrl, setGithubUrl] = useState("");
  const [githubToken, setGithubToken] = useState("");
  const [localPath, setLocalPath] = useState("");
  const [message, setMessage] = useState("");
  const [repos, setRepos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [githubConnection, setGithubConnection] = useState({ connected: false, github_login: null });
  const [githubLoading, setGithubLoading] = useState(false);

  const loadRepos = async () => {
    const res = await api.get("/repos/");
    setRepos(res.data);
  };

  const loadGitHubConnection = async () => {
    const res = await api.get("/auth/github/status");
    setGithubConnection(res.data);
    if (authUser && onAuthUserUpdate) {
      onAuthUserUpdate({ ...authUser, github_login: res.data.github_login || null });
    }
  };

  useEffect(() => {
    Promise.all([loadRepos(), loadGitHubConnection()]).catch(() => {
      setMessage("Backend is not reachable yet.");
    });
  }, []);

  useEffect(() => {
    const githubStatus = searchParams.get("github");
    if (!githubStatus) {
      return;
    }

    if (githubStatus === "connected") {
      setMessage("GitHub account connected. Private repository imports can now use your GitHub access.");
      loadGitHubConnection().catch(() => {});
    } else if (githubStatus === "error") {
      const githubMessage = searchParams.get("message") || "GitHub connection failed.";
      setMessage(githubMessage);
    }

    const nextParams = new URLSearchParams(searchParams);
    nextParams.delete("github");
    nextParams.delete("message");
    setSearchParams(nextParams, { replace: true });
  }, [searchParams, setSearchParams]);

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
          ? await api.post("/repos/", { github_url: githubUrl, github_token: githubToken })
          : await api.post("/repos/local", { local_path: localPath });
      setMessage(
        res.data.already_indexed
          ? `Index already existed for ${res.data.name}. Opening it now.`
          : `Index created for ${res.data.name}. Opening it now.`
      );
      setGithubUrl("");
      setGithubToken("");
      setLocalPath("");
      await loadRepos();
      navigate(`/app/repos/${res.data.id}`);
    } catch (err) {
      setMessage(err.response?.data?.detail || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  const handleConnectGitHub = async () => {
    setGithubLoading(true);
    setMessage("");

    try {
      const res = await api.post("/auth/github/start");
      window.location.assign(res.data.authorization_url);
    } catch (err) {
      setMessage(err.response?.data?.detail || "Failed to start GitHub OAuth.");
      setGithubLoading(false);
    }
  };

  const handleDisconnectGitHub = async () => {
    setGithubLoading(true);
    setMessage("");

    try {
      const res = await api.post("/auth/github/disconnect");
      setGithubConnection(res.data);
      if (authUser && onAuthUserUpdate) {
        onAuthUserUpdate({ ...authUser, github_login: null });
      }
      setMessage("GitHub account disconnected.");
    } catch (err) {
      setMessage(err.response?.data?.detail || "Failed to disconnect GitHub.");
    } finally {
      setGithubLoading(false);
    }
  };

  return (
    <div className="page">
      <section className="hero">
        <div className="hero-grid">
          <div>
            <span className="eyebrow">Index once. Re-open anytime.</span>
            <h1>Turn any repo into a scrollable vibe check.</h1>
            <p className="hero-copy">
              Drop a GitHub URL or local folder and GitMind builds a fast index of the codebase,
              docs, and structure. Re-submit the same link later and it opens the existing index
              instead of failing.
            </p>

            <div className="hero-stats">
              <div className="stat-card">
                <div className="mini-label">Library</div>
                <div className="repo-name">{repos.length}</div>
                <div className="muted">indexed repos in your current workspace</div>
              </div>
              <div className="stat-card">
                <div className="mini-label">Flow</div>
                <div className="repo-name">Idempotent</div>
                <div className="muted">same repo URL returns the existing index</div>
              </div>
              <div className="stat-card">
                <div className="mini-label">Output</div>
                <div className="repo-name">Docs + Files</div>
                <div className="muted">overview, commands, languages, and summaries</div>
              </div>
            </div>
          </div>

          <div className="hero-panel">
            <div className="mini-label" style={{ background: "rgba(255,255,255,0.14)", color: "#fff6f2" }}>
              Launch Pad
            </div>
            <h2 className="section-title">Import a repo</h2>

            <div className="github-connection-card">
              <div className="github-connection-copy">
                <div className="mini-label" style={{ background: "rgba(255,255,255,0.14)", color: "#fff6f2" }}>
                  GitHub Access
                </div>
                <p>
                  {githubConnection.connected
                    ? `Connected as ${githubConnection.github_login}. Private GitHub imports can use this access token automatically.`
                    : "Connect GitHub once to import private repositories without pasting a token each time."}
                </p>
              </div>
              <button
                type="button"
                onClick={githubConnection.connected ? handleDisconnectGitHub : handleConnectGitHub}
                disabled={githubLoading}
                className="secondary-button github-connection-button"
              >
                {githubLoading ? "Working..." : githubConnection.connected ? "Disconnect GitHub" : "Connect GitHub"}
              </button>
            </div>

            <div className="mode-switch">
              <button
                onClick={() => setMode("github")}
                className={`mode-pill${mode === "github" ? " active" : ""}`}
              >
                GitHub URL
              </button>
              <button
                onClick={() => setMode("local")}
                className={`mode-pill${mode === "local" ? " active" : ""}`}
              >
                Local Folder
              </button>
            </div>

            <div className="section" style={{ marginTop: "18px" }}>
              <div className="form-row">
                <label className="input-shell">
                  <span className="input-label">{mode === "github" ? "Repo" : "Path"}</span>
                  {mode === "github" ? (
                    <input
                      type="text"
                      value={githubUrl}
                      onChange={(e) => setGithubUrl(e.target.value)}
                      placeholder="https://github.com/user/repo.git"
                    />
                  ) : (
                    <input
                      type="text"
                      value={localPath}
                      onChange={(e) => setLocalPath(e.target.value)}
                      placeholder="C:\\Users\\DELL\\OneDrive\\Desktop\\GitMind\\gitmind-backend"
                    />
                  )}
                </label>
                {mode === "github" ? (
                  <label className="input-shell">
                    <span className="input-label">GitHub Token</span>
                    <input
                      type="password"
                      value={githubToken}
                      onChange={(e) => setGithubToken(e.target.value)}
                      placeholder="Optional for private repositories"
                    />
                  </label>
                ) : null}
                <button onClick={handleSubmit} disabled={loading} className="primary-button">
                  {loading ? "Indexing..." : "Open Index"}
                </button>
              </div>
              {mode === "github" ? (
                <p className="section-copy" style={{ marginTop: "12px" }}>
                  {githubConnection.connected
                    ? "Connected GitHub access will be used for private repositories automatically. The token field stays available as a one-time override."
                    : "Leave the token blank for public repos. For private repos, connect GitHub or paste a one-time token with repository read access."}
                </p>
              ) : null}
              {message ? <div className="feedback">{message}</div> : null}
            </div>

            <code>{mode === "github" ? "POST /repos/" : "POST /repos/local"}</code>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <div>
            <h2 className="section-title">Imported Repositories</h2>
            <p className="section-copy">Jump straight into any repo you already indexed.</p>
          </div>
        </div>

        {repos.length === 0 ? (
          <div className="empty-state">No repositories added yet.</div>
        ) : (
          <div className="repo-grid">
            {repos.map((repo) => (
              <div key={repo.id} className="repo-card">
                <div className="repo-type">{repo.source_type === "local" ? "Local source" : "GitHub source"}</div>
                <div className="repo-name">{repo.name}</div>
                <div className="muted" style={{ wordBreak: "break-word" }}>
                  {repo.source_value}
                </div>
                <Link to={`/app/repos/${repo.id}`} className="repo-link">
                  View indexed files
                </Link>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

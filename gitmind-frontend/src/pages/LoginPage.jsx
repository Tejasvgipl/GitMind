import React, { useState } from "react";

import api from "../services/api";

export default function LoginPage({ onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!username.trim() || !password.trim()) {
      setMessage("Enter your username and password.");
      return;
    }

    if (mode === "register" && password !== confirmPassword) {
      setMessage("Passwords do not match.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const endpoint = mode === "register" ? "/auth/register" : "/auth/login";
      const response = await api.post(endpoint, {
        username: username.trim(),
        password,
      });
      onAuthSuccess(response.data);
    } catch (error) {
      setMessage(error.response?.data?.detail || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-shell">
      <section className="login-stage">
        <div className="login-hero">
          <div className="brand-lockup brand-lockup-login">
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
              <span className="brand-subtitle">Repository intelligence with a sharper visual pulse.</span>
            </div>
          </div>

          <span className="eyebrow">Private workspace access</span>
          <h1 className="login-title">Sign in to see your own repository history, searches, and documentation work.</h1>
          <p className="login-copy">
            This screen now talks to the backend auth API. Each user gets their own saved repository
            history through PostgreSQL-backed sessions and ownership links.
          </p>

          <div className="login-highlights">
            <div className="login-highlight-card">
              <div className="mini-label">Users</div>
              <p>Each account gets separate repository history and access scope.</p>
            </div>
            <div className="login-highlight-card">
              <div className="mini-label">Sessions</div>
              <p>Login creates a persistent backend session token instead of a fake frontend-only gate.</p>
            </div>
            <div className="login-highlight-card">
              <div className="mini-label">Next Step</div>
              <p>Once PostgreSQL is configured, this becomes the real entry point for admins and users.</p>
            </div>
          </div>
        </div>

        <form className="login-card" onSubmit={handleSubmit}>
          <div className="mode-switch">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`mode-pill${mode === "login" ? " active" : ""}`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`mode-pill${mode === "register" ? " active" : ""}`}
            >
              Register
            </button>
          </div>

          <div>
            <div className="mini-label">{mode === "register" ? "Register" : "Sign In"}</div>
            <h2 className="section-title">{mode === "register" ? "Create a user" : "Welcome back"}</h2>
            <p className="section-copy">
              {mode === "register"
                ? "Create a username and password. The backend will save it to PostgreSQL."
                : "Use your username and password to enter GitMind."}
            </p>
          </div>

          <label className="login-field">
            <span className="input-label">Username</span>
            <input
              type="text"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="Enter your username"
            />
          </label>

          <label className="login-field">
            <span className="input-label">Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
            />
          </label>

          {mode === "register" ? (
            <label className="login-field">
              <span className="input-label">Confirm Password</span>
              <input
                type="password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                placeholder="Re-enter your password"
              />
            </label>
          ) : null}

          {message ? <div className="feedback">{message}</div> : null}

          <button type="submit" className="primary-button login-submit" disabled={loading}>
            {loading ? "Working..." : mode === "register" ? "Create User" : "Continue to GitMind"}
          </button>

          <div className="login-footer-note">
            PostgreSQL-backed auth flow. Register creates the user in PostgreSQL through the backend API.
          </div>
        </form>
      </section>
    </div>
  );
}

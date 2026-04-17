import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import api from "../services/api";

export default function RepoDetails() {
  const { repoId } = useParams();
  const [files, setFiles] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get(`/repos/${repoId}/files`),
      api.get(`/docs-analysis/${repoId}`),
    ])
      .then(([filesRes, docsRes]) => {
        setFiles(filesRes.data);
        setAnalysis(docsRes.data);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Failed to load repository details.");
      });
  }, [repoId]);

  return (
    <div style={{ padding: "32px", fontFamily: "Segoe UI, sans-serif" }}>
      <div style={{ maxWidth: "960px", margin: "0 auto" }}>
        <Link to="/">Back to home</Link>
        <h1>{analysis?.repo_title || "Repository Analysis"}</h1>
        {error ? <p>{error}</p> : null}

        <h2>Documentation</h2>
        {!analysis ? (
          <p>Loading analysis...</p>
        ) : (
          <div style={{ display: "grid", gap: "16px", marginBottom: "28px" }}>
            <div
              style={{
                padding: "16px",
                borderRadius: "12px",
                border: "1px solid #dbe3f0",
                background: "#f8fafc",
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: "8px" }}>Overview</div>
              <p style={{ margin: 0 }}>{analysis.overview}</p>
            </div>

            <div
              style={{
                padding: "16px",
                borderRadius: "12px",
                border: "1px solid #dbe3f0",
                background: "#ffffff",
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: "8px" }}>Project Purpose</div>
              <p style={{ margin: 0 }}>{analysis.purpose}</p>
            </div>

            <div
              style={{
                padding: "16px",
                borderRadius: "12px",
                border: "1px solid #dbe3f0",
                background: "#ffffff",
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: "8px" }}>Architecture Summary</div>
              <p style={{ margin: 0 }}>{analysis.architecture_summary}</p>
            </div>

            <div style={{ display: "grid", gap: "12px", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))" }}>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Project Type</div>
                <div style={{ marginTop: "8px", color: "#475569" }}>{analysis.project_type}</div>
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Indexed Source Files</div>
                <div style={{ marginTop: "8px", color: "#475569" }}>{analysis.file_count}</div>
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Primary Languages</div>
                <div style={{ marginTop: "8px", color: "#475569" }}>
                  {analysis.primary_languages.length > 0 ? analysis.primary_languages.join(", ") : "Not detected"}
                </div>
              </div>
            </div>

            <div style={{ display: "grid", gap: "12px", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Dependencies</div>
                <p style={{ color: "#475569" }}>
                  {analysis.dependencies.length > 0 ? analysis.dependencies.join(", ") : "No runtime dependencies detected."}
                </p>
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Dev Dependencies</div>
                <p style={{ color: "#475569" }}>
                  {analysis.dev_dependencies.length > 0 ? analysis.dev_dependencies.join(", ") : "No dev dependencies detected."}
                </p>
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Tools Used</div>
                <p style={{ color: "#475569" }}>
                  {analysis.tools.length > 0 ? analysis.tools.join(", ") : "No major tooling detected."}
                </p>
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Entry Points</div>
                <p style={{ color: "#475569" }}>
                  {analysis.entry_points.length > 0 ? analysis.entry_points.join(", ") : "No common entry points detected."}
                </p>
              </div>
            </div>

            <div style={{ display: "grid", gap: "12px", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Install Commands</div>
                {analysis.install_commands.length > 0 ? (
                  <div style={{ display: "grid", gap: "8px", marginTop: "12px" }}>
                    {analysis.install_commands.map((command) => (
                      <code key={command} style={{ display: "block", whiteSpace: "pre-wrap", color: "#0f172a" }}>
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p style={{ color: "#475569" }}>No install commands inferred.</p>
                )}
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Run Commands</div>
                {analysis.run_commands.length > 0 ? (
                  <div style={{ display: "grid", gap: "8px", marginTop: "12px" }}>
                    {analysis.run_commands.map((command) => (
                      <code key={command} style={{ display: "block", whiteSpace: "pre-wrap", color: "#0f172a" }}>
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p style={{ color: "#475569" }}>No run commands inferred.</p>
                )}
              </div>
            </div>

            <div style={{ display: "grid", gap: "12px", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Detected Scripts</div>
                {analysis.scripts.length > 0 ? (
                  <div style={{ display: "grid", gap: "8px", marginTop: "12px" }}>
                    {analysis.scripts.map((script) => (
                      <div key={script.name}>
                        <div style={{ fontWeight: 600 }}>{script.name}</div>
                        <code style={{ display: "block", whiteSpace: "pre-wrap", color: "#0f172a" }}>{script.command}</code>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p style={{ color: "#475569" }}>No package scripts detected.</p>
                )}
              </div>
              <div style={{ padding: "16px", borderRadius: "12px", border: "1px solid #dbe3f0", background: "#ffffff" }}>
                <div style={{ fontWeight: 700 }}>Commands Found In Docs</div>
                {analysis.documentation_commands.length > 0 ? (
                  <div style={{ display: "grid", gap: "8px", marginTop: "12px" }}>
                    {analysis.documentation_commands.map((command) => (
                      <code key={command} style={{ display: "block", whiteSpace: "pre-wrap", color: "#0f172a" }}>
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p style={{ color: "#475569" }}>No shell commands were found in the documentation.</p>
                )}
              </div>
            </div>

            <div>
              <h3>Documentation Files</h3>
              {analysis.documentation_files.length === 0 ? (
                <p>No documentation files were detected.</p>
              ) : (
                <div style={{ display: "grid", gap: "12px" }}>
                  {analysis.documentation_files.map((doc) => (
                    <div
                      key={doc.file_path}
                      style={{
                        padding: "16px",
                        borderRadius: "12px",
                        border: "1px solid #dbe3f0",
                        background: "#f8fafc",
                      }}
                    >
                      <div style={{ fontWeight: 600 }}>{doc.file_path}</div>
                      <p style={{ marginBottom: 0 }}>{doc.summary || "No summary available."}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        <h2>Indexed Files</h2>
        {files.length === 0 && !error ? <p>No files indexed for this repository yet.</p> : null}

        <div style={{ display: "grid", gap: "12px" }}>
          {files.map((file) => (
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

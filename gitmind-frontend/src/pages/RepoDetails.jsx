import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import api from "../services/api";

function sanitizeRepoTitle(value) {
  const raw = (value || "").replace(/\r\n/g, "\n");
  const firstLine = raw
    .split("\n")
    .map((item) => item.trim())
    .find(Boolean) || "";
  const withoutHeading = firstLine.replace(/^#{1,6}\s*/, "").trim();
  return withoutHeading || "Repository Analysis";
}

function buildDraft(analysis, files) {
  return {
    repo_title: sanitizeRepoTitle(analysis?.repo_title),
    overview: analysis?.overview || "",
    purpose: analysis?.purpose || "",
    architecture_summary: analysis?.architecture_summary || "",
    file_summaries: Object.fromEntries(files.map((file) => [file.id, file.summary || ""])),
  };
}

export default function RepoDetails() {
  const { repoId } = useParams();
  const [files, setFiles] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [draft, setDraft] = useState(buildDraft(null, []));
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [downloadingFormat, setDownloadingFormat] = useState("");
  const [selectedFormat, setSelectedFormat] = useState("json");

  useEffect(() => {
    Promise.all([api.get(`/repos/${repoId}/files`), api.get(`/docs-analysis/${repoId}`)])
      .then(([filesRes, docsRes]) => {
        setFiles(filesRes.data);
        setAnalysis(docsRes.data);
        setDraft(buildDraft(docsRes.data, filesRes.data));
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Failed to load repository details.");
      });
  }, [repoId]);

  const updateField = (field) => (event) => {
    const value = event.target.value;
    setDraft((current) => ({ ...current, [field]: value }));
  };

  const updateFileSummary = (fileId) => (event) => {
    const value = event.target.value;
    setDraft((current) => ({
      ...current,
      file_summaries: {
        ...current.file_summaries,
        [fileId]: value,
      },
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    setError("");

    try {
      const payload = {
        repo_title: draft.repo_title,
        overview: draft.overview,
        purpose: draft.purpose,
        architecture_summary: draft.architecture_summary,
        file_summaries: files.map((file) => ({
          id: file.id,
          summary: draft.file_summaries[file.id] || "",
        })),
      };

      const [docsRes, filesRes] = await Promise.all([
        api.put(`/docs-analysis/${repoId}`, payload),
        api.get(`/repos/${repoId}/files`),
      ]);

      setAnalysis(docsRes.data);
      setFiles(filesRes.data);
      setDraft(buildDraft(docsRes.data, filesRes.data));
      setMessage("Documentation changes saved.");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to save documentation changes.");
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async (format, fallbackName) => {
    setDownloadingFormat(format);
    setMessage("");
    setError("");

    try {
      const endpointMap = {
        json: `/docs-analysis/${repoId}/export`,
        docx: `/docs-analysis/${repoId}/export/docx`,
        pdf: `/docs-analysis/${repoId}/export/pdf`,
        all: `/docs-analysis/${repoId}/export/all`,
      };
      const response = await api.get(endpointMap[format], {
        responseType: "blob",
      });
      const contentDisposition = response.headers["content-disposition"] || "";
      const match = contentDisposition.match(/filename="(.+)"/);
      const fileName = match?.[1] || fallbackName;
      const blobUrl = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = blobUrl;
      link.download = fileName;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(blobUrl);
      setMessage(`${format.toUpperCase()} export downloaded.`);
    } catch (err) {
      setError(err.response?.data?.detail || `Failed to download ${format.toUpperCase()} export.`);
    } finally {
      setDownloadingFormat("");
    }
  };

  return (
    <div className="page">
      <div className="details-header">
        <div className="headline-stack">
          <Link to="/app" className="compact-back">
            Back to home
          </Link>
          <span className="eyebrow">Repository breakdown</span>
          <h1 className="details-page-title">{sanitizeRepoTitle(analysis?.repo_title)}</h1>
          <p className="details-page-summary">Edit the generated index, use the README-derived sections, then export clear docs in any format.</p>
        </div>
        <div className="action-row">
          <button onClick={handleSave} disabled={saving || !analysis} className="primary-button">
            {saving ? "Saving..." : "Save Changes"}
          </button>
          <div className="download-group">
            <button
              onClick={() =>
                handleDownload(
                  selectedFormat,
                  selectedFormat === "json"
                    ? `repo-${repoId}-index.json`
                    : selectedFormat === "docx"
                      ? `repo-${repoId}-docs.docx`
                      : `repo-${repoId}-docs.pdf`
                )
              }
              disabled={!!downloadingFormat || !analysis}
              className="secondary-button"
            >
              {downloadingFormat === selectedFormat
                ? "Downloading..."
                : `Download ${selectedFormat.toUpperCase()}`}
            </button>
            <label className="download-select-shell" aria-label="Select download format">
              <select
                value={selectedFormat}
                onChange={(event) => setSelectedFormat(event.target.value)}
                disabled={!!downloadingFormat || !analysis}
                className="download-select"
              >
                <option value="json">JSON</option>
                <option value="docx">DOCX</option>
                <option value="pdf">PDF</option>
              </select>
            </label>
          </div>
          <button
            onClick={() => handleDownload("all", `repo-${repoId}-exports.zip`)}
            disabled={!!downloadingFormat || !analysis}
            className="secondary-button"
          >
            {downloadingFormat === "all" ? "Downloading..." : "Download All"}
          </button>
        </div>
      </div>

      {error ? <div className="feedback">{error}</div> : null}
      {message ? <div className="feedback">{message}</div> : null}

      <section className="section">
        <div className="section-head">
          <div>
            <h2 className="section-title">Documentation</h2>
            <p className="section-copy">Generated analysis stays intact. Your edits are stored as overrides.</p>
          </div>
        </div>

        {!analysis ? (
          <div className="empty-state">Loading analysis...</div>
        ) : (
          <div className="list-block">
            <div className="info-card">
              <div className="mini-label">Editable Title</div>
              <label className="editor-shell">
                <textarea value={draft.repo_title} onChange={updateField("repo_title")} rows={2} />
              </label>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Overview</div>
                <label className="editor-shell">
                  <textarea value={draft.overview} onChange={updateField("overview")} rows={4} />
                </label>
              </div>
              <div className="info-card">
                <div className="mini-label">Project Purpose</div>
                <label className="editor-shell">
                  <textarea value={draft.purpose} onChange={updateField("purpose")} rows={4} />
                </label>
              </div>
            </div>

            <div className="info-card">
              <div className="mini-label">Architecture</div>
              <label className="editor-shell">
                <textarea
                  value={draft.architecture_summary}
                  onChange={updateField("architecture_summary")}
                  rows={4}
                />
              </label>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Project Type</div>
                <p>{analysis.project_type}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Indexed Files</div>
                <p>{analysis.file_count}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Primary Languages</div>
                <p>{analysis.primary_languages.length > 0 ? analysis.primary_languages.join(", ") : "Not detected"}</p>
              </div>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Dependencies</div>
                <p>{analysis.dependencies.length > 0 ? analysis.dependencies.join(", ") : "No runtime dependencies detected."}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Dev Dependencies</div>
                <p>{analysis.dev_dependencies.length > 0 ? analysis.dev_dependencies.join(", ") : "No dev dependencies detected."}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Tools Used</div>
                <p>{analysis.tools.length > 0 ? analysis.tools.join(", ") : "No major tooling detected."}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Entry Points</div>
                <p>{analysis.entry_points.length > 0 ? analysis.entry_points.join(", ") : "No common entry points detected."}</p>
              </div>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Environment Files</div>
                <p>{analysis.environment_files.length > 0 ? analysis.environment_files.join(", ") : "No environment files detected."}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Config Files</div>
                <p>{analysis.config_files.length > 0 ? analysis.config_files.join(", ") : "No major config files detected."}</p>
              </div>
              <div className="info-card">
                <div className="mini-label">Data Stores</div>
                <p>{analysis.data_stores.length > 0 ? analysis.data_stores.join(", ") : "No persistent data stores detected."}</p>
              </div>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Install Commands</div>
                {analysis.install_commands.length > 0 ? (
                  <div className="list-block">
                    {analysis.install_commands.map((command) => (
                      <code key={command} className="command-block">
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p>No install commands inferred.</p>
                )}
              </div>
              <div className="info-card">
                <div className="mini-label">Run Commands</div>
                {analysis.run_commands.length > 0 ? (
                  <div className="list-block">
                    {analysis.run_commands.map((command) => (
                      <code key={command} className="command-block">
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p>No run commands inferred.</p>
                )}
              </div>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Detected Scripts</div>
                {analysis.scripts.length > 0 ? (
                  <div className="list-block">
                    {analysis.scripts.map((script) => (
                      <div key={script.name}>
                        <div style={{ fontWeight: 700, marginBottom: "8px" }}>{script.name}</div>
                        <code className="command-block">{script.command}</code>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p>No package scripts detected.</p>
                )}
              </div>
              <div className="info-card">
                <div className="mini-label">Commands Found In Docs</div>
                {analysis.documentation_commands.length > 0 ? (
                  <div className="list-block">
                    {analysis.documentation_commands.map((command) => (
                      <code key={command} className="command-block">
                        {command}
                      </code>
                    ))}
                  </div>
                ) : (
                  <p>No shell commands were found in the documentation.</p>
                )}
              </div>
            </div>

            <div className="info-card">
              <div className="mini-label">Documentation Files</div>
              {analysis.documentation_files.length === 0 ? (
                <p>No documentation files were detected.</p>
              ) : (
                <div className="list-block">
                  {analysis.documentation_files.map((doc) => (
                    <div key={doc.file_path} className="file-card">
                      <div style={{ fontWeight: 700 }}>{doc.file_path}</div>
                      <p>{doc.summary || "No summary available."}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="info-card">
              <div className="mini-label">README Highlights</div>
              {analysis.readme_sections.length === 0 ? (
                <p>No detailed README sections were detected.</p>
              ) : (
                <div className="list-block">
                  {analysis.readme_sections.map((section) => (
                    <div key={`${section.heading}-${section.summary}`} className="file-card">
                      <div style={{ fontWeight: 700 }}>{section.heading}</div>
                      <p>{section.summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">API Endpoints</div>
                {analysis.api_endpoints.length === 0 ? (
                  <p>No API endpoints detected.</p>
                ) : (
                  <div className="list-block">
                    {analysis.api_endpoints.map((item) => (
                      <code key={item} className="command-block">
                        {item}
                      </code>
                    ))}
                  </div>
                )}
              </div>
              <div className="info-card">
                <div className="mini-label">Frontend Routes</div>
                {analysis.frontend_routes.length === 0 ? (
                  <p>No frontend routes detected.</p>
                ) : (
                  <div className="list-block">
                    {analysis.frontend_routes.map((item) => (
                      <code key={item} className="command-block">
                        {item}
                      </code>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="details-grid">
              <div className="info-card">
                <div className="mini-label">Deployment Notes</div>
                {analysis.deployment_notes.length === 0 ? (
                  <p>No deployment notes derived.</p>
                ) : (
                  <div className="list-block">
                    {analysis.deployment_notes.map((item) => (
                      <p key={item}>{item}</p>
                    ))}
                  </div>
                )}
              </div>
              <div className="info-card">
                <div className="mini-label">Operational Notes</div>
                {analysis.operational_notes.length === 0 ? (
                  <p>No operational notes derived.</p>
                ) : (
                  <div className="list-block">
                    {analysis.operational_notes.map((item) => (
                      <p key={item}>{item}</p>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="info-card">
              <div className="mini-label">Key Modules</div>
              {analysis.key_modules.length === 0 ? (
                <p>No key modules detected.</p>
              ) : (
                <div className="list-block">
                  {analysis.key_modules.map((item) => (
                    <div key={`${item.name}-${item.detail}`} className="file-card">
                      <div style={{ fontWeight: 700 }}>{item.name}</div>
                      <p>{item.detail}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      <section className="section">
        <div className="section-head">
          <div>
            <h2 className="section-title">Indexed Files</h2>
            <p className="section-copy">Each file summary can be adjusted before export.</p>
          </div>
        </div>

        {files.length === 0 && !error ? <div className="empty-state">No files indexed for this repository yet.</div> : null}

        <div className="list-block">
          {files.map((file) => (
            <div key={file.id} className="file-card">
              <div style={{ fontWeight: 700 }}>{file.file_path}</div>
              <div className="tag-row" style={{ margin: "10px 0" }}>
                <span className="tag">{file.language || "Unknown"}</span>
              </div>
              <label className="editor-shell">
                <textarea
                  value={draft.file_summaries[file.id] || ""}
                  onChange={updateFileSummary(file.id)}
                  rows={5}
                />
              </label>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

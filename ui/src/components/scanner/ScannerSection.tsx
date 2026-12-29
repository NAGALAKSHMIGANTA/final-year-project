import { useRef, useState, type DragEvent } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  FileArchive,
  GitBranch,
  Link2,
  Shield,
  UploadCloud,
  X
} from "lucide-react";
import { SkeletonPanel } from "../common/SkeletonPanel";

export type ScanInputMode = "zip" | "link";

interface ScannerSectionProps {
  mode: ScanInputMode;
  onChangeMode: (mode: ScanInputMode) => void;
  onAnalyzeUrl: (url: string) => Promise<void>;
  onUploadZip: (file: File) => Promise<void>;
  loading: boolean;
  zipStatus: {
    state: "idle" | "uploading" | "accepted" | "rejected";
    title: string;
    detail: string;
  };
  linkStatus: {
    state: "idle" | "importing" | "imported" | "error";
    title: string;
    detail: string;
  };
}

export function ScannerSection({
  mode,
  onChangeMode,
  onAnalyzeUrl,
  onUploadZip,
  loading,
  zipStatus,
  linkStatus
}: ScannerSectionProps) {
  const [projectUrl, setProjectUrl] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(false);
    if (loading || mode !== "zip") return;
    const file = e.dataTransfer.files?.[0];
    if (file) {
      void onUploadZip(file);
    }
  };

  return (
    <section aria-label="Project source scanner" style={{ display: "grid", gap: 18 }}>
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="glass-card"
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            marginBottom: 16
          }}
        >
          <div>
            <h2 style={{ margin: "0 0 4px", fontSize: 18, display: "flex", alignItems: "center", gap: 8 }}>
              {mode === "zip" ? (
                <FileArchive size={19} style={{ color: "var(--accent-indigo)" }} aria-hidden="true" />
              ) : (
                <GitBranch size={19} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
              )}
              Scan Project — ZIP Folder or Git Link
            </h2>
            <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
              Choose one input mode at a time. After scanning completes, the full project
              visualization opens automatically.
            </p>
          </div>

          {/* Mutually Exclusive Mode Selector */}
          <div
            role="tablist"
            aria-label="Scan input mode"
            style={{
              display: "inline-flex",
              padding: 4,
              borderRadius: 12,
              background: "var(--bg-surface)",
              border: "1px solid var(--border-subtle)",
              gap: 4
            }}
          >
            <button
              type="button"
              role="tab"
              aria-selected={mode === "zip"}
              disabled={loading}
              className={`btn btn-sm ${mode === "zip" ? "btn-primary" : "btn-secondary"}`}
              style={{ border: "none", boxShadow: mode === "zip" ? undefined : "none" }}
              onClick={() => onChangeMode("zip")}
            >
              <FileArchive size={15} aria-hidden="true" />
              1. ZIP Folder
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "link"}
              disabled={loading}
              className={`btn btn-sm ${mode === "link" ? "btn-primary" : "btn-secondary"}`}
              style={{ border: "none", boxShadow: mode === "link" ? undefined : "none" }}
              onClick={() => onChangeMode("link")}
            >
              <GitBranch size={15} aria-hidden="true" />
              2. Git / Project Link
            </button>
          </div>
        </div>

        <AnimatePresence mode="wait">
          {mode === "zip" ? (
            <motion.div
              key="mode-zip"
              role="tabpanel"
              aria-label="Upload ZIP folder"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.18 }}
              style={{ display: "grid", gap: 12 }}
            >
              <div
                role="region"
                aria-label="ZIP archive upload dropzone"
                onDragOver={(e) => {
                  e.preventDefault();
                  if (!loading) setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={handleDrop}
                style={{
                  border: `2px dashed ${dragActive ? "var(--accent-cyan)" : "var(--border-subtle)"}`,
                  borderRadius: 14,
                  padding: "30px 18px",
                  textAlign: "center",
                  background: dragActive ? "rgba(56, 189, 248, 0.1)" : "var(--bg-surface)",
                  transition: "border-color 0.2s ease, background 0.2s ease, transform 0.2s ease",
                  transform: dragActive ? "scale(1.01)" : "scale(1)"
                }}
              >
                <UploadCloud
                  size={34}
                  aria-hidden="true"
                  style={{ color: "var(--accent-cyan)", marginBottom: 10 }}
                />
                <div style={{ fontWeight: 600, fontSize: 15 }}>
                  Drag &amp; drop a <code>.zip</code> project folder here
                </div>
                <div style={{ fontSize: 13, color: "var(--text-muted)", margin: "6px 0 16px" }}>
                  Supports Java, C, C++, Python, React, TypeScript, Go, Rust, C#, PHP, Ruby, and
                  full-stack archives.
                </div>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".zip"
                  className="sr-only"
                  aria-label="Choose ZIP file to upload"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file && !loading) {
                      void onUploadZip(file);
                    }
                    e.target.value = "";
                  }}
                />
                <motion.button
                  type="button"
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="btn btn-primary"
                  disabled={loading}
                  onClick={() => fileInputRef.current?.click()}
                >
                  {zipStatus.state === "uploading" ? (
                    <>
                      <span className="pulse-dot" />
                      Validating &amp; Visualizing...
                    </>
                  ) : (
                    <>
                      <FileArchive size={16} aria-hidden="true" />
                      Select .zip Folder &amp; Visualize
                    </>
                  )}
                </motion.button>
              </div>

              {zipStatus.state !== "idle" ? (
                <motion.div
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  role="status"
                  aria-live="polite"
                  className="sub-card"
                  style={{
                    padding: "10px 14px",
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    gap: 10
                  }}
                >
                  {zipStatus.state === "accepted" ? (
                    <span className="badge badge-ok">
                      <CheckCircle2 size={14} aria-hidden="true" />
                      {zipStatus.title}
                    </span>
                  ) : zipStatus.state === "rejected" ? (
                    <span className="badge badge-err">
                      <AlertTriangle size={14} aria-hidden="true" />
                      {zipStatus.title}
                    </span>
                  ) : (
                    <span className="badge badge-info">
                      <span className="pulse-dot" />
                      {zipStatus.title}
                    </span>
                  )}
                  <span style={{ fontSize: 13, color: "var(--text-secondary)" }}>
                    {zipStatus.detail}
                  </span>
                </motion.div>
              ) : null}
            </motion.div>
          ) : (
            <motion.div
              key="mode-link"
              role="tabpanel"
              aria-label="Scan Git or project link"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.18 }}
              style={{ display: "grid", gap: 12 }}
            >
              <div className="sub-card" style={{ padding: 18, display: "grid", gap: 12 }}>
                <label
                  htmlFor="project-url-input"
                  style={{ fontSize: 13.5, fontWeight: 600, color: "var(--text-primary)" }}
                >
                  Paste Git Repository or Project Link
                </label>
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                  <div style={{ position: "relative", flex: 1, minWidth: 240 }}>
                    <Link2
                      size={15}
                      aria-hidden="true"
                      style={{ position: "absolute", left: 10, top: 12, color: "var(--text-muted)" }}
                    />
                    <input
                      id="project-url-input"
                      type="url"
                      className="input"
                      disabled={loading}
                      aria-label="GitHub, GitLab, Bitbucket, Google Drive, Google Colab, or direct ZIP URL"
                      style={{ paddingLeft: 32, paddingRight: projectUrl ? 34 : 12 }}
                      placeholder="https://github.com/owner/repo  or  https://drive.google.com/file/d/.../view"
                      value={projectUrl}
                      onChange={(e) => setProjectUrl(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && projectUrl.trim() && !loading) {
                          void onAnalyzeUrl(projectUrl.trim());
                        }
                      }}
                    />
                    {projectUrl && !loading ? (
                      <button
                        type="button"
                        aria-label="Clear project URL"
                        onClick={() => setProjectUrl("")}
                        style={{
                          position: "absolute",
                          right: 8,
                          top: "50%",
                          transform: "translateY(-50%)",
                          border: 0,
                          background: "transparent",
                          color: "var(--text-muted)",
                          cursor: "pointer",
                          padding: 4,
                          display: "grid",
                          placeItems: "center"
                        }}
                      >
                        <X size={14} aria-hidden="true" />
                      </button>
                    ) : null}
                  </div>
                  <motion.button
                    type="button"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className="btn btn-primary"
                    disabled={loading || !projectUrl.trim()}
                    onClick={() => void onAnalyzeUrl(projectUrl.trim())}
                  >
                    {linkStatus.state === "importing" ? (
                      <>
                        <span className="pulse-dot" />
                        Fetching &amp; Visualizing...
                      </>
                    ) : (
                      <>
                        <GitBranch size={16} aria-hidden="true" />
                        Scan Link &amp; Visualize
                      </>
                    )}
                  </motion.button>
                </div>

                <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6 }}>
                  <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Supported:</span>
                  <span className="badge">GitHub Repo / Tree / File</span>
                  <span className="badge">GitLab / Bitbucket / Codeberg</span>
                  <span className="badge">Google Drive (.zip)</span>
                  <span className="badge">Google Colab (.ipynb)</span>
                  <span className="badge">Direct .zip / .tar.gz</span>
                </div>
              </div>

              {linkStatus.state !== "idle" ? (
                <motion.div
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  role="status"
                  aria-live="polite"
                  className="sub-card"
                  style={{
                    padding: "10px 14px",
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    gap: 10
                  }}
                >
                  {linkStatus.state === "imported" ? (
                    <span className="badge badge-ok">
                      <CheckCircle2 size={14} aria-hidden="true" />
                      {linkStatus.title}
                    </span>
                  ) : linkStatus.state === "error" ? (
                    <span className="badge badge-err">
                      <AlertTriangle size={14} aria-hidden="true" />
                      {linkStatus.title}
                    </span>
                  ) : (
                    <span className="badge badge-info">
                      <span className="pulse-dot" />
                      {linkStatus.title}
                    </span>
                  )}
                  <span style={{ fontSize: 13, color: "var(--text-secondary)", wordBreak: "break-word", flex: 1 }}>
                    {linkStatus.detail}
                  </span>
                  {linkStatus.state === "error" && projectUrl.trim() ? (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      disabled={loading}
                      onClick={() => void onAnalyzeUrl(projectUrl.trim())}
                    >
                      Retry Link
                    </button>
                  ) : null}
                </motion.div>
              ) : null}
            </motion.div>
          )}
        </AnimatePresence>

        <div
          style={{
            marginTop: 12,
            display: "flex",
            alignItems: "center",
            gap: 8,
            fontSize: 12.5,
            color: "var(--text-muted)"
          }}
        >
          <Shield size={14} style={{ color: "var(--ok-text)", flexShrink: 0 }} aria-hidden="true" />
          <span>
            Safe static inspection: validates archives against path traversal and never executes
            uploaded code. Only one scan source runs at a time.
          </span>
        </div>
      </motion.div>

      {loading ? <SkeletonPanel rows={5} /> : null}
    </section>
  );
}

import { useMemo } from "react";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Box,
  Cpu,
  FileCode2,
  FolderGit2,
  Layers,
  PlayCircle,
  Server,
  Sparkles,
  Terminal
} from "lucide-react";
import type { AnalysisResponse } from "../../types/api";

interface ProjectVisualizerProps {
  analysis: AnalysisResponse;
}

export function ProjectVisualizer({ analysis }: ProjectVisualizerProps) {
  const { report, compatibility, codemind_files, skipped_summary, provider, source_url } = analysis;

  const extensionBreakdown = useMemo(() => {
    const counts = new Map<string, number>();
    for (const f of codemind_files) {
      const base = f.path.split("/").pop() ?? f.path;
      const dotIdx = base.lastIndexOf(".");
      const ext = dotIdx > 0 ? base.slice(dotIdx).toLowerCase() : base;
      counts.set(ext, (counts.get(ext) ?? 0) + 1);
    }
    if (skipped_summary) {
      for (const s of skipped_summary) {
        counts.set(s.extension, (counts.get(s.extension) ?? 0) + s.count);
      }
    }
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8);
  }, [codemind_files, skipped_summary]);

  const maxExtCount = extensionBreakdown[0]?.[1] ?? 1;

  const isDocsOrAssetsOnly =
    report.project_type === "unknown" &&
    report.languages.length === 0 &&
    (codemind_files.length > 0 || report.scan_summary.skipped_files_count > 0);
  const archLabel = isDocsOrAssetsOnly ? "DOCS & ASSETS" : report.project_type.toUpperCase();

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="glass-card"
      style={{
        borderColor: "var(--border-strong)",
        boxShadow: "var(--shadow-card), var(--glow-cyan)"
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 10,
          marginBottom: 16
        }}
      >
        <div>
          <h3 style={{ margin: "0 0 4px", fontSize: 16, display: "flex", alignItems: "center", gap: 8 }}>
            <Sparkles size={17} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
            Project Architecture &amp; Structure Visualization
          </h3>
          <p style={{ margin: 0, fontSize: 12.5, color: "var(--text-muted)" }}>
            Visual topology of roots, detected languages, entry points, and file composition
            {provider ? ` • Imported via ${provider}` : ""}.
            {source_url ? (
              <>
                {" "}
                Source: <code>{source_url}</code>
              </>
            ) : null}
          </p>
        </div>
        <span className={`badge ${compatibility.compatible ? "badge-ok" : "badge-info"}`}>
          {archLabel} ARCHITECTURE
        </span>
      </div>

      {/* 4-Stage Visual Architecture Flow */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
          gap: 12,
          marginBottom: 16
        }}
      >
        {/* Node 1: Project Root & Folders */}
        <motion.div
          whileHover={{ y: -2 }}
          className="sub-card"
          style={{ borderLeft: "3px solid var(--accent-cyan)" }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "var(--accent-cyan)", display: "inline-flex", alignItems: "center", gap: 6 }}>
              <FolderGit2 size={14} aria-hidden="true" />
              1. PROJECT ROOTS
            </span>
            <ArrowRight size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
          </div>
          <div style={{ display: "grid", gap: 6, fontSize: 12.5 }}>
            <div>
              <span style={{ color: "var(--text-muted)" }}>Top Folders: </span>
              <span style={{ fontWeight: 600 }}>
                {report.structure.top_level_dirs.length > 0
                  ? report.structure.top_level_dirs.slice(0, 5).join(", ")
                  : "Root (flat)"}
              </span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>FE Roots: </span>
              <code>{report.structure.frontend_roots.join(", ") || "—"}</code>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>BE Roots: </span>
              <code>{report.structure.backend_roots.join(", ") || "—"}</code>
            </div>
          </div>
        </motion.div>

        {/* Node 2: Languages & Frameworks */}
        <motion.div
          whileHover={{ y: -2 }}
          className="sub-card"
          style={{ borderLeft: "3px solid var(--accent-indigo)" }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "var(--accent-indigo)", display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Cpu size={14} aria-hidden="true" />
              2. TECH STACK
            </span>
            <ArrowRight size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
            {report.languages.map((l) => (
              <span key={l} className="badge badge-ok" style={{ fontSize: 11 }}>
                {l}
              </span>
            ))}
            {report.frameworks.map((f) => (
              <span key={f} className="badge badge-info" style={{ fontSize: 11 }}>
                {f}
              </span>
            ))}
            {report.package_managers.map((p) => (
              <span key={p} className="badge badge-violet" style={{ fontSize: 11 }}>
                {p}
              </span>
            ))}
            {report.languages.length === 0 && report.frameworks.length === 0 ? (
              skipped_summary && skipped_summary.length > 0 ? (
                skipped_summary.slice(0, 5).map((s) => (
                  <span key={`${s.extension}-${s.reason}`} className="badge" style={{ fontSize: 11 }}>
                    {s.extension} × {s.count}
                  </span>
                ))
              ) : (
                <span style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                  Documentation / static files
                </span>
              )
            ) : null}
          </div>
        </motion.div>

        {/* Node 3: Entry Points */}
        <motion.div
          whileHover={{ y: -2 }}
          className="sub-card"
          style={{ borderLeft: "3px solid var(--accent-violet)" }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "var(--accent-violet)", display: "inline-flex", alignItems: "center", gap: 6 }}>
              <PlayCircle size={14} aria-hidden="true" />
              3. ENTRY MODULES
            </span>
            <ArrowRight size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
          </div>
          {report.entry_points.length === 0 ? (
            codemind_files.length > 0 ? (
              <div style={{ display: "grid", gap: 5 }}>
                {codemind_files.slice(0, 3).map((f) => (
                  <div key={f.path} style={{ fontSize: 12, display: "flex", alignItems: "center", gap: 6 }}>
                    <FileCode2 size={13} style={{ color: "var(--accent-cyan)", flexShrink: 0 }} aria-hidden="true" />
                    <code style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {f.path}
                    </code>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>No entry points detected</div>
            )
          ) : (
            <div style={{ display: "grid", gap: 5 }}>
              {report.entry_points.slice(0, 4).map((ep) => (
                <div key={ep.path} style={{ fontSize: 12, display: "flex", alignItems: "center", gap: 6 }}>
                  <FileCode2 size={13} style={{ color: "var(--accent-cyan)", flexShrink: 0 }} aria-hidden="true" />
                  <code style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {ep.path}
                  </code>
                </div>
              ))}
              {report.entry_points.length > 4 ? (
                <span style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                  +{report.entry_points.length - 4} more entry point(s)
                </span>
              ) : null}
            </div>
          )}
        </motion.div>

        {/* Node 4: Execution & Output */}
        <motion.div
          whileHover={{ y: -2 }}
          className="sub-card"
          style={{ borderLeft: "3px solid var(--ok-text)" }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ok-text)", display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Terminal size={14} aria-hidden="true" />
              4. BUILD &amp; RUN FLOW
            </span>
            <Server size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
          </div>
          <div style={{ display: "grid", gap: 5, fontSize: 12 }}>
            {report.build_commands.slice(0, 2).map((c, idx) => (
              <div key={`b-${idx}`} style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                <span style={{ color: "var(--text-muted)" }}>Build: </span>
                <code>{c.command}</code>
              </div>
            ))}
            {report.start_commands.slice(0, 2).map((c, idx) => (
              <div key={`s-${idx}`} style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                <span style={{ color: "var(--text-muted)" }}>Run: </span>
                <code>{c.command}</code>
              </div>
            ))}
            {report.build_commands.length === 0 && report.start_commands.length === 0 ? (
              <span style={{ color: "var(--text-muted)" }}>
                {isDocsOrAssetsOnly
                  ? "Static documentation & asset archive (no build script needed)"
                  : "No automated build/start commands"}
              </span>
            ) : null}
          </div>
        </motion.div>
      </div>

      {/* File Extension Visual Bar Breakdown */}
      {extensionBreakdown.length > 0 ? (
        <div className="sub-card" style={{ padding: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span style={{ fontSize: 13, fontWeight: 600, display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Layers size={15} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
              File Type Footprint ({codemind_files.length + report.scan_summary.skipped_files_count} total files)
            </span>
            <span style={{ fontSize: 12, color: "var(--text-muted)", display: "inline-flex", alignItems: "center", gap: 5 }}>
              <Box size={13} aria-hidden="true" />
              {report.structure.directories.length} directories
            </span>
          </div>
          <div style={{ display: "grid", gap: 8 }}>
            {extensionBreakdown.map(([ext, count], idx) => (
              <div key={ext} style={{ display: "grid", gridTemplateColumns: "92px 1fr 48px", alignItems: "center", gap: 10 }}>
                <code style={{ fontSize: 12.5, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis" }}>
                  {ext}
                </code>
                <div
                  aria-hidden="true"
                  style={{
                    height: 8,
                    borderRadius: 999,
                    background: "rgba(148,163,184,0.16)",
                    overflow: "hidden"
                  }}
                >
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.max(8, Math.round((count / maxExtCount) * 100))}%` }}
                    transition={{ duration: 0.45, delay: idx * 0.04 }}
                    style={{
                      height: "100%",
                      borderRadius: 999,
                      background:
                        idx % 3 === 0
                          ? "linear-gradient(90deg, #38bdf8, #818cf8)"
                          : idx % 3 === 1
                            ? "linear-gradient(90deg, #22c55e, #38bdf8)"
                            : "linear-gradient(90deg, #a78bfa, #818cf8)"
                    }}
                  />
                </div>
                <span className="tabular-nums" style={{ fontSize: 12.5, fontWeight: 600, textAlign: "right" }}>
                  {count}
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </motion.div>
  );
}

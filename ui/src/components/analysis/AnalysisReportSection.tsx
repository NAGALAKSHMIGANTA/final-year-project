import { lazy, Suspense, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Compass,
  Copy,
  FileCode2,
  FileText,
  Folder,
  FolderOpen,
  FolderTree,
  Package,
  Search,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  Wrench,
  X
} from "lucide-react";
import type {
  AnalysisResponse,
  FolderTreeNode,
  ThemeMode
} from "../../types/api";
import { AnimatedCounter } from "../common/AnimatedCounter";
import { SkeletonPanel } from "../common/SkeletonPanel";
import { Tooltip } from "../common/Tooltip";
import { ProjectVisualizer } from "./ProjectVisualizer";

const ChartsPanel = lazy(() =>
  import("./ChartsPanel").then((m) => ({ default: m.ChartsPanel }))
);

interface AnalysisReportSectionProps {
  analysis: AnalysisResponse | null;
  theme: ThemeMode;
  onCopy: (text: string, label: string) => void;
}

type DepSortKey = "name" | "version" | "ecosystem" | "scope" | "manifest";
type DepScopeFilter = "all" | "production" | "dev" | "optional";
type FileSortMode = "path" | "lines-desc";

interface TreeBranchProps {
  node: Record<string, FolderTreeNode>;
  parentPath: string;
  depth: number;
  expandedPaths: Record<string, boolean>;
  searchQuery: string;
  onTogglePath: (path: string) => void;
}

function collectDirectoryPaths(node: Record<string, FolderTreeNode>, parentPath = ""): string[] {
  const paths: string[] = [];
  for (const [key, value] of Object.entries(node)) {
    if (typeof value === "object" && value !== null) {
      const fullPath = parentPath ? `${parentPath}/${key}` : key;
      paths.push(fullPath);
      paths.push(...collectDirectoryPaths(value as Record<string, FolderTreeNode>, fullPath));
    }
  }
  return paths;
}

function countTreeFiles(node: Record<string, FolderTreeNode>): number {
  let count = 0;
  for (const val of Object.values(node)) {
    if (typeof val === "object" && val !== null) {
      count += countTreeFiles(val as Record<string, FolderTreeNode>);
    } else {
      count += 1;
    }
  }
  return count;
}

function filterTreeNode(node: Record<string, FolderTreeNode>, q: string): Record<string, FolderTreeNode> {
  if (!q) return node;
  const out: Record<string, FolderTreeNode> = {};
  for (const [key, val] of Object.entries(node)) {
    const keyMatches = key.toLowerCase().includes(q);
    if (typeof val === "object" && val !== null) {
      if (keyMatches) {
        out[key] = val;
      } else {
        const filteredChild = filterTreeNode(val as Record<string, FolderTreeNode>, q);
        if (Object.keys(filteredChild).length > 0) {
          out[key] = filteredChild;
        }
      }
    } else if (keyMatches) {
      out[key] = val;
    }
  }
  return out;
}

function TreeBranch({
  node,
  parentPath,
  depth,
  expandedPaths,
  searchQuery,
  onTogglePath
}: TreeBranchProps) {
  const entries = Object.entries(node).sort(([aKey, aVal], [bKey, bVal]) => {
    const aDir = typeof aVal === "object" && aVal !== null;
    const bDir = typeof bVal === "object" && bVal !== null;
    if (aDir !== bDir) return aDir ? -1 : 1;
    return aKey.localeCompare(bKey);
  });

  return (
    <>
      {entries.map(([key, value]) => {
        const isDir = typeof value === "object" && value !== null;
        const fullPath = parentPath ? `${parentPath}/${key}` : key;
        const isOpen = searchQuery ? true : (expandedPaths[fullPath] ?? depth < 2);

        if (!isDir) {
          const isCode = value === "source" || value === "test";
          return (
            <div
              key={fullPath}
              style={{
                paddingLeft: depth * 18 + 20,
                paddingTop: 3,
                paddingBottom: 3,
                display: "flex",
                alignItems: "center",
                gap: 7,
                fontSize: 13
              }}
            >
              {isCode ? (
                <FileCode2 size={14} style={{ color: "var(--accent-indigo)", flexShrink: 0 }} aria-hidden="true" />
              ) : (
                <FileText size={14} style={{ color: "var(--text-muted)", flexShrink: 0 }} aria-hidden="true" />
              )}
              <span className="mono">{key}</span>
              <span className="badge" style={{ fontSize: 10.5, padding: "0px 6px" }}>
                {String(value)}
              </span>
            </div>
          );
        }

        const dirObj = value as Record<string, FolderTreeNode>;
        const fileCount = countTreeFiles(dirObj);

        return (
          <div key={fullPath}>
            <button
              type="button"
              onClick={() => onTogglePath(fullPath)}
              aria-expanded={isOpen}
              style={{
                width: "100%",
                textAlign: "left",
                border: 0,
                background: "transparent",
                color: "var(--text-primary)",
                cursor: "pointer",
                paddingLeft: depth * 18,
                paddingTop: 4,
                paddingBottom: 4,
                display: "flex",
                alignItems: "center",
                gap: 6,
                fontSize: 13,
                fontFamily: "inherit",
                borderRadius: 6
              }}
            >
              {isOpen ? (
                <ChevronDown size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
              ) : (
                <ChevronRight size={14} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
              )}
              {isOpen ? (
                <FolderOpen size={15} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
              ) : (
                <Folder size={15} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
              )}
              <span className="mono" style={{ fontWeight: 600 }}>
                {key}
              </span>
              <span className="badge tabular-nums" style={{ fontSize: 10.5, padding: "0px 6px", marginLeft: 4 }}>
                {fileCount}
              </span>
            </button>
            {isOpen ? (
              <TreeBranch
                node={dirObj}
                parentPath={fullPath}
                depth={depth + 1}
                expandedPaths={expandedPaths}
                searchQuery={searchQuery}
                onTogglePath={onTogglePath}
              />
            ) : null}
          </div>
        );
      })}
    </>
  );
}

const CATEGORY_COLORS: Record<string, string> = {
  source: "#38bdf8",
  configuration: "#818cf8",
  documentation: "#22c55e",
  test: "#a78bfa",
  asset: "#f59e0b",
  other: "#64748b"
};

export function AnalysisReportSection({
  analysis,
  theme,
  onCopy
}: AnalysisReportSectionProps) {
  const [fileQuery, setFileQuery] = useState("");
  const [fileSort, setFileSort] = useState<FileSortMode>("path");
  const [depQuery, setDepQuery] = useState("");
  const [ecosystemFilter, setEcosystemFilter] = useState<string>("all");
  const [scopeFilter, setScopeFilter] = useState<DepScopeFilter>("all");
  const [depSortKey, setDepSortKey] = useState<DepSortKey>("name");
  const [depSortAsc, setDepSortAsc] = useState(true);
  const [selectedTech, setSelectedTech] = useState<string | null>(null);
  const [treeQuery, setTreeQuery] = useState("");
  const [expandedPaths, setExpandedPaths] = useState<Record<string, boolean>>({});

  const [openPanels, setOpenPanels] = useState({
    architecture: true,
    errors: true,
    evidence: true,
    deps: true,
    tree: true
  });

  const filteredFiles = useMemo(() => {
    const files = analysis?.codemind_files ?? [];
    const q = fileQuery.trim().toLowerCase();
    const matched = q
      ? files.filter(
          (f) =>
            f.path.toLowerCase().includes(q) ||
            (f.name ?? "").toLowerCase().includes(q) ||
            (f.language ?? "").toLowerCase().includes(q)
        )
      : files;
    return [...matched].sort((a, b) =>
      fileSort === "lines-desc" ? b.line_count - a.line_count : a.path.localeCompare(b.path)
    );
  }, [analysis, fileQuery, fileSort]);

  const totalCodeMindLines = useMemo(
    () => (analysis?.codemind_files ?? []).reduce((sum, f) => sum + f.line_count, 0),
    [analysis]
  );

  const depSummary = useMemo(() => {
    const deps = analysis?.report.dependencies ?? [];
    const byEcosystem: Record<string, number> = {};
    let prod = 0;
    let dev = 0;
    let opt = 0;
    for (const d of deps) {
      byEcosystem[d.ecosystem] = (byEcosystem[d.ecosystem] ?? 0) + 1;
      const sc = d.scope.toLowerCase();
      if (sc.includes("dev") || sc.includes("test")) dev += 1;
      else if (sc.includes("optional") || sc.includes("peer")) opt += 1;
      else prod += 1;
    }
    return { total: deps.length, byEcosystem, prod, dev, opt };
  }, [analysis]);

  const sortedDeps = useMemo(() => {
    const deps = analysis?.report.dependencies ?? [];
    const q = depQuery.trim().toLowerCase();
    const filtered = deps.filter((d) => {
      if (ecosystemFilter !== "all" && d.ecosystem !== ecosystemFilter) return false;
      const sc = d.scope.toLowerCase();
      if (scopeFilter === "dev" && !sc.includes("dev") && !sc.includes("test")) return false;
      if (scopeFilter === "optional" && !sc.includes("optional") && !sc.includes("peer")) return false;
      if (scopeFilter === "production" && (sc.includes("dev") || sc.includes("test") || sc.includes("optional") || sc.includes("peer"))) return false;
      if (!q) return true;
      return (
        d.name.toLowerCase().includes(q) ||
        d.ecosystem.toLowerCase().includes(q) ||
        d.manifest.toLowerCase().includes(q) ||
        (d.version ?? "").toLowerCase().includes(q)
      );
    });

    return [...filtered].sort((a, b) => {
      const av = (a[depSortKey] ?? "").toLowerCase();
      const bv = (b[depSortKey] ?? "").toLowerCase();
      return depSortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    });
  }, [analysis, depQuery, ecosystemFilter, scopeFilter, depSortKey, depSortAsc]);

  const filteredTree = useMemo(() => {
    const tree = analysis?.report.structure.folder_tree ?? {};
    return filterTreeNode(tree, treeQuery.trim().toLowerCase());
  }, [analysis, treeQuery]);

  const confidenceStats = useMemo(() => {
    const cb = analysis?.confidence_breakdown;
    if (cb) {
      return {
        isDocsOnly: cb.is_documentation_only,
        score: cb.overall_confidence,
        breakdown: cb
      };
    }
    const evidence = analysis?.report.evidence ?? [];
    if (evidence.length === 0) {
      return { isDocsOnly: false, score: 0, breakdown: null };
    }
    let sum = 0;
    for (const ev of evidence) {
      sum += ev.confidence === "high" ? 95 : ev.confidence === "medium" ? 68 : 35;
    }
    return { isDocsOnly: false, score: Math.round(sum / evidence.length), breakdown: null };
  }, [analysis]);

  if (!analysis) {
    return (
      <div className="glass-card" style={{ textAlign: "center", padding: "36px 20px" }}>
        <h2 style={{ margin: "0 0 8px", fontSize: 18 }}>No Project Analyzed Yet</h2>
        <p style={{ margin: 0, color: "var(--text-muted)" }}>
          Upload a <code>.zip</code> project folder or paste a Git / Project link in the Scan &amp;
          Upload panel to generate the full project analysis and visualization.
        </p>
      </div>
    );
  }

  const {
    report,
    compatibility,
    codemind_files,
    skipped_summary,
    language_stats,
    framework_details,
    entry_point_details,
    errors
  } = analysis;

  const commands = [
    ...report.build_commands.map((c) => ({ ...c, kind: "Build" as const })),
    ...report.start_commands.map((c) => ({ ...c, kind: "Start" as const }))
  ];

  const isDocsOrAssetsOnly =
    Boolean(analysis.is_documentation_only) ||
    (report.project_type === "unknown" &&
      report.languages.length === 0 &&
      (codemind_files.length > 0 || report.scan_summary.skipped_files_count > 0));

  const projectTypeLabel = isDocsOrAssetsOnly ? "docs / assets" : report.project_type;
  const categoryEntries = Object.entries(report.structure.file_counts_by_category).filter(
    ([, count]) => count > 0
  );
  const categoryTotal = categoryEntries.reduce((sum, [, count]) => sum + count, 0);

  const confidencePercent = (conf: string) =>
    conf === "high" ? 95 : conf === "medium" ? 68 : 35;

  const toggleSort = (key: DepSortKey) => {
    if (depSortKey === key) {
      setDepSortAsc((prev) => !prev);
    } else {
      setDepSortKey(key);
      setDepSortAsc(true);
    }
  };

  const renderDepSortIcon = (key: DepSortKey) => {
    if (depSortKey !== key) return <ArrowUpDown size={12} aria-hidden="true" />;
    return depSortAsc ? <ArrowUp size={12} aria-hidden="true" /> : <ArrowDown size={12} aria-hidden="true" />;
  };

  const handleTogglePath = (path: string) => {
    setExpandedPaths((prev) => {
      const current = prev[path] ?? path.split("/").length <= 2;
      return { ...prev, [path]: !current };
    });
  };

  const handleExpandAllTree = (expand: boolean) => {
    const allPaths = collectDirectoryPaths(report.structure.folder_tree);
    const next: Record<string, boolean> = {};
    for (const p of allPaths) {
      next[p] = expand;
    }
    setExpandedPaths(next);
  };

  const verifiedHealth = compatibility.verified_health_endpoints ?? [];
  const recommendedHealth = compatibility.recommended_endpoints ?? [];
  const missingConfig = compatibility.missing_config ?? [];
  const requiredPorts = compatibility.required_ports ?? [];
  const requiredEnv = compatibility.required_env_vars ?? [];

  return (
    <section aria-label="Analysis Report" style={{ display: "grid", gap: 18 }}>
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card"
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            marginBottom: 14
          }}
        >
          <div>
            <h2 style={{ margin: "0 0 4px", fontSize: 18 }}>
              Analysis Report — {report.project_id ?? "Project"}
            </h2>
            <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
              {isDocsOrAssetsOnly
                ? `No executable application detected — archive contains ${codemind_files.length} documentation/text file(s) and ${report.scan_summary.skipped_files_count} binary/asset file(s) across ${report.structure.directories.length} directories.`
                : compatibility.reason}
            </div>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <span className="badge badge-info">Type: {projectTypeLabel}</span>
            <span className={`badge ${compatibility.compatible ? "badge-ok" : "badge-warn"}`}>
              {compatibility.compatible
                ? "Deploy Compatible"
                : isDocsOrAssetsOnly
                  ? "Docs / Assets Only"
                  : "Not Deployable (v1)"}
            </span>
            {confidenceStats.score !== null ? (
              <Tooltip content={confidenceStats.breakdown?.explanation ?? "Evidence-weighted detection confidence"}>
                <span
                  className={`badge tabular-nums ${
                    confidenceStats.score >= 80
                      ? "badge-ok"
                      : confidenceStats.score >= 50
                        ? "badge-warn"
                        : "badge-info"
                  }`}
                >
                  Confidence: {confidenceStats.score}%
                </span>
              </Tooltip>
            ) : (
              <span className="badge">Docs Archive (No App)</span>
            )}
          </div>
        </div>

        {/* Interactive Technology & Framework Badges */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
          {(language_stats && language_stats.length > 0
            ? language_stats
            : report.languages.map((l) => ({ name: l, file_count: 0, percentage: 0, evidence: [] }))
          ).map((lang) => (
            <Tooltip
              key={lang.name}
              content={
                lang.file_count > 0
                  ? `${lang.name}: ${lang.file_count} file(s) (${lang.percentage}% of source) — click to filter`
                  : `Click to filter evidence for ${lang.name}`
              }
            >
              <button
                type="button"
                className={`badge ${selectedTech === lang.name ? "badge-info" : "badge-ok"}`}
                style={{ cursor: "pointer" }}
                aria-pressed={selectedTech === lang.name}
                onClick={() => setSelectedTech((prev) => (prev === lang.name ? null : lang.name))}
              >
                {lang.name}
                {lang.percentage > 0 ? ` (${lang.percentage}%)` : ""}
              </button>
            </Tooltip>
          ))}
          {(framework_details && framework_details.length > 0
            ? framework_details
            : report.frameworks.map((f) => ({ name: f, version: null, confidence: "medium" as const, evidence_files: [], reason: "" }))
          ).map((fw) => (
            <Tooltip
              key={fw.name}
              content={`${fw.name}${fw.version ? ` ${fw.version}` : ""} (${fw.confidence}) — click to filter`}
            >
              <button
                type="button"
                className={`badge ${selectedTech === fw.name ? "badge-info" : "badge-ok"}`}
                style={{ cursor: "pointer" }}
                aria-pressed={selectedTech === fw.name}
                onClick={() => setSelectedTech((prev) => (prev === fw.name ? null : fw.name))}
              >
                {fw.name}
                {fw.version ? ` ${fw.version}` : ""}
              </button>
            </Tooltip>
          ))}
          {report.package_managers.map((pm) => (
            <Tooltip key={pm} content={`Package manager: ${pm}`}>
              <button
                type="button"
                className={`badge ${selectedTech === pm ? "badge-info" : ""}`}
                style={{ cursor: "pointer" }}
                aria-pressed={selectedTech === pm}
                onClick={() => setSelectedTech((prev) => (prev === pm ? null : pm))}
              >
                {pm}
              </button>
            </Tooltip>
          ))}
          {selectedTech ? (
            <button
              type="button"
              className="badge badge-warn"
              style={{ cursor: "pointer" }}
              onClick={() => setSelectedTech(null)}
            >
              <X size={12} aria-hidden="true" />
              Clear filter: {selectedTech}
            </button>
          ) : null}
        </div>

        {/* File & Scan Statistics */}
        <div className="kpi-grid">
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Files Scanned</div>
            <div style={{ fontSize: 22, fontWeight: 700, marginTop: 2 }}>
              <AnimatedCounter value={report.scan_summary.total_files_scanned} />
            </div>
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              Skipped: {report.scan_summary.skipped_files_count}
              {report.scan_summary.truncated ? " (Truncated)" : ""}
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Total Size</div>
            <div style={{ fontSize: 22, fontWeight: 700, marginTop: 2 }}>
              <AnimatedCounter
                value={report.scan_summary.total_size_bytes / 1024}
                decimals={1}
                suffix=" KB"
              />
            </div>
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              Ignored dirs: {report.scan_summary.ignored_dirs_encountered.length}
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Frontend / Backend Roots</div>
            <div style={{ fontSize: 13.5, fontWeight: 600, marginTop: 4 }}>
              FE: <code>{report.structure.frontend_roots.join(", ") || "—"}</code>
            </div>
            <div style={{ fontSize: 13.5, fontWeight: 600, marginTop: 2 }}>
              BE: <code>{report.structure.backend_roots.join(", ") || "—"}</code>
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>CodeMind Ready Files</div>
            <div style={{ fontSize: 22, fontWeight: 700, marginTop: 2 }}>
              <AnimatedCounter value={codemind_files.length} />
            </div>
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              {totalCodeMindLines.toLocaleString()} indexable lines
            </div>
          </div>
        </div>

        {/* Language Breakdown Table when languages exist */}
        {language_stats && language_stats.length > 0 ? (
          <div className="sub-card" style={{ marginTop: 14, padding: 12 }}>
            <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 8, color: "var(--text-secondary)" }}>
              Confirmed Programming Languages (Source File Breakdown)
            </div>
            <div style={{ display: "grid", gap: 8 }}>
              {language_stats.map((lang) => (
                <div
                  key={lang.name}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "130px 1fr 120px",
                    alignItems: "center",
                    gap: 10,
                    fontSize: 12.5
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{lang.name}</span>
                  <div
                    aria-hidden="true"
                    style={{
                      height: 7,
                      borderRadius: 999,
                      background: "rgba(148,163,184,0.18)",
                      overflow: "hidden"
                    }}
                  >
                    <div
                      style={{
                        width: `${Math.max(6, lang.percentage)}%`,
                        height: "100%",
                        background: "linear-gradient(90deg, #38bdf8, #818cf8)"
                      }}
                    />
                  </div>
                  <span className="tabular-nums" style={{ textAlign: "right", color: "var(--text-muted)" }}>
                    {lang.file_count} file(s) • {lang.percentage}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {/* Category Composition Bar */}
        {categoryTotal > 0 ? (
          <div style={{ marginTop: 14 }}>
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 8, marginBottom: 6 }}>
              <span style={{ fontSize: 12, fontWeight: 600, color: "var(--text-secondary)" }}>
                File Category Distribution
              </span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
                {categoryEntries.map(([cat, count]) => (
                  <span key={cat} style={{ fontSize: 11.5, color: "var(--text-muted)", display: "inline-flex", alignItems: "center", gap: 5 }}>
                    <span
                      style={{
                        width: 8,
                        height: 8,
                        borderRadius: "50%",
                        background: CATEGORY_COLORS[cat] ?? "#64748b"
                      }}
                    />
                    {cat}: <strong className="tabular-nums">{count}</strong>
                  </span>
                ))}
              </div>
            </div>
            <div
              aria-hidden="true"
              style={{
                display: "flex",
                height: 8,
                borderRadius: 999,
                overflow: "hidden",
                background: "var(--bg-surface)"
              }}
            >
              {categoryEntries.map(([cat, count]) => (
                <Tooltip key={cat} content={`${cat}: ${count} file(s)`}>
                  <div
                    style={{
                      width: `${(count / categoryTotal) * 100}%`,
                      height: "100%",
                      background: CATEGORY_COLORS[cat] ?? "#64748b"
                    }}
                  />
                </Tooltip>
              ))}
            </div>
          </div>
        ) : null}

        {skipped_summary && skipped_summary.length > 0 ? (
          <div
            className="sub-card"
            style={{
              marginTop: 14,
              padding: 12,
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: 8
            }}
          >
            <span style={{ fontSize: 12.5, fontWeight: 600, color: "var(--text-secondary)" }}>
              Excluded Binary &amp; Non-Text Assets ({report.scan_summary.skipped_files_count}):
            </span>
            {skipped_summary.map((s) => (
              <span key={`${s.extension}-${s.reason}`} className="badge tabular-nums">
                <code>{s.extension}</code> × {s.count} ({s.reason.replace(/_/g, " ")})
              </span>
            ))}
          </div>
        ) : null}
      </motion.div>

      <ProjectVisualizer analysis={analysis} />

      <Suspense fallback={<SkeletonPanel rows={4} />}>
        <ChartsPanel report={report} theme={theme} />
      </Suspense>

      {/* Commands & CodeMind Indexable Files */}
      <div className="grid-2">
        <div className="glass-card">
          <h3 style={{ margin: "0 0 12px", fontSize: 15, display: "flex", alignItems: "center", gap: 8 }}>
            <Terminal size={16} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
            Suggested Build &amp; Start Commands ({commands.length})
          </h3>
          {commands.length === 0 ? (
            <p style={{ margin: 0, color: "var(--text-muted)", fontSize: 13.5 }}>
              {isDocsOrAssetsOnly
                ? "No build or start commands applicable (documentation/assets archive)."
                : "No verified build or start commands found in project manifests."}
            </p>
          ) : (
            <div style={{ display: "grid", gap: 10 }}>
              {commands.map((cmd, idx) => (
                <motion.div
                  key={`${cmd.kind}-${cmd.command}-${idx}`}
                  whileHover={{ y: -1 }}
                  className="sub-card"
                  style={{
                    padding: 12,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10
                  }}
                >
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6, marginBottom: 4 }}>
                      <span className="badge badge-info">{cmd.kind}</span>
                      <span className={`badge ${cmd.verified ? "badge-ok" : "badge-warn"}`}>
                        {cmd.verified ? "Verified" : "Unverified"}
                      </span>
                      <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        dir: <code>{cmd.working_dir}</code>
                      </span>
                    </div>
                    <code style={{ fontSize: 13, wordBreak: "break-all", fontWeight: 600 }}>
                      {cmd.command}
                    </code>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 3 }}>
                      {cmd.reason} ({cmd.source_file})
                    </div>
                  </div>
                  <Tooltip content={`Copy ${cmd.kind.toLowerCase()} command`}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-icon"
                      aria-label={`Copy command ${cmd.command}`}
                      onClick={() => onCopy(cmd.command, `${cmd.kind} command`)}
                    >
                      <Copy size={15} aria-hidden="true" />
                    </button>
                  </Tooltip>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Section 5: CodeMind Indexable Files */}
        <div className="glass-card">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 12 }}>
            <h3 style={{ margin: 0, fontSize: 15, display: "flex", alignItems: "center", gap: 8 }}>
              <FileCode2 size={16} style={{ color: "var(--accent-indigo)" }} aria-hidden="true" />
              CodeMind Indexable Files ({filteredFiles.length})
            </h3>
            <div style={{ display: "flex", gap: 6 }}>
              <button
                type="button"
                className={`chip-btn ${fileSort === "path" ? "active" : ""}`}
                onClick={() => setFileSort("path")}
              >
                Name
              </button>
              <button
                type="button"
                className={`chip-btn ${fileSort === "lines-desc" ? "active" : ""}`}
                onClick={() => setFileSort("lines-desc")}
              >
                Lines
              </button>
            </div>
          </div>

          <div style={{ position: "relative", marginBottom: 10 }}>
            <Search
              size={15}
              aria-hidden="true"
              style={{ position: "absolute", left: 10, top: 11, color: "var(--text-muted)" }}
            />
            <input
              type="text"
              className="input"
              aria-label="Filter CodeMind indexable files"
              placeholder="Search by filename, path, or language..."
              value={fileQuery}
              onChange={(e) => setFileQuery(e.target.value)}
              style={{ paddingLeft: 32, paddingRight: fileQuery ? 32 : 12 }}
            />
            {fileQuery ? (
              <button
                type="button"
                aria-label="Clear file filter"
                onClick={() => setFileQuery("")}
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

          <div style={{ maxHeight: 280, overflowY: "auto", display: "grid", gap: 6 }}>
            {filteredFiles.length === 0 ? (
              <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                No matching indexable files.
              </div>
            ) : (
              filteredFiles.map((f) => (
                <div
                  key={f.path}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                    padding: "7px 10px",
                    borderRadius: 8,
                    background: "var(--bg-surface)",
                    fontSize: 12.5
                  }}
                >
                  <div style={{ minWidth: 0, display: "grid" }}>
                    <code style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 600 }}>
                      {f.path}
                    </code>
                    <span style={{ fontSize: 11, color: "var(--text-muted)" }}>
                      {f.language ?? f.category ?? "Text"}
                      {typeof f.size_bytes === "number" ? ` • ${(f.size_bytes / 1024).toFixed(1)} KB` : ""}
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
                    <span className="badge badge-ok" style={{ fontSize: 10.5 }}>
                      {f.indexing_status ?? "indexed"}
                    </span>
                    <span className="badge tabular-nums">{f.line_count} lines</span>
                    <button
                      type="button"
                      className="btn btn-secondary btn-icon"
                      style={{ padding: 4 }}
                      aria-label={`Copy path ${f.path}`}
                      onClick={() => onCopy(f.path, "File path")}
                    >
                      <Copy size={12} aria-hidden="true" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Section 1: Entry Points & Deployment Compatibility */}
      <div className="glass-card">
        <button
          type="button"
          className="btn btn-secondary"
          aria-expanded={openPanels.architecture}
          onClick={() => setOpenPanels((p) => ({ ...p, architecture: !p.architecture }))}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <Compass size={16} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
            Entry Points &amp; Deployment Compatibility ({entry_point_details?.length ?? report.entry_points.length} entry point
            {(entry_point_details?.length ?? report.entry_points.length) === 1 ? "" : "s"})
          </span>
          {openPanels.architecture ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
        <AnimatePresence initial={false}>
          {openPanels.architecture ? (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
              style={{ overflow: "hidden", paddingTop: 14 }}
            >
              <div className="grid-2">
                <div className="sub-card">
                  <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 10 }}>
                    Verified Entry Points
                  </div>
                  {(entry_point_details && entry_point_details.length > 0) ? (
                    <div style={{ display: "grid", gap: 8 }}>
                      {entry_point_details.map((ep) => (
                        <div
                          key={`${ep.entry_type}-${ep.path}`}
                          style={{
                            padding: "9px 11px",
                            borderRadius: 8,
                            background: "var(--bg-elevated)",
                            border: "1px solid var(--border-subtle)"
                          }}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                            <code style={{ fontSize: 12.5, wordBreak: "break-all", fontWeight: 600 }}>{ep.path}</code>
                            <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
                              <span className="badge badge-info">{ep.language}</span>
                              <span className="badge badge-violet">{ep.framework}</span>
                              <span className={`badge ${ep.confidence === "high" ? "badge-ok" : "badge-warn"}`}>
                                {ep.confidence.toUpperCase()}
                              </span>
                            </div>
                          </div>
                          <div style={{ fontSize: 11.5, color: "var(--text-secondary)", marginTop: 4, fontWeight: 600 }}>
                            Type: {ep.entry_type}
                          </div>
                          <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>
                            {ep.evidence}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : report.entry_points.length > 0 ? (
                    <div style={{ display: "grid", gap: 8 }}>
                      {report.entry_points.map((ep) => (
                        <div
                          key={`${ep.role}-${ep.path}`}
                          style={{
                            padding: "8px 10px",
                            borderRadius: 8,
                            background: "var(--bg-elevated)",
                            border: "1px solid var(--border-subtle)"
                          }}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                            <code style={{ fontSize: 12.5, wordBreak: "break-all" }}>{ep.path}</code>
                            <span className="badge badge-info">{ep.role}</span>
                          </div>
                          <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 3 }}>
                            {ep.reason}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                      {isDocsOrAssetsOnly
                        ? "Documentation/asset-only archive — no executable entry point present."
                        : "No entry points identified."}
                    </div>
                  )}
                </div>

                <div className="sub-card" style={{ display: "grid", gap: 12, alignContent: "start" }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
                      <ShieldCheck size={15} style={{ color: "var(--ok-text)" }} aria-hidden="true" />
                      Deployment Stack &amp; Runtime
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
                      {compatibility.matched_stacks.length > 0 ? (
                        compatibility.matched_stacks.map((stack) => (
                          <span key={stack} className="badge badge-ok">
                            {stack}
                          </span>
                        ))
                      ) : (
                        <span className="badge badge-warn">No matched deployment stack</span>
                      )}
                      {compatibility.runtime && compatibility.runtime !== "Unknown" ? (
                        <span className="badge badge-info">Runtime: {compatibility.runtime}</span>
                      ) : null}
                    </div>
                    {requiredPorts.length > 0 ? (
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                        {requiredPorts.map((p) => (
                          <span key={`${p.port}-${p.source}`} className="badge">
                            Port <code>{p.port}</code> ({p.source})
                          </span>
                        ))}
                      </div>
                    ) : null}
                  </div>

                  {requiredEnv.length > 0 ? (
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 6 }}>
                        Referenced Environment Variables (Names Only)
                      </div>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                        {requiredEnv.map((v) => (
                          <code key={v} className="badge">
                            {v}
                          </code>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  <div>
                    <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 6 }}>
                      Verified Health Check Endpoints
                    </div>
                    {verifiedHealth.length > 0 ? (
                      <div style={{ display: "grid", gap: 6 }}>
                        {verifiedHealth.map((h) => (
                          <div key={`${h.path}-${h.file}`} style={{ fontSize: 12.5 }}>
                            <span className="badge badge-ok">
                              <CheckCircle2 size={12} aria-hidden="true" />
                              <code>{h.path}</code>
                            </span>{" "}
                            <span style={{ color: "var(--text-muted)" }}>
                              verified in <code>{h.file}:{h.line}</code> ({h.source})
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                        No existing health check route verified in scanned source files.
                      </div>
                    )}
                  </div>

                  {recommendedHealth.length > 0 ? (
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 6 }}>
                        Recommended Health / Availability Checks
                      </div>
                      <div style={{ display: "grid", gap: 6 }}>
                        {recommendedHealth.map((rec) => (
                          <div key={rec.path} style={{ fontSize: 12.5 }}>
                            <span className="badge badge-info">
                              Recommended: <code>{rec.path}</code>
                            </span>{" "}
                            <span style={{ color: "var(--text-muted)" }}>{rec.reason}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {missingConfig.length > 0 ? (
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 6 }}>
                        Missing / Optional Deployment Configuration
                      </div>
                      <div style={{ display: "grid", gap: 6 }}>
                        {missingConfig.map((m, i) => (
                          <div
                            key={`${m.item}-${i}`}
                            style={{
                              padding: "7px 9px",
                              borderRadius: 8,
                              background: "var(--bg-elevated)",
                              border: "1px solid var(--border-subtle)",
                              fontSize: 12
                            }}
                          >
                            <div style={{ fontWeight: 600 }}>
                              {m.item} <span className="badge">{m.severity}</span>
                            </div>
                            <div style={{ color: "var(--text-muted)", marginTop: 2 }}>{m.detail}</div>
                            <div style={{ color: "var(--accent-cyan)", marginTop: 2 }}>Fix: {m.how_to_fix}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>

      {/* Step 12: Error & Configuration Diagnostics */}
      {errors && errors.length > 0 ? (
        <div className="glass-card">
          <button
            type="button"
            className="btn btn-secondary"
            aria-expanded={openPanels.errors}
            onClick={() => setOpenPanels((p) => ({ ...p, errors: !p.errors }))}
            style={{ width: "100%", justifyContent: "space-between" }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
              <Wrench size={16} style={{ color: "var(--warn-text)" }} aria-hidden="true" />
              Detected Code &amp; Configuration Issues ({errors.length})
            </span>
            {openPanels.errors ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
          </button>
          <AnimatePresence initial={false}>
            {openPanels.errors ? (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.22 }}
                style={{ overflow: "hidden", paddingTop: 14 }}
              >
                <div style={{ display: "grid", gap: 10 }}>
                  {errors.map((err, idx) => (
                    <div
                      key={`${err.error_type}-${err.affected_file}-${idx}`}
                      className="sub-card"
                      style={{
                        borderLeft: `3px solid ${
                          err.severity === "error"
                            ? "var(--err-text)"
                            : err.severity === "warning"
                              ? "var(--warn-text)"
                              : "var(--accent-cyan)"
                        }`
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, marginBottom: 4 }}>
                        <span style={{ fontWeight: 600, fontSize: 13.5, display: "inline-flex", alignItems: "center", gap: 6 }}>
                          <ShieldAlert size={14} aria-hidden="true" />
                          {err.error_type}
                        </span>
                        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                          <code>{err.affected_file}</code>
                          <span
                            className={`badge ${
                              err.severity === "error"
                                ? "badge-err"
                                : err.severity === "warning"
                                  ? "badge-warn"
                                  : "badge-info"
                            }`}
                          >
                            {err.severity.toUpperCase()}
                          </span>
                        </div>
                      </div>
                      <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>{err.description}</div>
                      <div style={{ fontSize: 12.5, color: "var(--accent-cyan)", marginTop: 4 }}>
                        Suggested Fix: {err.suggested_fix}
                      </div>
                    </div>
                  ))}
                </div>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>
      ) : null}

      {/* Section 2: Detection Confidence & Evidence */}
      <div className="glass-card">
        <button
          type="button"
          className="btn btn-secondary"
          aria-expanded={openPanels.evidence}
          onClick={() => setOpenPanels((p) => ({ ...p, evidence: !p.evidence }))}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <span>
            Detection Confidence &amp; Evidence ({report.evidence.length})
            {confidenceStats.score !== null ? ` — Overall ${confidenceStats.score}%` : " — Documentation Archive"}
          </span>
          {openPanels.evidence ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
        <AnimatePresence initial={false}>
          {openPanels.evidence ? (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
              style={{ overflow: "hidden", paddingTop: 14 }}
            >
              {confidenceStats.breakdown ? (
                confidenceStats.breakdown.is_documentation_only ? (
                  <div
                    className="sub-card"
                    style={{ marginBottom: 12, borderLeft: "3px solid var(--accent-cyan)", fontSize: 13 }}
                  >
                    <strong>Documentation / Asset Archive:</strong> {confidenceStats.breakdown.explanation}
                  </div>
                ) : (
                  <div style={{ display: "grid", gap: 10, marginBottom: 14 }}>
                    <div className="kpi-grid">
                      {[
                        { label: "Language Confidence", val: confidenceStats.breakdown.language_confidence },
                        { label: "Framework Confidence", val: confidenceStats.breakdown.framework_confidence },
                        { label: "Entry Point Confidence", val: confidenceStats.breakdown.entry_point_confidence },
                        { label: "Deployment Confidence", val: confidenceStats.breakdown.deployment_confidence }
                      ].map((item) => (
                        <div key={item.label} className="sub-card" style={{ padding: 10 }}>
                          <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{item.label}</div>
                          <div className="tabular-nums" style={{ fontSize: 19, fontWeight: 700, marginTop: 2 }}>
                            {item.val}%
                          </div>
                        </div>
                      ))}
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                      {confidenceStats.breakdown.explanation} Readiness:{" "}
                      <strong>{confidenceStats.breakdown.deployment_readiness.replace("_", " ")}</strong>.
                    </div>
                  </div>
                )
              ) : null}

              {report.evidence.length === 0 ? (
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  {isDocsOrAssetsOnly
                    ? "This archive contains documentation and binary/asset files without an executable software application."
                    : "No confirmed evidence items. See unknowns below."}
                </div>
              ) : (
                <div style={{ display: "grid", gap: 10 }}>
                  {report.evidence
                    .filter((ev) => !selectedTech || ev.value === selectedTech)
                    .map((ev, idx) => {
                      const pct = confidencePercent(ev.confidence);
                      return (
                        <div
                          key={`${ev.kind}-${ev.value}-${idx}`}
                          className="sub-card"
                          style={{ padding: 12 }}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                            <div>
                              <strong>{ev.value}</strong>{" "}
                              <span className="badge">{ev.kind}</span>
                            </div>
                            <span className={`badge tabular-nums ${ev.confidence === "high" ? "badge-ok" : "badge-warn"}`}>
                              {ev.confidence.toUpperCase()} ({pct}%)
                            </span>
                          </div>
                          <div style={{ fontSize: 12.5, color: "var(--text-muted)", margin: "4px 0 8px" }}>
                            {ev.reason} {ev.file ? `— ${ev.file}` : ""}
                          </div>
                          <div
                            aria-hidden="true"
                            style={{
                              height: 6,
                              borderRadius: 999,
                              background: "rgba(148,163,184,0.2)",
                              overflow: "hidden"
                            }}
                          >
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${pct}%` }}
                              transition={{ duration: 0.45 }}
                              style={{
                                height: "100%",
                                background:
                                  ev.confidence === "high"
                                    ? "linear-gradient(90deg, #22c55e, #38bdf8)"
                                    : "linear-gradient(90deg, #f59e0b, #38bdf8)"
                              }}
                            />
                          </div>
                        </div>
                      );
                    })}
                </div>
              )}

              {report.unknowns.length > 0 ? (
                <div
                  style={{
                    marginTop: 12,
                    padding: 12,
                    borderRadius: 10,
                    background: "var(--warn-bg)",
                    border: "1px solid var(--warn-border)"
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 600, color: "var(--warn-text)", marginBottom: 6 }}>
                    <AlertTriangle size={15} aria-hidden="true" />
                    Unknowns / Insufficient Evidence
                  </div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
                    {report.unknowns.map((u, i) => (
                      <li key={i}>{u}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>

      {/* Section 3: Declared Dependencies */}
      <div className="glass-card">
        <button
          type="button"
          className="btn btn-secondary"
          aria-expanded={openPanels.deps}
          onClick={() => setOpenPanels((p) => ({ ...p, deps: !p.deps }))}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <Package size={16} style={{ color: "var(--accent-indigo)" }} aria-hidden="true" />
            Declared Dependencies ({report.dependencies.length})
          </span>
          {openPanels.deps ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
        <AnimatePresence initial={false}>
          {openPanels.deps ? (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
              style={{ overflow: "hidden", paddingTop: 14 }}
            >
              {depSummary.total > 0 ? (
                <div style={{ display: "grid", gap: 10, marginBottom: 12 }}>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }} role="group" aria-label="Filter dependencies by scope">
                    <button
                      type="button"
                      className={`chip-btn ${scopeFilter === "all" ? "active" : ""}`}
                      onClick={() => setScopeFilter("all")}
                    >
                      All Scopes ({depSummary.total})
                    </button>
                    <button
                      type="button"
                      className={`chip-btn ${scopeFilter === "production" ? "active" : ""}`}
                      onClick={() => setScopeFilter("production")}
                    >
                      Production ({depSummary.prod})
                    </button>
                    <button
                      type="button"
                      className={`chip-btn ${scopeFilter === "dev" ? "active" : ""}`}
                      onClick={() => setScopeFilter("dev")}
                    >
                      Development ({depSummary.dev})
                    </button>
                    {depSummary.opt > 0 ? (
                      <button
                        type="button"
                        className={`chip-btn ${scopeFilter === "optional" ? "active" : ""}`}
                        onClick={() => setScopeFilter("optional")}
                      >
                        Optional ({depSummary.opt})
                      </button>
                    ) : null}
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }} role="group" aria-label="Filter dependencies by ecosystem">
                    <button
                      type="button"
                      className={`chip-btn ${ecosystemFilter === "all" ? "active" : ""}`}
                      onClick={() => setEcosystemFilter("all")}
                    >
                      All Ecosystems
                    </button>
                    {Object.entries(depSummary.byEcosystem).map(([eco, count]) => (
                      <button
                        key={eco}
                        type="button"
                        className={`chip-btn ${ecosystemFilter === eco ? "active" : ""}`}
                        onClick={() => setEcosystemFilter(eco)}
                      >
                        {eco} ({count})
                      </button>
                    ))}
                  </div>
                </div>
              ) : null}

              <div style={{ position: "relative", marginBottom: 12 }}>
                <Search
                  size={15}
                  aria-hidden="true"
                  style={{ position: "absolute", left: 10, top: 11, color: "var(--text-muted)" }}
                />
                <input
                  type="text"
                  className="input"
                  aria-label="Filter dependencies"
                  placeholder="Filter dependencies by package, version, ecosystem, or manifest..."
                  value={depQuery}
                  onChange={(e) => setDepQuery(e.target.value)}
                  style={{ paddingLeft: 32, paddingRight: depQuery ? 32 : 12 }}
                />
                {depQuery ? (
                  <button
                    type="button"
                    aria-label="Clear dependency filter"
                    onClick={() => setDepQuery("")}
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

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th aria-sort={depSortKey === "name" ? (depSortAsc ? "ascending" : "descending") : "none"}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleSort("name")}
                        >
                          Package {renderDepSortIcon("name")}
                        </button>
                      </th>
                      <th aria-sort={depSortKey === "version" ? (depSortAsc ? "ascending" : "descending") : "none"}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleSort("version")}
                        >
                          Version {renderDepSortIcon("version")}
                        </button>
                      </th>
                      <th aria-sort={depSortKey === "ecosystem" ? (depSortAsc ? "ascending" : "descending") : "none"}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleSort("ecosystem")}
                        >
                          Ecosystem {renderDepSortIcon("ecosystem")}
                        </button>
                      </th>
                      <th aria-sort={depSortKey === "scope" ? (depSortAsc ? "ascending" : "descending") : "none"}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleSort("scope")}
                        >
                          Scope {renderDepSortIcon("scope")}
                        </button>
                      </th>
                      <th aria-sort={depSortKey === "manifest" ? (depSortAsc ? "ascending" : "descending") : "none"}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleSort("manifest")}
                        >
                          Manifest {renderDepSortIcon("manifest")}
                        </button>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {sortedDeps.length === 0 ? (
                      <tr>
                        <td colSpan={5} style={{ color: "var(--text-muted)" }}>
                          No declared dependencies found.
                        </td>
                      </tr>
                    ) : (
                      sortedDeps.map((dep, idx) => (
                        <tr key={`${dep.manifest}-${dep.name}-${idx}`}>
                          <td>
                            <code>{dep.name}</code>
                          </td>
                          <td>{dep.version ?? "—"}</td>
                          <td>
                            <span className="badge">{dep.ecosystem}</span>
                          </td>
                          <td>{dep.scope}</td>
                          <td>
                            <code>{dep.manifest}</code>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>

      {/* Section 4: Interactive Project Folder Structure */}
      <div className="glass-card">
        <button
          type="button"
          className="btn btn-secondary"
          aria-expanded={openPanels.tree}
          onClick={() => setOpenPanels((p) => ({ ...p, tree: !p.tree }))}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <FolderTree size={16} aria-hidden="true" />
            Project Folder Structure ({report.structure.directories.length} directories)
          </span>
          {openPanels.tree ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </button>
        <AnimatePresence initial={false}>
          {openPanels.tree ? (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
              style={{ overflow: "hidden", paddingTop: 14 }}
            >
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 10 }}>
                <div style={{ position: "relative", flex: 1, minWidth: 200 }}>
                  <Search
                    size={15}
                    aria-hidden="true"
                    style={{ position: "absolute", left: 10, top: 11, color: "var(--text-muted)" }}
                  />
                  <input
                    type="text"
                    className="input"
                    aria-label="Search folder structure"
                    placeholder="Search folders or filenames..."
                    value={treeQuery}
                    onChange={(e) => setTreeQuery(e.target.value)}
                    style={{ paddingLeft: 32, paddingRight: treeQuery ? 32 : 12 }}
                  />
                  {treeQuery ? (
                    <button
                      type="button"
                      aria-label="Clear folder search"
                      onClick={() => setTreeQuery("")}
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
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => handleExpandAllTree(true)}
                  >
                    Expand All
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => handleExpandAllTree(false)}
                  >
                    Collapse All
                  </button>
                </div>
              </div>

              {report.scan_summary.ignored_dirs_encountered.length > 0 ? (
                <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6, marginBottom: 10 }}>
                  <span style={{ fontSize: 12, color: "var(--text-muted)", fontWeight: 600 }}>
                    Excluded Directories:
                  </span>
                  {report.scan_summary.ignored_dirs_encountered.map((d) => (
                    <span key={d} className="badge badge-warn" style={{ fontSize: 11 }}>
                      <code>{d}</code> (excluded)
                    </span>
                  ))}
                </div>
              ) : null}

              <div
                className="sub-card"
                style={{ maxHeight: 380, overflowY: "auto", padding: 12 }}
              >
                {Object.keys(filteredTree).length === 0 ? (
                  <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                    No matching files or folders found.
                  </div>
                ) : (
                  <TreeBranch
                    node={filteredTree}
                    parentPath=""
                    depth={0}
                    expandedPaths={expandedPaths}
                    searchQuery={treeQuery.trim().toLowerCase()}
                    onTogglePath={handleTogglePath}
                  />
                )}
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>
    </section>
  );
}

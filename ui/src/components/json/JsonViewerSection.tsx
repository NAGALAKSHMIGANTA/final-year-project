import { useMemo, useState, type ReactNode } from "react";
import { Braces, Copy, Download, Search, X } from "lucide-react";
import type { DetectionReport } from "../../types/api";

interface JsonViewerSectionProps {
  report: DetectionReport | null;
  onCopy: (text: string, label: string) => void;
}

function highlightJsonValue(rawValue: string): ReactNode {
  const trimmed = rawValue.trim();
  const leadingSpaces = rawValue.slice(0, rawValue.indexOf(trimmed));
  const hasComma = trimmed.endsWith(",");
  const core = hasComma ? trimmed.slice(0, -1) : trimmed;

  let color = "#cbd5e1";
  if (core.startsWith('"')) color = "#86efac";
  else if (core === "true" || core === "false") color = "#fbbf24";
  else if (core === "null") color = "#f87171";
  else if (/^-?\d+(\.\d+)?([eE][+-]?\d+)?$/.test(core)) color = "#38bdf8";

  return (
    <>
      <span>{leadingSpaces}</span>
      <span style={{ color }}>{core}</span>
      {hasComma ? <span style={{ color: "#94a3b8" }}>,</span> : null}
    </>
  );
}

function highlightJsonLine(line: string): ReactNode {
  const keyMatch = /^(\s*)"([^"]+)":(.*)$/.exec(line);
  if (keyMatch) {
    const indent = keyMatch[1] ?? "";
    const key = keyMatch[2] ?? "";
    const rest = keyMatch[3] ?? "";
    return (
      <>
        <span>{indent}</span>
        <span style={{ color: "#7dd3fc" }}>&quot;{key}&quot;</span>
        <span style={{ color: "#94a3b8" }}>:</span>
        {highlightJsonValue(rest)}
      </>
    );
  }

  return highlightJsonValue(line);
}

export function JsonViewerSection({ report, onCopy }: JsonViewerSectionProps) {
  const [search, setSearch] = useState("");
  const [compact, setCompact] = useState(false);

  const formatted = useMemo(() => {
    if (!report) return "";
    return compact ? JSON.stringify(report) : JSON.stringify(report, null, 2);
  }, [report, compact]);

  const rawLines = useMemo(
    () => (formatted ? formatted.split("\n") : []),
    [formatted]
  );

  const matchedLines = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rawLines
      .map((line, index) => ({ line, lineNo: index + 1 }))
      .filter((item) => !q || item.line.toLowerCase().includes(q));
  }, [rawLines, search]);

  const downloadJson = () => {
    if (!report) return;
    const pretty = JSON.stringify(report, null, 2);
    const blob = new Blob([pretty], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${report.project_id ?? "detection-report"}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section aria-label="Detection JSON Viewer" className="glass-card">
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
          <h2 style={{ margin: "0 0 4px", fontSize: 18, display: "flex", alignItems: "center", gap: 8 }}>
            <Braces size={19} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
            Detection JSON Viewer (Section 10 Contract)
          </h2>
          <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
            Inspect, search, copy, or export the raw JSON contract consumed by Laxmi&apos;s backend
            and Leela&apos;s frontend.
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <button
            type="button"
            className={`chip-btn ${!compact ? "active" : ""}`}
            onClick={() => setCompact(false)}
          >
            Pretty
          </button>
          <button
            type="button"
            className={`chip-btn ${compact ? "active" : ""}`}
            onClick={() => setCompact(true)}
          >
            Minified
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={!formatted}
            onClick={() => onCopy(formatted, "Detection JSON")}
          >
            <Copy size={15} aria-hidden="true" />
            Copy JSON
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={!formatted}
            onClick={downloadJson}
          >
            <Download size={15} aria-hidden="true" />
            Export .json
          </button>
        </div>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", marginBottom: 12 }}>
        <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
          <Search
            size={15}
            aria-hidden="true"
            style={{ position: "absolute", left: 10, top: 11, color: "var(--text-muted)" }}
          />
          <input
            type="text"
            className="input"
            aria-label="Filter JSON lines"
            placeholder="Filter JSON lines by key or value..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ paddingLeft: 32, paddingRight: search ? 32 : 12 }}
          />
          {search ? (
            <button
              type="button"
              aria-label="Clear JSON filter"
              onClick={() => setSearch("")}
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
        {report ? (
          <span className="badge tabular-nums">
            {matchedLines.length} / {rawLines.length} line(s)
          </span>
        ) : null}
      </div>

      {!report ? (
        <div
          className="sub-card"
          style={{ padding: 20, color: "var(--text-muted)", fontSize: 13.5 }}
        >
          Analyze a project first to view its syntax-highlighted JSON output.
        </div>
      ) : (
        <pre className="code-block" style={{ maxHeight: 540 }}>
          {matchedLines.length === 0 ? (
            <span style={{ color: "#94a3b8" }}>No lines matched &ldquo;{search}&rdquo;.</span>
          ) : (
            matchedLines.map(({ line, lineNo }) => (
              <div key={lineNo} style={{ display: "flex", gap: 14 }}>
                {!compact ? (
                  <span
                    aria-hidden="true"
                    className="tabular-nums"
                    style={{
                      color: "#475569",
                      userSelect: "none",
                      minWidth: 34,
                      textAlign: "right",
                      flexShrink: 0
                    }}
                  >
                    {lineNo}
                  </span>
                ) : null}
                <span style={{ whiteSpace: compact ? "pre-wrap" : "pre", wordBreak: compact ? "break-all" : "normal" }}>
                  {highlightJsonLine(line)}
                </span>
              </div>
            ))
          )}
        </pre>
      )}
    </section>
  );
}

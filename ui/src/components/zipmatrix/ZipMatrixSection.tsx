import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  X
} from "lucide-react";
import type { ZipMatrixItem } from "../../types/api";
import { AnimatedCounter } from "../common/AnimatedCounter";
import { SkeletonPanel } from "../common/SkeletonPanel";

interface ZipMatrixSectionProps {
  results: ZipMatrixItem[];
  loading: boolean;
  onRefresh: () => Promise<void>;
  onExport: (results: ZipMatrixItem[], format?: "json" | "csv") => void;
}

type StatusFilter = "all" | "accept" | "reject" | "passed" | "failed";
type SortColumn = "filename" | "expected" | "actual";

export function ZipMatrixSection({
  results,
  loading,
  onRefresh,
  onExport
}: ZipMatrixSectionProps) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [sortCol, setSortCol] = useState<SortColumn>("filename");
  const [sortAsc, setSortAsc] = useState(true);

  const metrics = useMemo(() => {
    const total = results.length;
    const passed = results.filter((r) => r.passed).length;
    const accepted = results.filter((r) => r.expected === "accept").length;
    const rejected = results.filter((r) => r.expected.startsWith("reject")).length;
    const passRate = total > 0 ? Math.round((passed / total) * 100) : 0;
    return { total, passed, accepted, rejected, passRate };
  }, [results]);

  const filteredResults = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = results.filter((item) => {
      if (filter === "accept" && item.expected !== "accept") return false;
      if (filter === "reject" && !item.expected.startsWith("reject")) return false;
      if (filter === "passed" && !item.passed) return false;
      if (filter === "failed" && item.passed) return false;
      if (!q) return true;
      return (
        item.filename.toLowerCase().includes(q) ||
        item.expected.toLowerCase().includes(q) ||
        item.actual.toLowerCase().includes(q) ||
        item.detail.toLowerCase().includes(q)
      );
    });
    return [...list].sort((a, b) => {
      const cmp = a[sortCol].localeCompare(b[sortCol]);
      return sortAsc ? cmp : -cmp;
    });
  }, [results, query, filter, sortCol, sortAsc]);

  const handleSort = (col: SortColumn) => {
    if (sortCol === col) {
      setSortAsc((p) => !p);
    } else {
      setSortCol(col);
      setSortAsc(true);
    }
  };

  const renderSortIcon = (col: SortColumn) => {
    if (sortCol !== col) return <ArrowUpDown size={12} aria-hidden="true" />;
    return sortAsc ? <ArrowUp size={12} aria-hidden="true" /> : <ArrowDown size={12} aria-hidden="true" />;
  };

  const filterChips: Array<{ id: StatusFilter; label: string; count: number }> = [
    { id: "all", label: "All Archives", count: metrics.total },
    { id: "accept", label: "Valid (Accept)", count: metrics.accepted },
    { id: "reject", label: "Unsafe (Reject)", count: metrics.rejected },
    { id: "passed", label: "Verified Pass", count: metrics.passed },
    { id: "failed", label: "Mismatches", count: Math.max(0, metrics.total - metrics.passed) }
  ];

  return (
    <section aria-label="ZIP Security Matrix" style={{ display: "grid", gap: 18 }}>
      <div className="glass-card">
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
              <ShieldCheck size={19} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
              ZIP Security Matrix
              {loading ? (
                <span className="badge badge-info" style={{ fontSize: 11 }}>
                  <span className="pulse-dot" />
                  Validating
                </span>
              ) : null}
            </h2>
            <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
              Verifies valid archives and ensures path traversal, corrupted, empty, and oversized
              archives are rejected.
            </p>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-primary"
              disabled={loading}
              onClick={() => void onRefresh()}
            >
              <RefreshCw size={15} className={loading ? "spin-icon" : undefined} aria-hidden="true" />
              {loading ? "Validating..." : "Validate All ZIP Fixtures"}
            </motion.button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={results.length === 0}
              onClick={() => onExport(filteredResults, "json")}
            >
              <Download size={15} aria-hidden="true" />
              Export JSON
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={results.length === 0}
              onClick={() => onExport(filteredResults, "csv")}
            >
              <FileSpreadsheet size={15} aria-hidden="true" />
              Export CSV
            </button>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBottom: 14 }}>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Total Archives</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4 }}>
              <AnimatedCounter value={metrics.total} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Checks Passed</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4, color: "var(--ok-text)" }}>
              <AnimatedCounter value={metrics.passed} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Valid Archives</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4 }}>
              <AnimatedCounter value={metrics.accepted} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Blocked Unsafe Archives</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4, color: "var(--warn-text)" }}>
              <AnimatedCounter value={metrics.rejected} />
            </div>
          </div>
        </div>

        {results.length > 0 ? (
          <div style={{ marginBottom: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 5 }}>
              <span style={{ color: "var(--text-secondary)", fontWeight: 600 }}>
                Security Enforcement Accuracy
              </span>
              <span className="tabular-nums" style={{ fontWeight: 700, color: "var(--ok-text)" }}>
                {metrics.passRate}% ({metrics.passed}/{metrics.total})
              </span>
            </div>
            <div
              role="progressbar"
              aria-label="ZIP security validation pass rate"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={metrics.passRate}
              style={{
                height: 7,
                borderRadius: 999,
                background: "var(--bg-surface)",
                overflow: "hidden",
                border: "1px solid var(--border-subtle)"
              }}
            >
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${metrics.passRate}%` }}
                transition={{ duration: 0.45 }}
                style={{
                  height: "100%",
                  background:
                    metrics.passed === metrics.total
                      ? "linear-gradient(90deg, #22c55e, #38bdf8)"
                      : "linear-gradient(90deg, #f59e0b, #ef4444)"
                }}
              />
            </div>
          </div>
        ) : null}

        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 12, alignItems: "center" }}>
          <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
            <Search
              size={15}
              aria-hidden="true"
              style={{ position: "absolute", left: 10, top: 11, color: "var(--text-muted)" }}
            />
            <input
              type="text"
              className="input"
              aria-label="Search ZIP archives"
              placeholder="Search archive filename, status, or defect reason..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{ paddingLeft: 32, paddingRight: query ? 32 : 12 }}
            />
            {query ? (
              <button
                type="button"
                aria-label="Clear archive search"
                onClick={() => setQuery("")}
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

          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }} role="group" aria-label="Filter ZIP matrix">
            {filterChips.map((chip) => (
              <button
                key={chip.id}
                type="button"
                className={`chip-btn ${filter === chip.id ? "active" : ""}`}
                onClick={() => setFilter(chip.id)}
              >
                <span>{chip.label}</span>
                <span className="tabular-nums" style={{ opacity: 0.8 }}>
                  ({chip.count})
                </span>
              </button>
            ))}
          </div>
        </div>

        {loading && results.length === 0 ? (
          <SkeletonPanel rows={6} />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th aria-sort={sortCol === "filename" ? (sortAsc ? "ascending" : "descending") : "none"}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleSort("filename")}
                    >
                      Archive {renderSortIcon("filename")}
                    </button>
                  </th>
                  <th aria-sort={sortCol === "expected" ? (sortAsc ? "ascending" : "descending") : "none"}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleSort("expected")}
                    >
                      Expected {renderSortIcon("expected")}
                    </button>
                  </th>
                  <th aria-sort={sortCol === "actual" ? (sortAsc ? "ascending" : "descending") : "none"}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleSort("actual")}
                    >
                      Actual Status {renderSortIcon("actual")}
                    </button>
                  </th>
                  <th>Detail</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.length === 0 ? (
                  <tr>
                    <td colSpan={4} style={{ color: "var(--text-muted)", padding: "18px 12px" }}>
                      {results.length === 0
                        ? "No matrix results loaded yet. Click \"Validate All ZIP Fixtures\" to run all 15 security checks."
                        : "No archives match the current search or filter."}
                    </td>
                  </tr>
                ) : (
                  filteredResults.map((item, idx) => (
                    <motion.tr
                      key={item.filename}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.16, delay: Math.min(idx * 0.02, 0.25) }}
                    >
                      <td>
                        <code>{item.filename}</code>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            item.expected === "accept" ? "badge-info" : "badge-warn"
                          }`}
                        >
                          {item.expected}
                        </span>
                      </td>
                      <td>
                        {item.passed ? (
                          <span className="badge badge-ok">
                            <CheckCircle2 size={13} aria-hidden="true" />
                            {item.actual}
                          </span>
                        ) : (
                          <span className="badge badge-err">
                            <ShieldAlert size={13} aria-hidden="true" />
                            {item.actual}
                          </span>
                        )}
                      </td>
                      <td style={{ color: "var(--text-secondary)", fontSize: 13 }}>{item.detail}</td>
                    </motion.tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

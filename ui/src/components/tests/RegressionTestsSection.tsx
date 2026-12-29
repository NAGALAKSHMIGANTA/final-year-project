import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  CheckCircle2,
  Clock,
  Copy,
  FlaskConical,
  Play,
  Terminal,
  XCircle
} from "lucide-react";
import type { RunTestsResponse } from "../../types/api";
import { AnimatedCounter } from "../common/AnimatedCounter";

interface RegressionTestsSectionProps {
  result: RunTestsResponse | null;
  running: boolean;
  durationMs: number | null;
  onRunTests: () => Promise<void>;
  onCopy?: (text: string, label: string) => void;
}

type SuiteCategory =
  | "all"
  | "test_analyzer_regression"
  | "test_scanner"
  | "test_parsers"
  | "test_detectors"
  | "test_summary"
  | "test_zip_fixtures"
  | "test_compatibility";

type LineStatusFilter = "all" | "passed" | "failed";

function colorizeTerminalLine(line: string, index: number) {
  let color = "#cbd5e1";
  if (/\.\.\.\s*ok\s*$/i.test(line) || line.trim() === "OK") {
    color = "#4ade80";
  } else if (
    /\.\.\.\s*(FAIL|ERROR)\s*$/i.test(line) ||
    line.startsWith("FAIL:") ||
    line.startsWith("ERROR:") ||
    line.startsWith("FAILED")
  ) {
    color = "#f87171";
  } else if (line.startsWith("Ran ")) {
    color = "#38bdf8";
  } else if (line.startsWith("---") || line.startsWith("===")) {
    color = "#64748b";
  }
  return (
    <div key={index} style={{ color }}>
      {line || " "}
    </div>
  );
}

export function RegressionTestsSection({
  result,
  running,
  durationMs,
  onRunTests,
  onCopy
}: RegressionTestsSectionProps) {
  const [category, setCategory] = useState<SuiteCategory>("all");
  const [statusFilter, setStatusFilter] = useState<LineStatusFilter>("all");

  const stats = useMemo(() => {
    if (!result) {
      return { total: 0, passed: 0, failed: 0, rate: 0 };
    }
    const failed = result.failures + result.errors;
    const passed = Math.max(0, result.tests_run - failed);
    const rate = result.tests_run > 0 ? Math.round((passed / result.tests_run) * 100) : 0;
    return { total: result.tests_run, passed, failed, rate };
  }, [result]);

  const parsedSuiteSeconds = useMemo(() => {
    if (!result) return null;
    const m = /Ran\s+\d+\s+tests?\s+in\s+([\d.]+)s/i.exec(result.output);
    return m?.[1] ?? null;
  }, [result]);

  const filteredLines = useMemo(() => {
    if (!result) return [];
    let lines = result.output.split("\n");
    if (category !== "all") {
      lines = lines.filter(
        (line) =>
          line.includes(category) ||
          line.startsWith("Ran ") ||
          line.trim() === "OK" ||
          line.startsWith("FAILED")
      );
    }
    if (statusFilter === "passed") {
      lines = lines.filter(
        (line) =>
          /\.\.\.\s*ok\s*$/i.test(line) ||
          line.startsWith("Ran ") ||
          line.trim() === "OK"
      );
    } else if (statusFilter === "failed") {
      lines = lines.filter(
        (line) =>
          /\.\.\.\s*(FAIL|ERROR)\s*$/i.test(line) ||
          line.startsWith("FAIL:") ||
          line.startsWith("ERROR:") ||
          line.startsWith("FAILED") ||
          line.startsWith("AssertionError")
      );
    }
    return lines.length > 0 ? lines : ["No lines matched selected filter."];
  }, [result, category, statusFilter]);

  return (
    <section aria-label="Automated Regression Test Suite" style={{ display: "grid", gap: 18 }}>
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
              <FlaskConical size={19} style={{ color: "var(--accent-indigo)" }} aria-hidden="true" />
              Automated Regression Test Suite
              {running ? (
                <span className="badge badge-info" style={{ fontSize: 11 }}>
                  <span className="pulse-dot" />
                  Executing
                </span>
              ) : result ? (
                <span className={`badge ${result.ok ? "badge-ok" : "badge-err"}`} style={{ fontSize: 11 }}>
                  {result.ok ? "ALL PASSED" : "FAILED"}
                </span>
              ) : null}
            </h2>
            <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
              Executes <code>python -m unittest discover -s tests -v</code> across all 7 test modules.
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {result && onCopy ? (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => onCopy(result.output, "Test suite output")}
              >
                <Copy size={15} aria-hidden="true" />
                Copy Output
              </button>
            ) : null}
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-primary"
              disabled={running}
              onClick={() => void onRunTests()}
            >
              <Play size={15} aria-hidden="true" />
              {running ? "Executing Tests..." : "Run All Unittest Suites"}
            </motion.button>
          </div>
        </div>

        {/* Live Progress Bar */}
        <div style={{ marginBottom: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 6 }}>
            <span style={{ color: "var(--text-secondary)", fontWeight: 600 }}>
              {running
                ? "Running unit, regression, compatibility & ZIP security tests..."
                : result
                  ? `Success Rate: ${stats.rate}% (${stats.passed}/${stats.total} passed)`
                  : "Ready to run"}
            </span>
            {durationMs !== null || parsedSuiteSeconds !== null ? (
              <span
                className="tabular-nums"
                style={{ color: "var(--text-muted)", display: "inline-flex", alignItems: "center", gap: 6 }}
              >
                <Clock size={13} aria-hidden="true" />
                {parsedSuiteSeconds ? `Suite: ${parsedSuiteSeconds}s` : null}
                {parsedSuiteSeconds && durationMs !== null ? " • " : null}
                {durationMs !== null ? `Total: ${(durationMs / 1000).toFixed(2)}s` : null}
              </span>
            ) : null}
          </div>
          <div
            role="progressbar"
            aria-label="Test suite execution progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={running ? 68 : result ? stats.rate : 0}
            style={{
              height: 10,
              borderRadius: 999,
              background: "var(--bg-surface)",
              overflow: "hidden",
              border: "1px solid var(--border-subtle)"
            }}
          >
            <motion.div
              initial={{ width: "0%" }}
              animate={{
                width: running ? "78%" : result ? `${stats.rate}%` : "0%"
              }}
              transition={{ duration: 0.45 }}
              style={{
                height: "100%",
                background: running
                  ? "linear-gradient(90deg, #38bdf8, #818cf8)"
                  : stats.failed > 0
                    ? "linear-gradient(90deg, #ef4444, #f59e0b)"
                    : "linear-gradient(90deg, #22c55e, #38bdf8)"
              }}
            />
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBottom: 16 }}>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Total Executed</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4 }}>
              <AnimatedCounter value={stats.total} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Passed</div>
            <div
              style={{
                fontSize: 24,
                fontWeight: 700,
                marginTop: 4,
                color: "var(--ok-text)",
                display: "flex",
                alignItems: "center",
                gap: 6
              }}
            >
              <CheckCircle2 size={18} aria-hidden="true" />
              <AnimatedCounter value={stats.passed} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Failures / Errors</div>
            <div
              style={{
                fontSize: 24,
                fontWeight: 700,
                marginTop: 4,
                color: stats.failed > 0 ? "var(--err-text)" : "var(--text-primary)",
                display: "flex",
                alignItems: "center",
                gap: 6
              }}
            >
              <XCircle size={18} aria-hidden="true" />
              <AnimatedCounter value={stats.failed} />
            </div>
          </div>
          <div className="sub-card">
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Success Rate</div>
            <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4 }}>
              <AnimatedCounter value={stats.rate} suffix="%" />
            </div>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
            marginBottom: 12
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
            <Terminal size={15} style={{ color: "var(--accent-cyan)" }} aria-hidden="true" />
            <label htmlFor="suite-category-select" style={{ fontSize: 13, fontWeight: 600 }}>
              Module:
            </label>
            <select
              id="suite-category-select"
              className="select"
              style={{ width: 250 }}
              value={category}
              onChange={(e) => setCategory(e.target.value as SuiteCategory)}
            >
              <option value="all">All Test Modules</option>
              <option value="test_analyzer_regression">Analyzer Regression</option>
              <option value="test_scanner">File Scanner &amp; CodeMind</option>
              <option value="test_parsers">Manifest Parsers</option>
              <option value="test_detectors">Language &amp; Framework Detectors</option>
              <option value="test_summary">Structure &amp; Summary</option>
              <option value="test_zip_fixtures">ZIP Security Fixtures</option>
              <option value="test_compatibility">Deployment Compatibility</option>
            </select>
          </div>

          <div style={{ display: "flex", gap: 6 }} role="group" aria-label="Filter test log by outcome">
            <button
              type="button"
              className={`chip-btn ${statusFilter === "all" ? "active" : ""}`}
              onClick={() => setStatusFilter("all")}
            >
              All Lines
            </button>
            <button
              type="button"
              className={`chip-btn ${statusFilter === "passed" ? "active" : ""}`}
              onClick={() => setStatusFilter("passed")}
            >
              Passed
            </button>
            <button
              type="button"
              className={`chip-btn ${statusFilter === "failed" ? "active" : ""}`}
              onClick={() => setStatusFilter("failed")}
            >
              Failures
            </button>
          </div>
        </div>

        <motion.pre
          key={result ? `${result.tests_run}-${category}-${statusFilter}` : "empty"}
          initial={{ opacity: 0.65 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.25 }}
          className="code-block"
          aria-live="polite"
        >
          {result
            ? filteredLines.map((line, idx) => colorizeTerminalLine(line, idx))
            : "Click \"Run All Unittest Suites\" to execute live automated tests and stream output."}
        </motion.pre>
      </div>
    </section>
  );
}

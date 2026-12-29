import { motion } from "framer-motion";
import {
  Activity,
  CheckCircle2,
  FileArchive,
  Files,
  FlaskConical,
  GitBranch,
  ShieldAlert,
  ShieldCheck,
  Sparkles
} from "lucide-react";
import type {
  AnalysisResponse,
  RunTestsResponse,
  ZipMatrixItem
} from "../../types/api";
import { AnimatedCounter } from "../common/AnimatedCounter";

interface HeroSectionProps {
  analysis: AnalysisResponse | null;
  zipMatrix: ZipMatrixItem[];
  testResult: RunTestsResponse | null;
  matrixLoading: boolean;
  testsRunning: boolean;
  onSelectZipMode: () => void;
  onSelectLinkMode: () => void;
  onQuickZipCheck: () => void;
  onQuickRunTests: () => void;
}

export function HeroSection({
  analysis,
  zipMatrix,
  testResult,
  matrixLoading,
  testsRunning,
  onSelectZipMode,
  onSelectLinkMode,
  onQuickZipCheck,
  onQuickRunTests
}: HeroSectionProps) {
  const report = analysis?.report;
  const techCount = report
    ? report.languages.length + report.frameworks.length + report.package_managers.length
    : 0;
  const matrixPassed = zipMatrix.filter((z) => z.passed).length;

  const cards = [
    {
      label: "Active Project",
      value: report ? report.structure.directories.length : 0,
      sub: report
        ? `${report.project_id ?? "Scanned"} • ${report.project_type}`
        : "Upload ZIP or paste Git link",
      icon: GitBranch,
      tone: "badge-info"
    },
    {
      label: "Scanned Files",
      value: report ? report.scan_summary.total_files_scanned : 0,
      sub: report
        ? `${analysis.codemind_files.length} CodeMind indexable files`
        : "Waiting for ZIP or Git link",
      icon: Files,
      tone: "badge-ok"
    },
    {
      label: "Detected Stack Items",
      value: techCount,
      sub: report
        ? `${report.dependencies.length} declared dependencies`
        : "Java, C, C++, Python, React & more",
      icon: Activity,
      tone: "badge-violet"
    },
    {
      label: testResult ? "Regression Tests Passed" : "ZIP Matrix Verified",
      value: testResult
        ? Math.max(0, testResult.tests_run - testResult.failures - testResult.errors)
        : matrixPassed,
      sub: testResult
        ? `${testResult.tests_run} total tests (${testResult.ok ? "100% pass" : "Attention"})`
        : zipMatrix.length
          ? `${matrixPassed}/${zipMatrix.length} archives validated`
          : "Run matrix or test suite",
      icon: testResult ? CheckCircle2 : ShieldAlert,
      tone: testResult && !testResult.ok ? "badge-warn" : "badge-ok"
    }
  ];

  return (
    <motion.section
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      aria-label="Platform overview"
      style={{ display: "grid", gap: 18 }}
    >
      <div className="glass-card hero-card">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 18
          }}
        >
          <div style={{ maxWidth: 700 }}>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <span className="badge badge-info">
                <Sparkles size={13} aria-hidden="true" />
                Enterprise Project Intelligence
              </span>
              <span className="badge badge-ok">
                <span className="pulse-dot" />
                Zero-Execution Scanner
              </span>
              {report ? (
                <span className="badge badge-violet">
                  Active: {report.project_id ?? "Project"}
                </span>
              ) : null}
            </div>
            <h1
              style={{
                margin: "0 0 8px",
                fontSize: "clamp(1.38rem, 2.5vw, 1.95rem)",
                lineHeight: 1.2,
                letterSpacing: "-0.02em"
              }}
            >
              Universal AI Engineering &amp; Project Visualizer
            </h1>
            <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 14.5 }}>
              Upload a <code>.zip</code> project folder or paste a Git / Google Drive link — one
              source at a time — to inspect multi-language architectures (Java, C, C++, Python,
              React, Go, Rust) and generate instant visual insights.
            </p>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-primary"
              onClick={onSelectZipMode}
            >
              <FileArchive size={14} aria-hidden="true" />
              Upload ZIP Folder
            </motion.button>
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-secondary"
              onClick={onSelectLinkMode}
            >
              <GitBranch size={14} aria-hidden="true" />
              Scan Git Link
            </motion.button>
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-secondary"
              disabled={matrixLoading}
              onClick={onQuickZipCheck}
            >
              <ShieldCheck size={14} aria-hidden="true" />
              {matrixLoading ? "Validating..." : "Security Matrix"}
            </motion.button>
            <motion.button
              type="button"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="btn btn-secondary"
              disabled={testsRunning}
              onClick={onQuickRunTests}
            >
              <FlaskConical size={14} aria-hidden="true" />
              {testsRunning ? "Running..." : "Run Tests"}
            </motion.button>
          </div>
        </div>
      </div>

      <div className="kpi-grid">
        {cards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <motion.div
              key={card.label}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3, delay: 0.05 * idx }}
              whileHover={{ y: -3 }}
              className="glass-card"
              style={{ padding: 16 }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 12.5, color: "var(--text-muted)", fontWeight: 600 }}>
                  {card.label}
                </span>
                <span className={`badge ${card.tone}`} style={{ padding: 6 }}>
                  <Icon size={15} aria-hidden="true" />
                </span>
              </div>
              <div style={{ fontSize: 28, fontWeight: 700, margin: "8px 0 4px", letterSpacing: "-0.02em" }}>
                <AnimatedCounter value={card.value} />
              </div>
              <div
                style={{
                  fontSize: 12.5,
                  color: "var(--text-muted)",
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis"
                }}
                title={card.sub}
              >
                {card.sub}
              </div>
            </motion.div>
          );
        })}
      </div>
    </motion.section>
  );
}

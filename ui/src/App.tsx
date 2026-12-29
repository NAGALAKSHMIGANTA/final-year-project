import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Menu, Moon, RefreshCw, Sun } from "lucide-react";
import {
  analyzeProjectUrl,
  ApiError,
  executeRegressionSuite,
  fetchHealth,
  fetchZipSecurityMatrix,
  uploadZipArchive
} from "./api/client";
import { AnalysisReportSection } from "./components/analysis/AnalysisReportSection";
import { BackgroundParticles } from "./components/common/BackgroundParticles";
import { ToastContainer } from "./components/common/ToastContainer";
import { HeroSection } from "./components/dashboard/HeroSection";
import { JsonViewerSection } from "./components/json/JsonViewerSection";
import { Sidebar } from "./components/layout/Sidebar";
import { ScannerSection, type ScanInputMode } from "./components/scanner/ScannerSection";
import { RegressionTestsSection } from "./components/tests/RegressionTestsSection";
import { ZipMatrixSection } from "./components/zipmatrix/ZipMatrixSection";
import type {
  AnalysisResponse,
  NavSection,
  RunTestsResponse,
  ThemeMode,
  ToastItem,
  ZipMatrixItem
} from "./types/api";

function getInitialTheme(): ThemeMode {
  try {
    const saved = window.localStorage.getItem("universal-ai-theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // Ignore storage errors in restricted environments
  }
  return "dark";
}

export default function App() {
  const [theme, setTheme] = useState<ThemeMode>(getInitialTheme);
  const [activeSection, setActiveSection] = useState<NavSection>("overview");
  const [mobileOpen, setMobileOpen] = useState(false);

  const [scanMode, setScanMode] = useState<ScanInputMode>("zip");
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [scanLoading, setScanLoading] = useState(false);
  const [refreshingWorkspace, setRefreshingWorkspace] = useState(false);

  const [zipMatrix, setZipMatrix] = useState<ZipMatrixItem[]>([]);
  const [matrixLoading, setMatrixLoading] = useState(false);

  const [testResult, setTestResult] = useState<RunTestsResponse | null>(null);
  const [testsRunning, setTestsRunning] = useState(false);
  const [testDurationMs, setTestDurationMs] = useState<number | null>(null);

  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);
  const [zipStatus, setZipStatus] = useState<{
    state: "idle" | "uploading" | "accepted" | "rejected";
    title: string;
    detail: string;
  }>({ state: "idle", title: "", detail: "" });

  const [linkStatus, setLinkStatus] = useState<{
    state: "idle" | "importing" | "imported" | "error";
    title: string;
    detail: string;
  }>({ state: "idle", title: "", detail: "" });

  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const timersRef = useRef<Map<string, number>>(new Map());
  const scanInFlightRef = useRef(false);
  const analysisAnchorRef = useRef<HTMLDivElement | null>(null);
  const scannerAnchorRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      window.localStorage.setItem("universal-ai-theme", theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && mobileOpen) {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [mobileOpen]);

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      timers.forEach((timerId) => window.clearTimeout(timerId));
      timers.clear();
    };
  }, []);

  const dismissToast = useCallback((id: string) => {
    const timer = timersRef.current.get(id);
    if (timer !== undefined) {
      window.clearTimeout(timer);
      timersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback(
    (type: ToastItem["type"], title: string, message?: string) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, type, title, message }]);
      const timerId = window.setTimeout(() => dismissToast(id), 4000);
      timersRef.current.set(id, timerId);
    },
    [dismissToast]
  );

  const focusVisualization = useCallback(() => {
    if (activeSection === "scanner") {
      setActiveSection("analysis");
      return;
    }
    window.setTimeout(() => {
      analysisAnchorRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 80);
  }, [activeSection]);

  const loadInitialData = useCallback(async () => {
    setRefreshingWorkspace(true);
    try {
      const health = await fetchHealth();
      setApiHealthy(health.status === "ok");
    } catch (err) {
      setApiHealthy(false);
      pushToast(
        "error",
        "Backend Connection Issue",
        err instanceof Error ? err.message : "Could not reach backend API."
      );
    } finally {
      setRefreshingWorkspace(false);
    }
  }, [pushToast]);

  useEffect(() => {
    void loadInitialData();
  }, [loadInitialData]);

  const handleUploadZip = useCallback(
    async (file: File) => {
      if (scanInFlightRef.current) {
        pushToast("info", "Scan in Progress", "Wait for the current scan to finish before starting another.");
        return;
      }
      scanInFlightRef.current = true;
      setScanMode("zip");
      setAnalysis(null);
      setLinkStatus({ state: "idle", title: "", detail: "" });
      setZipStatus({
        state: "uploading",
        title: "Validating",
        detail: `Checking ${file.name} for safety and structure...`
      });
      setScanLoading(true);
      try {
        const res = await uploadZipArchive(file);
        setAnalysis(res);
        setZipStatus({
          state: "accepted",
          title: "ACCEPTED",
          detail: `Extracted ${res.extracted_count ?? 0} file(s) safely from ${file.name}.`
        });
        pushToast("success", "ZIP Accepted & Visualized", file.name);
        focusVisualization();
      } catch (err) {
        const reason = err instanceof ApiError ? err.reason ?? "rejected" : "error";
        const msg = err instanceof Error ? err.message : "Upload rejected.";
        setZipStatus({
          state: "rejected",
          title: `REJECTED (${reason})`,
          detail: msg
        });
        pushToast("error", `ZIP Rejected (${reason})`, msg);
      } finally {
        setScanLoading(false);
        scanInFlightRef.current = false;
      }
    },
    [pushToast, focusVisualization]
  );

  const handleAnalyzeUrl = useCallback(
    async (url: string) => {
      if (scanInFlightRef.current) {
        pushToast("info", "Scan in Progress", "Wait for the current scan to finish before starting another.");
        return;
      }
      scanInFlightRef.current = true;
      setScanMode("link");
      setAnalysis(null);
      setZipStatus({ state: "idle", title: "", detail: "" });
      setLinkStatus({
        state: "importing",
        title: "Fetching",
        detail: `Safely downloading & validating ${url}...`
      });
      setScanLoading(true);
      try {
        const res = await analyzeProjectUrl(url);
        setAnalysis(res);
        const provider = res.provider ?? "Remote Link";
        const count = res.extracted_count ?? res.report.scan_summary.total_files_scanned;
        setLinkStatus({
          state: "imported",
          title: `IMPORTED (${provider})`,
          detail: `Loaded ${count} file(s) • Type: ${res.report.project_type} • Stack: ${
            [...res.report.languages, ...res.report.frameworks].join(", ") || "Inspected"
          }`
        });
        pushToast("success", "Project Link Visualized", `${provider} (${res.report.project_type})`);
        focusVisualization();
      } catch (err) {
        const reason = err instanceof ApiError ? err.reason ?? "import_error" : "error";
        const msg = err instanceof Error ? err.message : "Failed to import project link.";
        setLinkStatus({
          state: "error",
          title: `FAILED (${reason})`,
          detail: msg
        });
        pushToast("error", `Link Import Failed (${reason})`, msg);
      } finally {
        setScanLoading(false);
        scanInFlightRef.current = false;
      }
    },
    [pushToast, focusVisualization]
  );

  const handleRunZipMatrix = useCallback(async () => {
    setMatrixLoading(true);
    try {
      const data = await fetchZipSecurityMatrix();
      setZipMatrix(data.results);
      const passedCount = data.results.filter((r) => r.passed).length;
      pushToast(
        passedCount === data.results.length ? "success" : "info",
        "ZIP Security Matrix Complete",
        `${passedCount}/${data.results.length} fixtures passed.`
      );
    } catch (err) {
      pushToast(
        "error",
        "Matrix Check Failed",
        err instanceof Error ? err.message : "Failed to load ZIP security matrix."
      );
    } finally {
      setMatrixLoading(false);
    }
  }, [pushToast]);

  const handleRunTests = useCallback(async () => {
    setTestsRunning(true);
    const start = performance.now();
    try {
      const res = await executeRegressionSuite();
      setTestDurationMs(performance.now() - start);
      setTestResult(res);
      pushToast(
        res.ok ? "success" : "error",
        res.ok ? "All Regression Tests Passed" : "Test Failures Detected",
        `${res.tests_run} tests executed`
      );
    } catch (err) {
      pushToast(
        "error",
        "Test Execution Error",
        err instanceof Error ? err.message : "Could not run unittest suite."
      );
    } finally {
      setTestsRunning(false);
    }
  }, [pushToast]);

  const handleCopy = useCallback(
    async (text: string, label: string) => {
      try {
        await navigator.clipboard.writeText(text);
        pushToast("success", "Copied to Clipboard", `${label} copied.`);
      } catch {
        pushToast("error", "Copy Failed", "Clipboard access was blocked by the browser.");
      }
    },
    [pushToast]
  );

  const handleExportMatrix = useCallback(
    (rows: ZipMatrixItem[], format: "json" | "csv" = "json") => {
      let content = "";
      let mimeType = "application/json";
      let filename = "zip-security-matrix.json";

      if (format === "csv") {
        const escapeCsv = (val: string) => `"${val.replace(/"/g, '""')}"`;
        const header = "filename,expected,actual,passed,detail";
        const body = rows
          .map((r) =>
            [
              escapeCsv(r.filename),
              escapeCsv(r.expected),
              escapeCsv(r.actual),
              String(r.passed),
              escapeCsv(r.detail)
            ].join(",")
          )
          .join("\n");
        content = `${header}\n${body}`;
        mimeType = "text/csv;charset=utf-8";
        filename = "zip-security-matrix.csv";
      } else {
        content = JSON.stringify({ results: rows }, null, 2);
      }

      const blob = new Blob([content], { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      pushToast("info", `Exported ${format.toUpperCase()}`, `${rows.length} entries downloaded.`);
    },
    [pushToast]
  );

  const jumpToScannerMode = useCallback((mode: ScanInputMode) => {
    if (scanInFlightRef.current) return;
    setScanMode(mode);
    window.setTimeout(() => {
      scannerAnchorRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 50);
  }, []);

  const zipMatrixBadge =
    zipMatrix.length > 0
      ? `${zipMatrix.filter((r) => r.passed).length}/${zipMatrix.length}`
      : "15";

  const testsBadge = testResult
    ? `${testResult.tests_run - testResult.failures - testResult.errors}/${testResult.tests_run}`
    : "Auto";

  const sidebarProjectLabel = analysis
    ? analysis.report.project_type === "unknown" &&
      analysis.report.languages.length === 0 &&
      (analysis.codemind_files.length > 0 || analysis.report.scan_summary.skipped_files_count > 0)
      ? "docs/assets"
      : analysis.report.project_type
    : null;

  return (
    <div className="app-shell">
      <a href="#main-content" className="sr-only skip-link">
        Skip to main content
      </a>
      <BackgroundParticles />

      <Sidebar
        activeSection={activeSection}
        onSelect={setActiveSection}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        hasAnalysis={analysis !== null}
        zipMatrixBadge={zipMatrixBadge}
        testsBadge={testsBadge}
        projectType={sidebarProjectLabel}
      />

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <button
              type="button"
              className="btn btn-secondary btn-icon mobile-menu-btn"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={18} aria-hidden="true" />
            </button>
            <div>
              <div style={{ fontWeight: 700, fontSize: 15, letterSpacing: "-0.01em" }}>
                Universal AI Platform — Project Intelligence
              </div>
              <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                ZIP Folder &amp; Git Link Visualizer
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span
              className={`badge ${apiHealthy === true ? "badge-ok" : apiHealthy === false ? "badge-err" : "badge-info"}`}
              aria-live="polite"
            >
              <span className="pulse-dot" />
              {apiHealthy === true ? "API Online" : apiHealthy === false ? "API Offline" : "Checking"}
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-icon"
              aria-label="Refresh API status"
              disabled={refreshingWorkspace}
              onClick={() => void loadInitialData()}
            >
              <RefreshCw
                size={16}
                className={refreshingWorkspace ? "spin-icon" : undefined}
                aria-hidden="true"
              />
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-icon"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
            >
              {theme === "dark" ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
            </button>
          </div>
        </header>

        <main id="main-content" className="content-wrap">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeSection}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
              style={{ display: "grid", gap: 22 }}
            >
              {activeSection === "overview" ? (
                <>
                  <HeroSection
                    analysis={analysis}
                    zipMatrix={zipMatrix}
                    testResult={testResult}
                    matrixLoading={matrixLoading}
                    testsRunning={testsRunning}
                    onSelectZipMode={() => jumpToScannerMode("zip")}
                    onSelectLinkMode={() => jumpToScannerMode("link")}
                    onQuickZipCheck={() => void handleRunZipMatrix()}
                    onQuickRunTests={() => void handleRunTests()}
                  />
                  <div ref={scannerAnchorRef}>
                    <ScannerSection
                      mode={scanMode}
                      onChangeMode={setScanMode}
                      onAnalyzeUrl={handleAnalyzeUrl}
                      onUploadZip={handleUploadZip}
                      loading={scanLoading}
                      zipStatus={zipStatus}
                      linkStatus={linkStatus}
                    />
                  </div>
                  <div ref={analysisAnchorRef} id="analysis-visualization">
                    <AnalysisReportSection
                      analysis={analysis}
                      theme={theme}
                      onCopy={handleCopy}
                    />
                  </div>
                  <ZipMatrixSection
                    results={zipMatrix}
                    loading={matrixLoading}
                    onRefresh={handleRunZipMatrix}
                    onExport={handleExportMatrix}
                  />
                  <RegressionTestsSection
                    result={testResult}
                    running={testsRunning}
                    durationMs={testDurationMs}
                    onRunTests={handleRunTests}
                    onCopy={handleCopy}
                  />
                  <JsonViewerSection
                    report={analysis?.report ?? null}
                    onCopy={handleCopy}
                  />
                </>
              ) : null}

              {activeSection === "scanner" ? (
                <ScannerSection
                  mode={scanMode}
                  onChangeMode={setScanMode}
                  onAnalyzeUrl={handleAnalyzeUrl}
                  onUploadZip={handleUploadZip}
                  loading={scanLoading}
                  zipStatus={zipStatus}
                  linkStatus={linkStatus}
                />
              ) : null}

              {activeSection === "analysis" ? (
                <AnalysisReportSection
                  analysis={analysis}
                  theme={theme}
                  onCopy={handleCopy}
                />
              ) : null}

              {activeSection === "zip-matrix" ? (
                <ZipMatrixSection
                  results={zipMatrix}
                  loading={matrixLoading}
                  onRefresh={handleRunZipMatrix}
                  onExport={handleExportMatrix}
                />
              ) : null}

              {activeSection === "tests" ? (
                <RegressionTestsSection
                  result={testResult}
                  running={testsRunning}
                  durationMs={testDurationMs}
                  onRunTests={handleRunTests}
                  onCopy={handleCopy}
                />
              ) : null}

              {activeSection === "json" ? (
                <JsonViewerSection
                  report={analysis?.report ?? null}
                  onCopy={handleCopy}
                />
              ) : null}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}

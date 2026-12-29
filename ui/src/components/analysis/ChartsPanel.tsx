import { useEffect, useMemo, useState } from "react";
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  RadialLinearScale,
  Tooltip as ChartTooltip
} from "chart.js";
import { Doughnut, Radar } from "react-chartjs-2";
import type { DetectionReport, ThemeMode } from "../../types/api";

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  ChartTooltip,
  Legend
);

interface ChartsPanelProps {
  report: DetectionReport;
  theme: ThemeMode;
}

type DoughnutMode = "stack" | "files";

export function ChartsPanel({ report, theme }: ChartsPanelProps) {
  const hasStackSignals =
    report.languages.length +
      report.frameworks.length +
      report.package_managers.length +
      report.dependencies.length >
    0;

  const [doughnutMode, setDoughnutMode] = useState<DoughnutMode>(
    hasStackSignals ? "stack" : "files"
  );

  useEffect(() => {
    setDoughnutMode(hasStackSignals ? "stack" : "files");
  }, [hasStackSignals, report.project_id]);

  const textColor = theme === "dark" ? "#cbd5e1" : "#334155";
  const gridColor = theme === "dark" ? "rgba(148,163,184,0.16)" : "rgba(15,23,42,0.12)";
  const borderColor = theme === "dark" ? "#0b1222" : "#ffffff";

  const doughnutData = useMemo(() => {
    const labels: string[] = [];
    const values: number[] = [];

    if (doughnutMode === "stack") {
      const langCount = report.languages.length;
      const fwCount = report.frameworks.length;
      const pmCount = report.package_managers.length;
      const depCount = report.dependencies.length;

      if (langCount > 0) {
        labels.push("Languages");
        values.push(langCount);
      }
      if (fwCount > 0) {
        labels.push("Frameworks");
        values.push(fwCount);
      }
      if (pmCount > 0) {
        labels.push("Package Managers");
        values.push(pmCount);
      }
      if (depCount > 0) {
        labels.push("Dependencies");
        values.push(depCount);
      }
    } else {
      Object.entries(report.structure.file_counts_by_category).forEach(([cat, count]) => {
        if (count > 0) {
          labels.push(cat.charAt(0).toUpperCase() + cat.slice(1));
          values.push(count);
        }
      });
      if (report.scan_summary.skipped_files_count > 0) {
        labels.push("Binary / Skipped Assets");
        values.push(report.scan_summary.skipped_files_count);
      }
    }

    if (labels.length === 0) {
      labels.push("Empty Project");
      values.push(1);
    }

    return {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: ["#38bdf8", "#818cf8", "#22c55e", "#a78bfa", "#f59e0b", "#64748b"],
          borderColor,
          borderWidth: 2,
          hoverOffset: 6
        }
      ]
    };
  }, [report, doughnutMode, borderColor]);

  const doughnutTotal = useMemo(
    () => doughnutData.datasets[0]?.data.reduce((acc, n) => acc + n, 0) ?? 0,
    [doughnutData]
  );

  const radarData = useMemo(() => {
    const cats = report.structure.file_counts_by_category;
    return {
      labels: ["Source", "Configuration", "Documentation", "Tests", "Assets / Skipped"],
      datasets: [
        {
          label: "Files by Category",
          data: [
            cats.source ?? 0,
            cats.configuration ?? 0,
            cats.documentation ?? 0,
            cats.test ?? 0,
            (cats.other ?? 0) + (cats.asset ?? 0) + report.scan_summary.skipped_files_count
          ],
          backgroundColor: "rgba(56, 189, 248, 0.22)",
          borderColor: "#38bdf8",
          pointBackgroundColor: "#818cf8",
          pointBorderColor: "#ffffff",
          borderWidth: 2
        }
      ]
    };
  }, [report]);

  return (
    <div className="grid-2">
      <div className="glass-card">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 8,
            marginBottom: 12
          }}
        >
          <h3 style={{ margin: 0, fontSize: 15 }}>Technology &amp; File Distribution</h3>
          <div style={{ display: "flex", gap: 6 }} role="group" aria-label="Doughnut chart mode">
            <button
              type="button"
              className={`chip-btn ${doughnutMode === "stack" ? "active" : ""}`}
              onClick={() => setDoughnutMode("stack")}
            >
              Stack Signals
            </button>
            <button
              type="button"
              className={`chip-btn ${doughnutMode === "files" ? "active" : ""}`}
              onClick={() => setDoughnutMode("files")}
            >
              File Categories
            </button>
          </div>
        </div>
        <div style={{ position: "relative", height: 250, display: "flex", justifyContent: "center" }}>
          <Doughnut
            data={doughnutData}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              cutout: "64%",
              plugins: {
                legend: {
                  position: "bottom",
                  labels: { color: textColor, padding: 14, boxWidth: 12 }
                }
              }
            }}
          />
          <div
            aria-hidden="true"
            style={{
              position: "absolute",
              top: "40%",
              left: "50%",
              transform: "translate(-50%, -50%)",
              textAlign: "center",
              pointerEvents: "none"
            }}
          >
            <div className="tabular-nums" style={{ fontSize: 22, fontWeight: 700, lineHeight: 1.1 }}>
              {doughnutTotal}
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
              {doughnutMode === "stack" ? "Signals" : "Files"}
            </div>
          </div>
        </div>
      </div>

      <div className="glass-card">
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 12
          }}
        >
          <h3 style={{ margin: 0, fontSize: 15 }}>Project Composition Radar</h3>
          <span className="badge" style={{ fontSize: 11 }}>
            {report.structure.manifest_files.length} manifest(s)
          </span>
        </div>
        <div style={{ height: 250, display: "flex", justifyContent: "center" }}>
          <Radar
            data={radarData}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              scales: {
                r: {
                  beginAtZero: true,
                  ticks: {
                    stepSize: 1,
                    precision: 0,
                    color: textColor,
                    backdropColor: "transparent"
                  },
                  grid: { color: gridColor },
                  angleLines: { color: gridColor },
                  pointLabels: { color: textColor, font: { size: 12 } }
                }
              },
              plugins: {
                legend: {
                  position: "bottom",
                  labels: { color: textColor, boxWidth: 12 }
                }
              }
            }}
          />
        </div>
      </div>
    </div>
  );
}

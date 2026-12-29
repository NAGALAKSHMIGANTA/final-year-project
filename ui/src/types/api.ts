export type ProjectType = "frontend" | "backend" | "full_stack" | "unknown";
export type ConfidenceLevel = "high" | "medium" | "low";

export interface DependencyInfo {
  name: string;
  version: string | null;
  ecosystem: string;
  manifest: string;
  scope: string;
}

export interface EntryPoint {
  path: string;
  role: string;
  reason: string;
}

export interface SuggestedCommand {
  command: string;
  working_dir: string;
  reason: string;
  source_file: string;
  verified: boolean;
}

export interface EvidenceItem {
  kind: string;
  value: string;
  confidence: ConfidenceLevel;
  reason: string;
  file: string | null;
}

export type FolderTreeNode = string | { [key: string]: FolderTreeNode };

export interface ProjectStructure {
  frontend_roots: string[];
  backend_roots: string[];
  top_level_dirs: string[];
  directories: string[];
  folder_tree: Record<string, FolderTreeNode>;
  file_counts_by_category: Record<string, number>;
  manifest_files: string[];
}

export interface ScanSummary {
  total_files_scanned: number;
  skipped_files_count: number;
  total_size_bytes: number;
  ignored_dirs_encountered: string[];
  truncated: boolean;
}

export interface DetectionReport {
  project_id: string | null;
  project_type: ProjectType;
  languages: string[];
  frameworks: string[];
  package_managers: string[];
  dependencies: DependencyInfo[];
  entry_points: EntryPoint[];
  build_commands: SuggestedCommand[];
  start_commands: SuggestedCommand[];
  evidence: EvidenceItem[];
  unknowns: string[];
  structure: ProjectStructure;
  scan_summary: ScanSummary;
  warnings: string[];
}

export interface VerifiedHealthEndpoint {
  path: string;
  file: string;
  line: number;
  source: string;
}

export interface RecommendedEndpoint {
  path: string;
  reason: string;
}

export interface MissingConfigItem {
  item: string;
  file: string;
  severity: string;
  detail: string;
  how_to_fix: string;
}

export interface RequiredPortInfo {
  port: string;
  source: string;
}

export interface CompatibilityReport {
  compatible: boolean;
  project_type: string;
  matched_stacks: string[];
  recommended_health_checks: string[];
  commands_verified?: boolean;
  reason: string;
  runtime?: string;
  required_env_vars?: string[];
  required_ports?: RequiredPortInfo[];
  verified_health_endpoints?: VerifiedHealthEndpoint[];
  recommended_endpoints?: RecommendedEndpoint[];
  missing_config?: MissingConfigItem[];
}

export interface CodeMindFile {
  name?: string;
  path: string;
  language?: string;
  category?: string;
  size_bytes?: number;
  line_count: number;
  indexing_status?: string;
}

export interface SkippedSummaryItem {
  extension: string;
  reason: string;
  count: number;
}

export interface LanguageStat {
  name: string;
  file_count: number;
  percentage: number;
  evidence: string[];
}

export interface FrameworkDetail {
  name: string;
  version: string | null;
  confidence: ConfidenceLevel;
  evidence_files: string[];
  reason: string;
}

export interface EntryPointDetail {
  path: string;
  language: string;
  framework: string;
  entry_type: string;
  evidence: string;
  confidence: ConfidenceLevel;
  verified: boolean;
}

export interface ConfidenceBreakdown {
  is_documentation_only: boolean;
  overall_confidence: number | null;
  language_confidence: number;
  framework_confidence: number;
  entry_point_confidence: number;
  deployment_confidence: number;
  deployment_readiness: "ready" | "needs_config" | "not_ready" | "not_applicable";
  explanation: string;
  factors: string[];
}

export interface ProjectErrorItem {
  error_type: string;
  affected_file: string;
  description: string;
  severity: "error" | "warning" | "info" | string;
  suggested_fix: string;
}

export interface AnalysisResponse {
  report: DetectionReport;
  compatibility: CompatibilityReport;
  codemind_files: CodeMindFile[];
  skipped_summary?: SkippedSummaryItem[];
  language_stats?: LanguageStat[];
  framework_details?: FrameworkDetail[];
  entry_point_details?: EntryPointDetail[];
  confidence_breakdown?: ConfidenceBreakdown;
  errors?: ProjectErrorItem[];
  is_documentation_only?: boolean;
  extracted_count?: number;
  source_url?: string;
  resolved_url?: string;
  provider?: string;
}

export interface ZipMatrixItem {
  filename: string;
  expected: string;
  actual: string;
  passed: boolean;
  detail: string;
}

export interface ZipMatrixResponse {
  results: ZipMatrixItem[];
}

export interface RunTestsResponse {
  ok: boolean;
  tests_run: number;
  failures: number;
  errors: number;
  output: string;
}

export interface HealthResponse {
  status: string;
  module: string;
}

export type NavSection = "overview" | "scanner" | "analysis" | "zip-matrix" | "tests" | "json";
export type ThemeMode = "dark" | "light";

export interface ToastItem {
  id: string;
  type: "success" | "error" | "info";
  title: string;
  message?: string;
}

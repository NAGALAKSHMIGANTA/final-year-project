import type {
  AnalysisResponse,
  HealthResponse,
  RunTestsResponse,
  ZipMatrixResponse
} from "../types/api";

export class ApiError extends Error {
  public readonly status: number;
  public readonly reason?: string;

  constructor(message: string, status: number, reason?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.reason = reason;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  const raw = await response.text();
  let parsed: unknown = {};
  if (raw) {
    try {
      parsed = JSON.parse(raw);
    } catch {
      parsed = { error: raw };
    }
  }
  if (!response.ok) {
    const errObj = (typeof parsed === "object" && parsed !== null ? parsed : {}) as {
      error?: string;
      reason?: string;
    };
    throw new ApiError(
      errObj.error ?? `Request failed with status ${response.status}`,
      response.status,
      errObj.reason
    );
  }
  return parsed as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health");
}

export async function fetchSamples(): Promise<string[]> {
  const data = await requestJson<{ samples: string[] }>("/api/samples");
  return data.samples;
}

export async function analyzeSampleProject(sample: string): Promise<AnalysisResponse> {
  return requestJson<AnalysisResponse>("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sample })
  });
}

export async function analyzeDirectoryPath(directory: string): Promise<AnalysisResponse> {
  return requestJson<AnalysisResponse>("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ directory })
  });
}

export async function analyzeProjectUrl(url: string): Promise<AnalysisResponse> {
  return requestJson<AnalysisResponse>("/api/analyze-url", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url })
  });
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  const chunkSize = 0x8000;
  const chunks: string[] = [];
  for (let i = 0; i < bytes.length; i += chunkSize) {
    const slice = bytes.subarray(i, i + chunkSize);
    chunks.push(String.fromCharCode(...slice));
  }
  return btoa(chunks.join(""));
}

export async function uploadZipArchive(file: File): Promise<AnalysisResponse> {
  const buf = await file.arrayBuffer();
  const data_b64 = arrayBufferToBase64(buf);
  return requestJson<AnalysisResponse>("/api/upload-zip", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filename: file.name, data_b64 })
  });
}

export async function fetchZipSecurityMatrix(): Promise<ZipMatrixResponse> {
  return requestJson<ZipMatrixResponse>("/api/zip-matrix");
}

export async function executeRegressionSuite(): Promise<RunTestsResponse> {
  return requestJson<RunTestsResponse>("/api/run-tests", {
    method: "POST"
  });
}

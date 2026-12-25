/**
 * ACIRO API Service
 *
 * Single integration point for all backend calls.
 * Phase 1: config endpoints are live.
 * Phase 2: chaos generate endpoint is live.
 */

import type {
  Incident,
  IncidentDetail,
  QueryRequest,
  BackendQueryResponse,
  SystemConfig,
  LogCorpusEntry,
  ChaosGenerateResponse,
} from "../types/api";
import { API_CONFIG } from "../config/constants";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function fetchJson<T>(
  path: string,
  options?: RequestInit,
  timeoutMs: number = API_CONFIG.TIMEOUT,
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_CONFIG.BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = response.statusText;
      try {
        const body = await response.json();
        if (typeof body.detail === "string") {
          detail = body.detail;
        }
      } catch {
        // Response body is not JSON.
      }
      throw new ApiError(detail, response.status);
    }

    return response.json() as Promise<T>;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("Request timed out", 408);
    }
    throw new ApiError(
      error instanceof Error ? error.message : "Network request failed",
      0,
    );
  } finally {
    clearTimeout(timeoutId);
  }
}

/**
 * Fetches all incidents from the last successful query.
 * Backend endpoint: GET /api/incidents
 */
export async function getIncidents(): Promise<Incident[]> {
  try {
    return await fetchJson<Incident[]>("/incidents");
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 405)) {
      return [];
    }
    throw error;
  }
}

/**
 * Fetches detailed information about a specific incident
 * Backend endpoint: GET /api/incidents/{incident_id}/trace
 */
export async function getIncidentDetail(incidentId: string): Promise<IncidentDetail> {
  return fetchJson<IncidentDetail>(`/incidents/${encodeURIComponent(incidentId)}/trace`);
}

/**
 * Submits a query to analyze logs
 * Backend endpoint: POST /api/query
 * Sends bias_proxies from Admin config (or request override) as a JSON form field.
 */
export async function submitQuery(request: QueryRequest): Promise<BackendQueryResponse> {
  const formData = new FormData();
  formData.append("query", request.text);

  let proxies = request.bias_proxies;
  if (proxies === undefined) {
    try {
      const config = await getSystemConfig();
      proxies = config.bias_proxies;
    } catch {
      proxies = [];
    }
  }
  formData.append("bias_proxies", JSON.stringify(proxies));

  if (request.logFile) {
    formData.append("log_file", request.logFile);
  }

  return fetchJson<BackendQueryResponse>(
    "/query",
    { method: "POST", body: formData },
    API_CONFIG.QUERY_TIMEOUT,
  );
}

/**
 * Fetches system configuration
 * Backend endpoint: GET /api/config
 */
export async function getSystemConfig(): Promise<SystemConfig> {
  return fetchJson<SystemConfig>("/config");
}

/**
 * Updates system configuration
 * Backend endpoint: PUT /api/config
 */
export async function updateSystemConfig(config: Partial<SystemConfig>): Promise<SystemConfig> {
  return fetchJson<SystemConfig>("/config", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(config),
  });
}

/**
 * Fetches log corpus entries
 * Backend endpoint: GET /api/logs
 */
export async function getLogCorpus(): Promise<LogCorpusEntry[]> {
  try {
    return await fetchJson<LogCorpusEntry[]>("/logs");
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 405)) {
      return [];
    }
    throw error;
  }
}

/**
 * Runs the chaos engine to generate and push synthetic logs
 * Backend endpoint: POST /api/chaos/generate
 */
export async function generateChaosLogs(falsePositiveFlag: boolean, seed?: number): Promise<ChaosGenerateResponse> {
  return fetchJson<ChaosGenerateResponse>(
    "/chaos/generate",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({falsePositiveFlag, seed}),
    },
    120_000,
  );
}

/**
 * Uploads new log files
 * Backend endpoint: POST /api/logs/upload
 */
export async function uploadLogFile(file: File): Promise<{ status: string; entries_added: number }> {
  const formData = new FormData();
  formData.append("file", file);

  return fetchJson<{ status: string; entries_added: number }>("/logs/upload", {
    method: "POST",
    body: formData,
  });
}

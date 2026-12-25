/**
 * ACIRO API Types
 * These types define the contract between frontend and backend.
 * Update these to match your backend team's API specification.
 */

export type AttackType =
  | "CREDENTIAL_STUFFING"
  | "BRUTE_FORCE"
  | "SQL_INJECTION"
  | "XSS"
  | "DDoS"
  | "LATERAL_MOVEMENT"
  | "DATA_EXFILTRATION"
  | "PRIVILEGE_ESCALATION"
  | "UNKNOWN";

export type RecommendedAction =
  | "REVOKE_ACCESS"
  | "BLOCK_IP"
  | "ESCALATE_TO_HUMAN"
  | "MONITOR_ONLY"
  | "QUARANTINE_DEVICE"
  | "RESET_CREDENTIALS";

export type SeverityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";

export interface IoC {
  type: "IP" | "HASH" | "DOMAIN" | "USER" | "FILE" | "PORT";
  value: string;
  source?: string;
}

export interface PlaybookCitation {
  /** Page reference extracted from the LLM answer, e.g. "Source 2, Page 24" */
  section: string;
}

export interface ReasoningStep {
  step_number: number;
  description: string;
  evidence: string[];
}

export interface Incident {
  incident_id: string;
  timestamp: string;
  attack_type: AttackType;
  iocs: IoC[];
  affected_assets: string[];
  summary: string;
  /** Present only when returned by the backend — not inferred by the frontend */
  severity?: SeverityLevel;
  recommended_action?: RecommendedAction;
  confidence_score?: number;
  status?: "NEW" | "INVESTIGATING" | "RESOLVED" | "FALSE_POSITIVE";
}

export interface IncidentDetail extends Incident {
  reasoning_trace: ReasoningStep[];
  playbook_citations: PlaybookCitation[];
  raw_logs: string[];
}

export interface QueryRequest {
  text: string;
  /** Optional; when omitted, submitQuery loads current Admin SystemConfig proxies */
  bias_proxies?: BiasProxyConfig[];
  /** Optional uploaded log corpus for future local analysis */
  logFile?: File | null;
}

/** Raw shape returned by POST /api/query */
export interface BackendQueryResponse {
  answer: string;
  /** JSON string of Incident-like objects, or list of attack JSON strings from detectors */
  brute_force: string | unknown[];
  data_exfiltration: string | unknown[];
  lateral_movement?: string | unknown[];
  privilege_escalation?: string | unknown[];
  correlated?: string | unknown[];
}

/** Parsed mitigation item extracted from the LLM answer text */
export interface MitigationItem {
  number: number;
  title: string;
  body: string;
  pageRefs: string[];
}

/** Parsed query answer for QueryAnswerPanel (incidents come from GET /api/incidents) */
export interface QueryResult {
  answer: string;
  mitigations: MitigationItem[];
}

export interface BiasProxyConfig {
  field_name: string;
  is_blocked: boolean;
  description: string;
}

export interface SystemConfig {
  model_version: string;
  playbook_version: string;
  bias_proxies: BiasProxyConfig[];
  log_retention_days: number;
  auto_block_threshold: number;
}

export interface LogCorpusEntry {
  id: string;
  timestamp: string;
  log_type: string;
  source: string;
  content: string;
  processed: boolean;
}

export interface ChaosGenerateResponse {
  success: boolean;
}

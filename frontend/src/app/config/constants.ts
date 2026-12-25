/**
 * Application Constants
 * All hardcoded values externalized here per project requirements
 */

// API Configuration
export const API_CONFIG = {
  BASE_URL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
  TIMEOUT: 30000, // 30 seconds
  QUERY_TIMEOUT: 180000, // 3 minutes — LLM + retrieval can be slow
  RETRY_ATTEMPTS: 3,
} as const;

// UI Constants
export const UI_CONSTANTS = {
  SIDEBAR_WIDTH: "16rem",
  TOAST_POSITION: "top-right" as const,
  ITEMS_PER_PAGE: 20,
  MIN_SEED: 1,
  MAX_SEED: 999,
} as const;

// User-Facing Strings
export const STRINGS = {
  APP_NAME: "ACIRO",
  APP_TAGLINE: "AI Security Analyst",

  // Navigation
  NAV_THREAT_MAP: "Threat Map",
  NAV_ADMIN_PANEL: "Admin Panel",
  SKIP_TO_CONTENT: "Skip to main content",

  // Threat Map
  THREAT_MAP_TITLE: "Threat Map",
  THREAT_MAP_SUBTITLE: "Real-time security incident detection and analysis",
  STAT_TOTAL_INCIDENTS: "Total Incidents",
  STAT_BRUTE_FORCE: "Brute Force",
  STAT_DATA_EXFIL: "Data Exfiltration",
  STAT_LATERAL_MOVEMENT: "Lateral Movement",
  STAT_PRIVILEGE_ESCALATION: "Privilege Escalation",
  FILTER_ALL: "All",
  FILTER_CRITICAL: "Critical",
  FILTER_HIGH: "High",
  FILTER_MEDIUM: "Medium",
  FILTER_LOW: "Low",
  BTN_INVESTIGATE: "Investigate",
  LOADING_INCIDENTS: "Loading incidents...",
  NO_INCIDENTS: "No incidents found",
  QUERY_PLACEHOLDER: "Ask a security question (Enter) or filter results below…",
  QUERY_ANALYZING: "Analyzing logs and generating response…",
  QUERY_ANSWER_TITLE: "Analysis Response",
  QUERY_ANSWER_EMPTY: "No analysis text returned.",
  QUERY_INCIDENTS_TITLE: "Detected Incidents",
  QUERY_ERROR: "Query failed",
  QUERY_ERROR_HINT: "Ensure the backend is running with GROQ_API_KEY and SUPABASE_DB_URL set.",
  QUERY_NO_INCIDENTS: "No attack incidents detected in the current log corpus.",
  BTN_VIEW_FULL_ANSWER: "View full response",
  BTN_HIDE_ANSWER: "Hide response",
  RECOMMENDED_PREFIX: "Recommended: ",
  IOCS_LABEL: "Indicators of Compromise:",
  MORE_SUFFIX: "more",

  // Reasoning Dashboard
  REASONING_TITLE_PREFIX: "", // Incident ID used directly
  DETECTED_ON: "Detected on",
  BTN_BACK_TO_THREAT_MAP: "Back to Threat Map",
  INCIDENT_NOT_FOUND: "Incident not found",
  LOADING_INCIDENT_DETAILS: "Loading incident details...",
  BTN_RETURN_TO_THREAT_MAP: "Return to Threat Map",

  // Tabs
  TAB_REASONING: "Reasoning Trace",
  TAB_PLAYBOOK: "Playbook Citations",
  TAB_IOCS: "IoCs",
  TAB_BIAS: "Bias Check",
  TAB_RAW_LOGS: "Raw Logs",

  // Reasoning
  REASONING_PROCESS_TITLE: "AI Reasoning Process",
  STEP_PREFIX: "Step",
  CONFIDENCE_PREFIX: "Confidence:",
  EVIDENCE_LABEL: "Evidence:",

  // Playbook
  PLAYBOOK_TITLE: "Playbook Page References",
  PLAYBOOK_EMPTY: "No page references found in the analysis response.",
  MATCH_SUFFIX: "match",

  // IoCs
  IOCS_TITLE: "Indicators of Compromise",
  SOURCE_PREFIX: "Source:",
  CONFIDENCE_SUFFIX: "confidence",
  AFFECTED_ASSETS_TITLE: "Affected Assets",

  // Bias Check
  BIAS_VERIFIED_TITLE: "Bias-Free Analysis Verified",
  BIAS_VERIFIED_DESC: "This decision was made exclusively based on technical indicators, with no demographic data considered.",
  DEMOGRAPHIC_IGNORED_TITLE: "Demographic Fields Ignored",
  DECISION_BASED_ON_TITLE: "Decision Based On",
  BIAS_SCORE_LABEL: "Bias Score:",
  BIAS_SCORE_DESC: "A score of 0.00 indicates zero demographic bias in decision-making",

  // Raw Logs
  RAW_LOGS_TITLE: "Raw Log Entries",

  // Summary Section
  ATTACK_TYPE_LABEL: "Attack Type",
  RECOMMENDED_ACTION_LABEL: "Recommended Action",
  SUMMARY_LABEL: "Summary",

  // Admin Panel
  ADMIN_TITLE: "Admin Panel",
  ADMIN_SUBTITLE: "Manage system configuration, log corpus, and bias controls",
  STAT_MODEL_VERSION: "Model Version",
  STAT_PLAYBOOK_VERSION: "Playbook Version",
  STAT_LOG_ENTRIES: "Log Entries",

  // Admin Tabs
  TAB_LOG_CORPUS: "Log Corpus",
  TAB_BIAS_CONTROLS: "Bias Controls",
  TAB_CONFIG: "System Config",

  // Log Corpus
  RECENT_LOGS_TITLE: "Recent Log Entries",
  NO_LOGS: "No log entries found",
  CHAOS_GENERATE_TITLE: "Generate Logs",
  CHAOS_GENERATE_DESC: "Run the chaos engine to generate synthetic logs and push them to Supabase",
  CHAOS_GENERATING: "Running chaos engine...",
  CHAOS_BTN_GENERATE: "Run Chaos Engine",
  CHAOS_SEED_PLACEHOLDER: "Seed (1-999)",
  CHAOS_RESULT_TITLE: "Last Chaos Engine Run",
  CHAOS_RESULT_SUCCESS: "Chaos engine completed successfully",
  CHAOS_RESULT_ERROR: "Chaos engine failed",
  CHAOS_RESULT_HINT: "Logs are written to Supabase by the backend — they will not appear in the list below until a log corpus API exists.",
  CHAOS_RESULT_COPY: "Copy response JSON",
  CHAOS_RESULT_COPIED: "Response copied to clipboard",
  CHAOS_RESULT_ENDPOINT: "Endpoint",
  CHAOS_RESULT_STATUS: "Status",
  CHAOS_RESULT_COMPLETED: "Completed at",
  CHAOS_ERROR_SUPABASE_HINT: "The chaos engine runs with --push-supabase and needs SUPABASE_DB_URL in the backend terminal. Set it before starting uvicorn, check the backend terminal for the full error, then try again. See db_sim/README.md.",
  NO_LOGS_SUBTITLE: "Use Run Chaos Engine to seed Supabase, or upload a file when upload is available",
  UPLOAD_TITLE: "Upload Log File",
  UPLOAD_LABEL: "Choose a log file",
  UPLOAD_INSTRUCTIONS: "Supported formats: CSV, JSON, TXT, LOG (max 10MB)",
  BTN_UPLOAD: "Upload",
  UPLOADING: "Uploading...",

  // Bias Controls
  BIAS_CONTROLS_TITLE: "Demographic Field Controls",
  BIAS_CONTROLS_DESC: "Configure which demographic fields are blocked from AI analysis to ensure bias-free decision making.",
  BLOCK_FROM_ANALYSIS: "Block from analysis",
  BLOCKED: "Blocked",
  ALLOWED: "Allowed",
  BEST_PRACTICE_TITLE: "Best Practice",
  BEST_PRACTICE_DESC: "Keep all demographic fields blocked to ensure decisions are made solely on technical indicators.",

  // System Config
  CONFIG_TITLE: "System Configuration",
  RETENTION_LABEL: "Log Retention Period (days)",
  RETENTION_DESC: "Logs older than this will be automatically deleted",
  THRESHOLD_LABEL: "Auto-Block Confidence Threshold",
  THRESHOLD_DESC: "Incidents with confidence above this threshold will trigger automatic blocking (range: 0.0 - 1.0)",
  CURRENT_VERSIONS_TITLE: "Current Versions",
  AI_MODEL_LABEL: "AI Model:",
  PLAYBOOK_LABEL: "Security Playbook:",

  // Status Badges
  PROCESSED: "Processed",
  PENDING: "Pending",

  // Severity Labels
  SEVERITY_LABEL: "Severity:",

  // Toast Messages
  TOAST_UPLOAD_SUCCESS: "Successfully uploaded",
  TOAST_UPLOAD_SUCCESS_SUFFIX: "log entries",
  TOAST_UPLOAD_ERROR: "Failed to upload log file",
  TOAST_CONFIG_UPDATE_SUCCESS: "Configuration updated successfully",
  TOAST_CONFIG_UPDATE_ERROR: "Failed to update configuration",
  TOAST_BIAS_UPDATE_SUCCESS: "Updated",
  TOAST_BIAS_UPDATE_SUFFIX: "blocking status",
  TOAST_CONFIG_LOAD_ERROR: "Failed to load configuration",
  TOAST_CHAOS_SUCCESS: "Chaos engine finished — see response below",
  TOAST_CHAOS_ERROR: "Chaos engine failed — see details below",
  TOAST_INVALID_SEED: "Invalid seed",

  // Footer
  FOOTER_SPRINT: "Sprint 1 Frontend",
  FOOTER_WCAG: "WCAG 2.1 AA Compliant",
} as const;

// ARIA Labels
export const ARIA_LABELS = {
  MAIN_NAVIGATION: "Main navigation",
  INCIDENT_ANALYSIS_SECTIONS: "Incident analysis sections",
  ADMIN_PANEL_SECTIONS: "Admin panel sections",
  FILTER_BY_SEVERITY: "Filter incidents by severity",
  INCIDENTS_LIST: "Incidents list",
  REASONING_STEPS: "Reasoning steps",
  STATISTICS_OVERVIEW: "Statistics overview",
  BACK_TO_THREAT_MAP: "Back to threat map",
  INVESTIGATE_PREFIX: "Investigate incident",
  BLOCK_SUFFIX: "from analysis",
  UNBLOCK_PREFIX: "Unblock",
  SEVERITY_PREFIX: "Severity:",
} as const;

// File Upload
export const FILE_CONFIG = {
  ACCEPTED_FORMATS: ".csv,.json,.txt,.log",
  MAX_FILE_SIZE_MB: 10,
} as const;

// Log Types
export const LOG_TYPES = {
  AUTH: "AUTH",
  NETWORK: "NETWORK",
  SYSTEM: "SYSTEM",
  APPLICATION: "APPLICATION",
} as const;

// Attack Types
export const ATTACK_TYPES = {
  CREDENTIAL_STUFFING: "CREDENTIAL_STUFFING",
  BRUTE_FORCE: "BRUTE_FORCE",
  SQL_INJECTION: "SQL_INJECTION",
  XSS: "XSS",
  DDOS: "DDoS",
  LATERAL_MOVEMENT: "LATERAL_MOVEMENT",
  DATA_EXFILTRATION: "DATA_EXFILTRATION",
  PRIVILEGE_ESCALATION: "PRIVILEGE_ESCALATION",
  UNKNOWN: "UNKNOWN",
} as const;

// Severity Levels
export const SEVERITY_LEVELS = {
  CRITICAL: "CRITICAL",
  HIGH: "HIGH",
  MEDIUM: "MEDIUM",
  LOW: "LOW",
  INFO: "INFO",
} as const;

// Incident Status
export const INCIDENT_STATUS = {
  NEW: "NEW",
  INVESTIGATING: "INVESTIGATING",
  RESOLVED: "RESOLVED",
  FALSE_POSITIVE: "FALSE_POSITIVE",
} as const;

// Recommended Actions
export const RECOMMENDED_ACTIONS = {
  REVOKE_ACCESS: "REVOKE_ACCESS",
  BLOCK_IP: "BLOCK_IP",
  ESCALATE_TO_HUMAN: "ESCALATE_TO_HUMAN",
  MONITOR_ONLY: "MONITOR_ONLY",
  QUARANTINE_DEVICE: "QUARANTINE_DEVICE",
  RESET_CREDENTIALS: "RESET_CREDENTIALS",
} as const;

// Contrast Ratios (WCAG Documentation)
export const WCAG_CONTRAST = {
  CRITICAL_BADGE: 8.6,
  HIGH_BADGE: 7.2,
  MEDIUM_BADGE: 8.4,
  LOW_BADGE: 10.2,
  INFO_BADGE: 14.8,
  BODY_TEXT: 14.8,
  MUTED_TEXT: 4.6,
  AA_MINIMUM: 4.5,
  AAA_MINIMUM: 7.0,
} as const;

// Format Helpers
export const FORMAT = {
  REPLACE_UNDERSCORE: /_/g,
  SPACE: " ",
  PERCENT_MULTIPLIER: 100,
  PERCENT_DECIMALS: 0,
  CONFIDENCE_DECIMALS: 2,
} as const;

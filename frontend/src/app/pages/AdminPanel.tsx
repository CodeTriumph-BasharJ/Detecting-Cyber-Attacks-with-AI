import { useEffect, useState } from "react";
import { Database, Shield, Settings as SettingsIcon, CheckCircle2, XCircle, Upload, Sparkles, Download, Copy, AlertCircle, Loader2 } from "lucide-react";
import { Card } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Switch } from "../components/ui/switch";
import { Button } from "../components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Separator } from "../components/ui/separator";
import { Slider } from "../components/ui/slider"
import {
  getSystemConfig,
  getLogCorpus,
  updateSystemConfig,
  uploadLogFile,
  generateChaosLogs,
  ApiError,
} from "../services/api";
import type { SystemConfig, LogCorpusEntry, BiasProxyConfig, ChaosGenerateResponse } from "../types/api";
import { toast } from "sonner";
import { STRINGS, ARIA_LABELS, API_CONFIG, UI_CONSTANTS } from "../config/constants";

/**
 * Admin Panel - System configuration and log management
 *
 * WCAG 2.1 AA Annotations:
 * - Form labels properly associated with inputs via htmlFor
 * - Focus order: Tabs -> Form fields (top to bottom) -> Action buttons
 * - Keyboard: All controls accessible via Tab/Enter/Space
 * - Error messages announced via aria-live regions (via toast)
 * - Switch controls have visible labels and states
 */

interface BiasProxyRowProps {
  proxy: BiasProxyConfig;
  onToggle: (fieldName: string, value: boolean) => void;
}

function BiasProxyRow({ proxy, onToggle }: BiasProxyRowProps) {
  return (
    <div className="flex items-center justify-between p-4 border-2 border-border cyber-chamfer-sm hover:border-primary/50 transition-all">
      <div className="flex-1">
        <div className="flex items-center gap-2 mb-1">
          <h4 className="font-semibold text-sm">{proxy.field_name}</h4>
          {proxy.is_blocked ? (
            <Badge variant="outline" className="text-xs border-primary text-primary">
              <XCircle className="size-3 mr-1" />
              {STRINGS.BLOCKED}
            </Badge>
          ) : (
            <Badge variant="outline" className="text-xs text-muted-foreground">
              <CheckCircle2 className="size-3 mr-1" />
              {STRINGS.ALLOWED}
            </Badge>
          )}
        </div>
        <p className="text-sm text-muted-foreground">{proxy.description}</p>
      </div>
      <div className="flex items-center gap-3 ml-4">
        <Label htmlFor={`proxy-${proxy.field_name}`} className="text-sm">
          Block from analysis
        </Label>
        <Switch
          id={`proxy-${proxy.field_name}`}
          checked={proxy.is_blocked}
          onCheckedChange={(checked) => onToggle(proxy.field_name, checked)}
          aria-label={`${proxy.is_blocked ? 'Unblock' : 'Block'} ${proxy.field_name} from analysis`}
        />
      </div>
    </div>
  );
}

interface LogEntryRowProps {
  log: LogCorpusEntry;
}

function LogEntryRow({ log }: LogEntryRowProps) {
  return (
    <div className="p-4 border-2 border-border cyber-chamfer-sm hover:border-primary/30 transition-all bg-muted/10">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-xs">
            {log.log_type}
          </Badge>
          <span className="text-xs text-muted-foreground">{log.source}</span>
        </div>
        <div className="flex items-center gap-2">
          {log.processed ? (
            <Badge variant="secondary" className="text-xs">
              <CheckCircle2 className="size-3 mr-1" />
              Processed
            </Badge>
          ) : (
            <Badge variant="outline" className="text-xs">
              Pending
            </Badge>
          )}
          <span className="text-xs text-muted-foreground">
            {new Date(log.timestamp).toLocaleString()}
          </span>
        </div>
      </div>
      <p className="text-sm font-mono text-muted-foreground">{log.content}</p>
    </div>
  );
}

interface ChaosRunResult {
  ok: boolean;
  completedAt: string;
  response?: ChaosGenerateResponse;
  errorMessage?: string;
  httpStatus?: number;
}

interface ChaosResultPanelProps {
  result: ChaosRunResult;
  onCopy: () => void;
}

function getChaosErrorHint(message?: string): string | null {
  if (!message) return null;
  if (
    message.includes("SUPABASE_DB_URL") ||
    message.includes("Chaos engine failed") ||
    message.includes("Chaos engine error")
  ) {
    return STRINGS.CHAOS_ERROR_SUPABASE_HINT;
  }
  return null;
}

function ChaosResultPanel({ result, onCopy }: ChaosResultPanelProps) {
  const payload = result.response ?? { error: result.errorMessage };
  const jsonPreview = JSON.stringify(payload, null, 2);
  const errorHint = getChaosErrorHint(result.errorMessage);

  return (
    <Card
      className="p-6 cyber-chamfer border-2 overflow-hidden"
      role="region"
      aria-live="polite"
      aria-label={STRINGS.CHAOS_RESULT_TITLE}
    >
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="flex items-start gap-3">
          {result.ok ? (
            <CheckCircle2 className="size-8 text-green-600 shrink-0 mt-0.5" aria-hidden="true" />
          ) : (
            <AlertCircle className="size-8 text-destructive shrink-0 mt-0.5" aria-hidden="true" />
          )}
          <div>
            <h3 className="text-lg font-bold uppercase tracking-wide">{STRINGS.CHAOS_RESULT_TITLE}</h3>
            <p className="text-sm text-muted-foreground mt-1">
              {result.ok ? STRINGS.CHAOS_RESULT_SUCCESS : STRINGS.CHAOS_RESULT_ERROR}
            </p>
          </div>
        </div>
        <Badge
          variant={result.ok ? "secondary" : "destructive"}
          className="font-mono text-xs shrink-0"
        >
          {result.ok ? "200 OK" : result.httpStatus ? `HTTP ${result.httpStatus}` : "ERROR"}
        </Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4 text-sm">
        <div className="p-3 border border-border cyber-chamfer-sm bg-muted/20">
          <p className="text-xs text-muted-foreground font-mono uppercase mb-1">{STRINGS.CHAOS_RESULT_STATUS}</p>
          <p className="font-semibold font-mono">
            {result.ok ? `success: ${String(result.response?.success)}` : "failed"}
          </p>
        </div>
        <div className="p-3 border border-border cyber-chamfer-sm bg-muted/20 sm:col-span-2">
          <p className="text-xs text-muted-foreground font-mono uppercase mb-1">{STRINGS.CHAOS_RESULT_COMPLETED}</p>
          <p className="font-semibold font-mono">{new Date(result.completedAt).toLocaleString()}</p>
        </div>
      </div>

      <div className="mb-3">
        <p className="text-xs text-muted-foreground font-mono uppercase mb-1">{STRINGS.CHAOS_RESULT_ENDPOINT}</p>
        <p className="text-sm font-mono break-all">POST {API_CONFIG.BASE_URL}/chaos/generate</p>
      </div>

      {!result.ok && result.errorMessage && (
        <div className="mb-4 space-y-2">
          <p className="text-sm text-destructive font-mono">{result.errorMessage}</p>
          {errorHint && (
            <p className="text-sm text-muted-foreground p-3 border border-border cyber-chamfer-sm bg-muted/20">
              {errorHint}
            </p>
          )}
        </div>
      )}

      {result.ok && (
        <p className="text-sm text-muted-foreground mb-4">{STRINGS.CHAOS_RESULT_HINT}</p>
      )}

      <div className="relative">
        <div className="flex items-center justify-between mb-2">
          <p className="text-xs font-mono uppercase text-muted-foreground">Response JSON</p>
          <Button type="button" variant="outline" size="sm" onClick={onCopy} className="cyber-chamfer-sm h-8">
            <Copy className="size-3.5 mr-1.5" />
            {STRINGS.CHAOS_RESULT_COPY}
          </Button>
        </div>
        <pre className="p-4 text-xs font-mono bg-muted/30 border-2 border-border cyber-chamfer-sm overflow-x-auto text-foreground/90">
          {jsonPreview}
        </pre>
      </div>
    </Card>
  );
}

export default function AdminPanel() {
  const [config, setConfig] = useState<SystemConfig | null>(null);
  const [logs, setLogs] = useState<LogCorpusEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [chaosResult, setChaosResult] = useState<ChaosRunResult | null>(null);
  const [seed, setSeed] = useState("");
  const [falsePositiveFlag, setFalsePositiveFlag] = useState(false);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        const [configData, logsData] = await Promise.all([
          getSystemConfig(),
          getLogCorpus(),
        ]);
        setConfig(configData);
        setLogs(logsData);
      } catch (error) {
        console.error("Failed to load admin data:", error);
        toast.error("Failed to load configuration");
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  const handleBiasProxyToggle = async (fieldName: string, isBlocked: boolean) => {
    if (!config) return;

    try {
      const updatedProxies = config.bias_proxies.map((p) =>
        p.field_name === fieldName ? { ...p, is_blocked: isBlocked } : p
      );

      const updatedConfig = await updateSystemConfig({
        bias_proxies: updatedProxies,
      });

      setConfig(updatedConfig);
      toast.success(`Updated ${fieldName} blocking status`);
    } catch (error) {
      console.error("Failed to update config:", error);
      toast.error("Failed to update configuration");
    }
  };

  const handleConfigUpdate = async (updates: Partial<SystemConfig>) => {
    if (!config) return;

     setConfig({ ...config, ...updates });

    try {
      const updatedConfig = await updateSystemConfig({ ...config, ...updates });
      setConfig(updatedConfig);

      toast.success("Configuration updated successfully");
    } catch (error) {
      setConfig(config);
      console.error("Failed to update config:", error);
      toast.error("Failed to update configuration");
    }
  };

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setSelectedFile(file);

    try {
      setUploading(true);
      const result = await uploadLogFile(file);
      toast.success(`Successfully uploaded ${result.entries_added} log entries`);

      // Reload logs
      const updatedLogs = await getLogCorpus();
      setLogs(updatedLogs);
    } catch (error) {
      console.error("Failed to upload file:", error);
      if (error instanceof ApiError) {
        toast.error(error.message);
      } else {
        toast.error("Failed to upload log file. Please try again.");
      }
    } finally {
      setUploading(false);
      // Reset file input
      event.target.value = "";
    }
  };

  const handleGenerateLogs = async () => {
    let seedNumber: number | undefined;

    if (seed !== "") {
      seedNumber = Number(seed);

      if (
        !Number.isInteger(seedNumber) ||
        seedNumber < UI_CONSTANTS.MIN_SEED ||
        seedNumber > UI_CONSTANTS.MAX_SEED
      ) {
        toast.error(STRINGS.TOAST_INVALID_SEED)
        return;
      }
    }

    try {
      setGenerating(true);
      const response = await generateChaosLogs(falsePositiveFlag, seedNumber);
      const result: ChaosRunResult = {
        ok: true,
        completedAt: new Date().toISOString(),
        response,
      };
      setChaosResult(result);
      toast.success(STRINGS.TOAST_CHAOS_SUCCESS);
    } catch (error) {
      console.error("Failed to generate logs:", error);
      const result: ChaosRunResult = {
        ok: false,
        completedAt: new Date().toISOString(),
        errorMessage: error instanceof ApiError ? error.message : "Unknown error",
        httpStatus: error instanceof ApiError ? error.status : undefined,
      };
      setChaosResult(result);
      toast.error(STRINGS.TOAST_CHAOS_ERROR);
    } finally {
      setGenerating(false);
    }
  };

  const handleCopyChaosResult = async () => {
    if (!chaosResult) return;
    const payload = chaosResult.response ?? { error: chaosResult.errorMessage };
    await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
    toast.success(STRINGS.CHAOS_RESULT_COPIED);
  };

  const handleLoadLog = () => {
    // Download logs as JSON
    const dataStr = JSON.stringify(logs, null, 2);
    const dataBlob = new Blob([dataStr], { type: "application/json" });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `aciro-logs-${Date.now()}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    toast.success("Logs downloaded successfully");
  };

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-center text-muted-foreground">Loading configuration...</p>
      </div>
    );
  }

  if (!config) {
    return (
      <div className="p-8">
        <Card className="p-8 text-center cyber-chamfer border-2">
          <p className="text-muted-foreground">Failed to load configuration</p>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">Admin Panel</h1>
        <p className="text-muted-foreground">
          Manage system configuration, log corpus, and bias controls
        </p>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <Card className="p-6 cyber-chamfer border-2 hover:border-primary/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">Model Version</p>
              <p className="text-xl font-black mt-1">{config.model_version}</p>
            </div>
            <SettingsIcon className="size-10 text-primary/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 hover:border-primary/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">Playbook Version</p>
              <p className="text-xl font-black mt-1">{config.playbook_version}</p>
            </div>
            <Database className="size-10 text-foreground/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 hover:border-primary/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">Log Entries</p>
              <p className="text-xl font-black mt-1">{logs.length}</p>
            </div>
            <Shield className="size-10 text-foreground/40" aria-hidden="true" />
          </div>
        </Card>
      </div>

      {/* Tabbed Content */}
      <Tabs defaultValue="logs" className="w-full">
        <TabsList className="mb-6" aria-label="Admin panel sections">
          <TabsTrigger value="logs">{STRINGS.TAB_LOG_CORPUS}</TabsTrigger>
          <TabsTrigger value="bias">{STRINGS.TAB_BIAS_CONTROLS}</TabsTrigger>
          <TabsTrigger value="config">{STRINGS.TAB_CONFIG}</TabsTrigger>
        </TabsList>

        {/* Log Corpus Tab */}
        <TabsContent value="logs" className="focus-visible:outline-none">
          <div className="space-y-6">
            {/* Actions Section */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Upload */}
              <Card className="p-6 cyber-chamfer border-2">
                <h3 className="text-lg font-bold mb-4 uppercase tracking-wide flex items-center gap-2">
                  <Upload className="size-5" />
                  Upload Log
                </h3>
                <div className="space-y-4">
                  <Label htmlFor="log-file-upload" className="mb-2 block font-mono text-xs uppercase">
                    Select File
                  </Label>
                  {/* Hidden native input */}
                  <Input
                    id="log-file-upload"
                    type="file"
                    accept=".csv,.json,.txt,.log"
                    onChange={handleFileUpload}
                    disabled={uploading}
                    className="hidden"
                  />
                  {/* File name display */}
                  <p className="text-xs text-muted-foreground mt-2">
                    {selectedFile ? selectedFile.name : 'No file selected...'}
                  </p>
                  {/* Styled trigger button */}
                  <button
                    type="button"
                    onClick={() => document.getElementById('log-file-upload')?.click()}
                    disabled={uploading}
                    className="flex items-center justify-center gap-2 px-4 py-1 border-1 cyber-chamfer-sm w-full tracking-wide hover:bg-primary/90 hover:text-black"
                  >
                    <Upload className="size-4" />
                    Upload
                  </button>
                  <p className="text-xs text-muted-foreground font-mono">
                    {STRINGS.UPLOAD_INSTRUCTIONS}
                  </p>
                </div>
              </Card>

              {/* Generate */}
              <Card className="p-6 cyber-chamfer border-2">
                <h3 className="text-lg font-bold mb-4 uppercase tracking-wide flex items-center gap-2">
                  <Sparkles className="size-5" />
                  {STRINGS.CHAOS_GENERATE_TITLE}
                </h3>
                <p className="text-xs text-muted-foreground mb-4 font-mono">
                  {STRINGS.CHAOS_GENERATE_DESC}
                </p>
      <div className="flex items-center gap-3 ml-4">
        <Label htmlFor="chaos-false-positive-flag" className="text-sm">
          Include false positives
        </Label>
        <Switch
          id="chaos-false-positive-flag"
          checked={falsePositiveFlag}
          onCheckedChange={setFalsePositiveFlag}
          aria-label={`${falsePositiveFlag ? "Disable" : "Enable"} false positive generation`}
        />
      </div>
                <Input
                  type="number"
                  min={1}
                  max={999}
                  step={1}
                  placeholder={STRINGS.CHAOS_SEED_PLACEHOLDER}
                  value={seed}
                  onChange={(e) => setSeed(e.target.value)}
                  className="cyber-chamfer-sm border border-border bg-input font-mono"
                  aria-label="Seed"
                />
                <Button
                  onClick={handleGenerateLogs}
                  disabled={generating}
                  className="w-full cyber-chamfer-sm bg-primary hover:bg-primary/90 text-primary-foreground"
                  style={{ boxShadow: "var(--box-shadow-neon-sm)" }}
                >
                  {generating ? (
                    <>
                      <Loader2 className="size-4 mr-2 animate-spin" />
                      {STRINGS.CHAOS_GENERATING}
                    </>
                  ) : (
                    <>
                      <Sparkles className="size-4 mr-2" />
                      {STRINGS.CHAOS_BTN_GENERATE}
                    </>
                  )}
                </Button>
              </Card>

              {/* Load/Download */}
              <Card className="p-6 cyber-chamfer border-2">
                <h3 className="text-lg font-bold mb-4 uppercase tracking-wide flex items-center gap-2">
                  <Download className="size-5" />
                  Load Logs
                </h3>
                <p className="text-xs text-muted-foreground mb-4 font-mono">
                  Download current logs as JSON file
                </p>
                <Button
                  onClick={handleLoadLog}
                  disabled={logs.length === 0}
                  variant="outline"
                  className="w-full cyber-chamfer-sm"
                >
                  <Download className="size-4 mr-2" />
                  Download ({logs.length})
                </Button>
              </Card>
            </div>

            {chaosResult && (
              <ChaosResultPanel result={chaosResult} onCopy={handleCopyChaosResult} />
            )}

            {/* Log Entries */}
            <h2 className="text-xl font-semibold">Recent Log Entries</h2>
            {logs.length === 0 ? (
              <Card className="p-8 text-center cyber-chamfer border-2">
                <Database className="size-12 mx-auto text-muted-foreground mb-4" />
                <p className="text-muted-foreground">{STRINGS.NO_LOGS}</p>
                <p className="text-sm text-muted-foreground mt-1">
                  {STRINGS.NO_LOGS_SUBTITLE}
                </p>
              </Card>
            ) : (
              <div className="space-y-3">
                {logs.map((log) => (
                  <LogEntryRow key={log.id} log={log} />
                ))}
              </div>
            )}
          </div>
        </TabsContent>

        {/* Bias Controls Tab */}
        <TabsContent value="bias" className="focus-visible:outline-none">
          <Card className="p-6 mb-6 cyber-chamfer border-2">
            <div className="flex items-start gap-4 mb-6">
              <Shield className="size-8 text-primary" aria-hidden="true" />
              <div>
                <h2 className="text-xl font-semibold mb-2">Demographic Field Controls</h2>
                <p className="text-muted-foreground">
                  Configure which demographic fields are blocked from AI analysis to
                  ensure bias-free decision making.
                </p>
              </div>
            </div>

            <Separator className="my-6" />

            <div className="space-y-3">
              {config.bias_proxies.map((proxy) => (
                <BiasProxyRow
                  key={proxy.field_name}
                  proxy={proxy}
                  onToggle={handleBiasProxyToggle}
                />
              ))}
            </div>

            <div className="mt-6 p-4 bg-primary/5 cyber-chamfer-sm border-2 border-primary/30">
              <p className="text-sm font-semibold text-primary">
                ✓ Best Practice
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                Keep all demographic fields blocked to ensure decisions are made
                solely on technical indicators.
              </p>
            </div>
          </Card>
        </TabsContent>

        {/* System Config Tab */}
        <TabsContent value="config" className="focus-visible:outline-none">
          <Card className="p-6 cyber-chamfer border-2">
            <h2 className="text-xl font-semibold mb-6">System Configuration</h2>

            <div className="space-y-6">
              {/* Log Retention Button Group */}
              <div>
                <Label htmlFor="retention-days" className="mb-2 block">
                  Log Retention Period
                </Label>
                <div className="flex gap-2">
                  {[7, 30, 90].map((days) => (
                    <Button
                      key={days}
                      type="button"
                      variant={config.log_retention_days === days ? "default" : "outline"}
                      className="w-24"
                      onClick={() =>
                        handleConfigUpdate({
                          log_retention_days: days,
                        })
                      }
                    >
                      {days} Days
                    </Button>
                  ))}
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  Logs older than this will be automatically deleted
                </p>
              </div>

              <Separator />

              {/* Auto-Block Slider Scale */}
              <div>
                <div className="flex justify-between items-center mb-2">
                  <Label htmlFor="auto-block-threshold">
                    Auto-Block Confidence Threshold
                  </Label>
                  <span className="text-sm font-mono font-semibold bg-muted px-2 py-0.5 rounded">
                    {config.auto_block_threshold.toFixed(2)}
                  </span>
                </div>
                <div className="flex items-center gap-4 py-2">
                  <Slider
                    id="auto-block-threshold"
                    min={0}
                    max={1}
                    step={0.01}
                    value={[config.auto_block_threshold]}
                    onValueChange={(value) =>
                      setConfig({
                        ...config!, auto_block_threshold: value[0]
                      })
                    }
                    onValueCommit={(value) =>
                      handleConfigUpdate({
                        auto_block_threshold: value[0],
                      })
                    }
                    className="w-full max-w-md"
                  />
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  Incidents with confidence above this threshold will trigger
                  automatic blocking (range: 0.0 - 1.0)
                </p>
              </div>

              <Separator />

              <div>
                <h3 className="font-semibold mb-3">Current Versions</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">AI Model:</span>
                    <span className="font-mono">{config.model_version}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Security Playbook:</span>
                    <span className="font-mono">{config.playbook_version}</span>
                  </div>
                </div>
              </div>
            </div>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

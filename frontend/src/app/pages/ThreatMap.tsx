import { useEffect, useState, useCallback } from "react";
import { Link } from "react-router";
import { AlertTriangle, Activity, Shield, TrendingUp, Search, Loader2, ShieldAlert, UserCog } from "lucide-react";
import { toast } from "sonner";
import { Card } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { QueryAnswerPanel } from "../components/QueryAnswerPanel";
import { getIncidents, submitQuery, ApiError } from "../services/api";
import { adaptQueryAnswer } from "../services/queryAdapter";
import {
  getStoredQueryResult,
  setQueryResult,
} from "../services/incidentStore";
import type { Incident, QueryResult } from "../types/api";
import { STRINGS, ARIA_LABELS } from "../config/constants";

/**
 * Threat Map Dashboard - Overview of all security incidents
 *
 * WCAG 2.1 AA Annotations:
 * - All severity badges meet AAA contrast ratios (>7:1)
 * - Focus order: Card container -> Severity badge -> "Investigate" button
 * - ARIA: Each incident card has role="article" with labelledby pointing to title
 * - Keyboard: Enter/Space activates "Investigate" button
 * - Status updates announced to screen readers via aria-live
 */

interface IncidentCardProps {
  incident: Incident;
}

function IncidentCard({ incident }: IncidentCardProps) {
  return (
    <Card
      className="p-6 hover:shadow-lg transition-shadow focus-within:ring-2 focus-within:ring-ring"
      role="article"
      aria-labelledby={`incident-${incident.incident_id}-title`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <h3
              id={`incident-${incident.incident_id}-title`}
              className="font-semibold text-lg"
            >
              {incident.incident_id}
            </h3>
            <Badge variant="outline">
              {incident.attack_type.replace(/_/g, " ")}
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            {new Date(incident.timestamp).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Summary */}
      <div className="mb-4">
        <div className="flex items-center gap-2 text-sm">
          <AlertTriangle className="size-4 text-destructive" aria-hidden="true" />
          <span className="font-medium">{STRINGS.SUMMARY_LABEL}</span>
        </div>
        <p className="text-sm text-muted-foreground mt-2">{incident.summary}</p>
      </div>

      {/* IoCs */}
      <div className="mb-4">
        <p className="text-xs font-medium text-muted-foreground mb-2">
          {STRINGS.IOCS_LABEL}
        </p>
        <div className="flex flex-wrap gap-2">
          {incident.iocs.slice(0, 3).map((ioc, idx) => (
            <Badge key={idx} variant="outline" className="text-xs">
              {ioc.type}: {ioc.value}
            </Badge>
          ))}
          {incident.iocs.length > 3 && (
            <Badge variant="outline" className="text-xs">
              +{incident.iocs.length - 3} {STRINGS.MORE_SUFFIX}
            </Badge>
          )}
        </div>
      </div>

      {/* Action */}
      <div className="flex justify-end pt-4 border-t border-border">
        <Link to={`/reasoning/${incident.incident_id}`}>
          <Button
            size="sm"
            aria-label={`${ARIA_LABELS.INVESTIGATE_PREFIX} ${incident.incident_id}`}
          >
            {STRINGS.BTN_INVESTIGATE}
          </Button>
        </Link>
      </div>
    </Card>
  );
}

export default function ThreatMap() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [queryLoading, setQueryLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [lastQuery, setLastQuery] = useState("");
  const [queryResult, setQueryResultState] = useState<QueryResult | null>(null);

  const loadIncidents = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getIncidents();
      setIncidents(data);
    } catch (error) {
      console.error("Failed to load incidents:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const stored = getStoredQueryResult();
    if (stored) {
      setLastQuery(stored.query);
      setQueryResultState(stored.result);
    }
    loadIncidents();
  }, [loadIncidents]);

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = searchQuery.trim();
    if (!trimmed || queryLoading) return;

    try {
      setQueryLoading(true);
      const response = await submitQuery({ text: trimmed });
      const adapted = adaptQueryAnswer(response);
      setQueryResult(trimmed, adapted);
      setQueryResultState(adapted);
      setLastQuery(trimmed);

      // Backend owns incident shapes — refresh from GET /api/incidents
      const fromApi = await getIncidents();
      setIncidents(fromApi);

      toast.success(
        fromApi.length > 0
          ? `Analysis complete — ${fromApi.length} incident(s) detected`
          : "Analysis complete",
      );
    } catch (error) {
      const message =
        error instanceof ApiError ? error.message : STRINGS.QUERY_ERROR;
      toast.error(message);
      if (error instanceof ApiError && error.status === 408) {
        toast.error("The query timed out — try a shorter question.");
      }
    } finally {
      setQueryLoading(false);
    }
  };

  const filteredIncidents = incidents.filter((i) => {
      // Skip local filter while the bar still holds the last submitted analysis query
      if (!searchQuery || searchQuery === lastQuery) return true;
      const query = searchQuery.toLowerCase();
      return (
        i.incident_id.toLowerCase().includes(query) ||
        i.attack_type.toLowerCase().includes(query) ||
        i.summary.toLowerCase().includes(query) ||
        i.iocs.some((ioc) => ioc.value.toLowerCase().includes(query))
      );
    });

  const stats = {
    total: incidents.length,
    bruteForce: incidents.filter((i) => i.attack_type === "BRUTE_FORCE").length,
    exfiltration: incidents.filter((i) => i.attack_type === "DATA_EXFILTRATION").length,
    lateralMovement: incidents.filter((i) => i.attack_type === "LATERAL_MOVEMENT").length,
    privilegeEscalation: incidents.filter((i) => i.attack_type === "PRIVILEGE_ESCALATION").length,
  };

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-4 mb-3">
          <div className="h-12 w-1 bg-primary" />
          <h1 className="text-4xl font-black tracking-wide">{STRINGS.THREAT_MAP_TITLE}</h1>
        </div>
        <p className="text-muted-foreground font-mono text-sm ml-5">
          {STRINGS.THREAT_MAP_SUBTITLE}
        </p>

        {/* Search Bar — Enter submits to POST /api/query; typing filters results */}
        <form onSubmit={handleSearchSubmit} className="mt-6 ml-5 max-w-2xl">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-5 text-muted-foreground" />
            <Input
              type="text"
              placeholder={STRINGS.QUERY_PLACEHOLDER}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              disabled={queryLoading}
              className="pl-10 pr-10 cyber-chamfer-sm border border-border bg-input font-mono"
              aria-label="Security analysis query"
            />
            {queryLoading && (
              <Loader2
                className="absolute right-3 top-1/2 -translate-y-1/2 size-5 animate-spin text-primary"
                aria-hidden="true"
              />
            )}
          </div>
          {queryLoading && (
            <p className="text-xs text-muted-foreground font-mono mt-2 ml-1" aria-live="polite">
              {STRINGS.QUERY_ANALYZING}
            </p>
          )}
        </form>
      </div>

      {/* Query answer — shown after a successful analysis */}
      {queryResult && lastQuery && (
        <QueryAnswerPanel query={lastQuery} result={queryResult} />
      )}

      {/* Stats Overview */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
        <Card className="p-6 cyber-chamfer border-2 hover:border-primary/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">{STRINGS.STAT_TOTAL_INCIDENTS}</p>
              <p className="text-3xl font-black mt-1">{stats.total}</p>
            </div>
            <Activity className="size-10 text-primary/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 border-orange-500/30 hover:border-orange-500/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">{STRINGS.STAT_BRUTE_FORCE}</p>
              <p className="text-3xl font-black mt-1 text-orange-400">{stats.bruteForce}</p>
            </div>
            <TrendingUp className="size-10 text-orange-500/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 border-red-500/30 hover:border-red-500/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">{STRINGS.STAT_DATA_EXFIL}</p>
              <p className="text-3xl font-black mt-1 text-red-400">{stats.exfiltration}</p>
            </div>
            <AlertTriangle className="size-10 text-red-500/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 border-purple-500/30 hover:border-purple-500/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">{STRINGS.STAT_LATERAL_MOVEMENT}</p>
              <p className="text-3xl font-black mt-1 text-purple-400">{stats.lateralMovement}</p>
            </div>
            <ShieldAlert className="size-10 text-purple-500/40" aria-hidden="true" />
          </div>
        </Card>
        <Card className="p-6 cyber-chamfer border-2 border-yellow-500/30 hover:border-yellow-500/50 transition-all">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground font-mono uppercase tracking-wider">{STRINGS.STAT_PRIVILEGE_ESCALATION}</p>
              <p className="text-3xl font-black mt-1 text-yellow-400">{stats.privilegeEscalation}</p>
            </div>
            <UserCog className="size-10 text-yellow-500/40" aria-hidden="true" />
          </div>
        </Card>
      </div>

      {/* Incidents List */}
      <div
        className="space-y-4"
        role="region"
        aria-live="polite"
        aria-label={ARIA_LABELS.INCIDENTS_LIST}
      >
        {loading ? (
          <p className="text-center text-muted-foreground py-8">{STRINGS.LOADING_INCIDENTS}</p>
        ) : filteredIncidents.length === 0 ? (
          <Card className="p-8 text-center">
            <Shield className="size-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-muted-foreground">
              {queryResult ? STRINGS.QUERY_NO_INCIDENTS : STRINGS.NO_INCIDENTS}
            </p>
            {!queryResult && (
              <p className="text-sm text-muted-foreground mt-2 font-mono">
                {STRINGS.QUERY_PLACEHOLDER}
              </p>
            )}
          </Card>
        ) : (
          filteredIncidents.map((incident) => (
            <IncidentCard key={incident.incident_id} incident={incident} />
          ))
        )}
      </div>
    </div>
  );
}

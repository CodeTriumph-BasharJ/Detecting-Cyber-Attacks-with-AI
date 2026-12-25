import { useEffect, useState } from "react";
import { useParams, Link } from "react-router";
import { ArrowLeft, CheckCircle2, FileText, AlertCircle } from "lucide-react";
import { Card } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Separator } from "../components/ui/separator";
import { getIncidentDetail } from "../services/api";
import { getStoredQueryResult } from "../services/incidentStore";
import type { IncidentDetail } from "../types/api";
import { STRINGS, ARIA_LABELS, FORMAT } from "../config/constants";

interface ReasoningStepProps {
  step: IncidentDetail["reasoning_trace"][0];
  isLast: boolean;
}

function ReasoningStep({ step, isLast }: ReasoningStepProps) {
  return (
    <div className="relative pl-8 pb-8" role="listitem">
      <div className="absolute left-0 top-1.5 size-4 rounded-full bg-primary ring-4 ring-background" />
      {!isLast && (
        <div className="absolute left-2 top-6 bottom-0 w-0.5 bg-border" aria-hidden="true" />
      )}

      <div>
        <h3 className="font-semibold mb-2">{STRINGS.STEP_PREFIX} {step.step_number}</h3>
        <p className="text-sm text-muted-foreground mb-3">{step.description}</p>

        {step.evidence.length > 0 && (
          <div className="space-y-2">
            <p className="text-xs font-medium text-muted-foreground">{STRINGS.EVIDENCE_LABEL}</p>
            <ul className="space-y-1.5">
              {step.evidence.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2 text-sm">
                  <CheckCircle2
                    className="size-4 text-green-600 mt-0.5 shrink-0"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

interface PlaybookCitationCardProps {
  citation: IncidentDetail["playbook_citations"][0];
}

function PlaybookCitationCard({ citation }: PlaybookCitationCardProps) {
  return (
    <Card className="p-4 cyber-chamfer-sm border-2">
      <div className="flex items-center gap-3">
        <FileText className="size-5 text-primary shrink-0" aria-hidden="true" />
        <h4 className="font-semibold text-sm">{citation.section}</h4>
      </div>
    </Card>
  );
}

export default function ReasoningDashboard() {
  const { id } = useParams<{ id: string }>();
  const [incident, setIncident] = useState<IncidentDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadIncident() {
      if (!id) return;

      try {
        setLoading(true);
        const data = await getIncidentDetail(id);
        setIncident(data);
      } catch (error) {
        console.error("Failed to load incident:", error);
      } finally {
        setLoading(false);
      }
    }

    loadIncident();
  }, [id]);

  if (loading) {
    return (
      <div className="p-8">
        <p className="text-center text-muted-foreground">{STRINGS.LOADING_INCIDENT_DETAILS}</p>
      </div>
    );
  }

  if (!incident) {
    const hasStoredQuery = getStoredQueryResult() !== null;
    return (
      <div className="p-8">
        <Card className="p-8 text-center cyber-chamfer border-2">
          <AlertCircle className="size-12 mx-auto text-muted-foreground mb-4" />
          <p className="text-muted-foreground">{STRINGS.INCIDENT_NOT_FOUND}</p>
          {hasStoredQuery && (
            <p className="text-sm text-muted-foreground mt-2 font-mono">
              Run an analysis on the Threat Map first, then investigate a detected incident.
            </p>
          )}
          <Link to="/">
            <Button variant="outline" className="mt-4">
              {STRINGS.BTN_RETURN_TO_THREAT_MAP}
            </Button>
          </Link>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="mb-8">
        <Link to="/">
          <Button
            variant="ghost"
            size="sm"
            className="mb-4"
            aria-label={ARIA_LABELS.BACK_TO_THREAT_MAP}
          >
            <ArrowLeft className="size-4 mr-2" />
            {STRINGS.BTN_BACK_TO_THREAT_MAP}
          </Button>
        </Link>

        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">{incident.incident_id}</h1>
            <p className="text-muted-foreground">
              {STRINGS.DETECTED_ON} {new Date(incident.timestamp).toLocaleString()}
            </p>
          </div>
          <Badge variant="outline">
            {incident.attack_type.replace(FORMAT.REPLACE_UNDERSCORE, FORMAT.SPACE)}
          </Badge>
        </div>
      </div>

      <Card className="p-6 mb-6 cyber-chamfer border-2">
        <h2 className="font-semibold mb-2">{STRINGS.SUMMARY_LABEL}</h2>
        <p className="text-sm text-muted-foreground">{incident.summary}</p>
      </Card>

      <Tabs defaultValue="reasoning" className="w-full">
        <TabsList className="mb-6" aria-label={ARIA_LABELS.INCIDENT_ANALYSIS_SECTIONS}>
          <TabsTrigger value="reasoning">{STRINGS.TAB_REASONING}</TabsTrigger>
          <TabsTrigger value="playbook">{STRINGS.TAB_PLAYBOOK}</TabsTrigger>
          <TabsTrigger value="iocs">{STRINGS.TAB_IOCS}</TabsTrigger>
          <TabsTrigger value="logs">{STRINGS.TAB_RAW_LOGS}</TabsTrigger>
        </TabsList>

        <TabsContent value="reasoning" className="focus-visible:outline-none">
          <Card className="p-6 cyber-chamfer border-2">
            <h2 className="text-xl font-semibold mb-6">{STRINGS.REASONING_PROCESS_TITLE}</h2>
            <div role="list" aria-label={ARIA_LABELS.REASONING_STEPS}>
              {incident.reasoning_trace.map((step, idx) => (
                <ReasoningStep
                  key={step.step_number}
                  step={step}
                  isLast={idx === incident.reasoning_trace.length - 1}
                />
              ))}
            </div>
          </Card>
        </TabsContent>

        <TabsContent value="playbook" className="focus-visible:outline-none">
          <div className="space-y-4">
            <h2 className="text-xl font-semibold">{STRINGS.PLAYBOOK_TITLE}</h2>
            {incident.playbook_citations.length === 0 ? (
              <p className="text-sm text-muted-foreground">{STRINGS.PLAYBOOK_EMPTY}</p>
            ) : (
              incident.playbook_citations.map((citation, idx) => (
                <PlaybookCitationCard key={idx} citation={citation} />
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="iocs" className="focus-visible:outline-none">
          <Card className="p-6 cyber-chamfer border-2">
            <h2 className="text-xl font-semibold mb-6">{STRINGS.IOCS_TITLE}</h2>
            <div className="space-y-4">
              {incident.iocs.map((ioc, idx) => (
                <div key={idx} className="p-4 border-2 border-border cyber-chamfer-sm">
                  <Badge variant="outline" className="mb-2">
                    {ioc.type}
                  </Badge>
                  <p className="font-mono text-sm">{ioc.value}</p>
                  {ioc.source && (
                    <p className="text-xs text-muted-foreground mt-1">
                      {STRINGS.SOURCE_PREFIX} {ioc.source}
                    </p>
                  )}
                </div>
              ))}
            </div>

            {incident.affected_assets.length > 0 && (
              <>
                <Separator className="my-6" />
                <div>
                  <h3 className="font-semibold mb-3">{STRINGS.AFFECTED_ASSETS_TITLE}</h3>
                  <div className="flex flex-wrap gap-2">
                    {incident.affected_assets.map((asset, idx) => (
                      <Badge key={idx} variant="secondary">
                        {asset}
                      </Badge>
                    ))}
                  </div>
                </div>
              </>
            )}
          </Card>
        </TabsContent>

        <TabsContent value="logs" className="focus-visible:outline-none">
          <Card className="p-6 cyber-chamfer border-2">
            <h2 className="text-xl font-semibold mb-6">{STRINGS.RAW_LOGS_TITLE}</h2>
            <div className="bg-muted p-4 rounded-lg font-mono text-sm space-y-1">
              {incident.raw_logs.map((log, idx) => (
                <div key={idx} className="text-muted-foreground whitespace-pre-wrap">
                  {log}
                </div>
              ))}
            </div>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

import { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp, Sparkles } from "lucide-react";
import { Card } from "./ui/card";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import type { MitigationItem, QueryResult } from "../types/api";
import { STRINGS } from "../config/constants";
import { cn } from "./ui/utils";

interface QueryAnswerPanelProps {
  query: string;
  result: QueryResult;
}

function renderInlineBold(text: string) {
  const parts = text.split(/\*\*(.+?)\*\*/g);
  return parts.map((part, idx) =>
    idx % 2 === 1 ? (
      <strong key={idx} className="font-semibold text-foreground">
        {part}
      </strong>
    ) : (
      <span key={idx}>{part}</span>
    ),
  );
}

function highlightPageRefs(text: string) {
  const segments = text.split(/(\(Source\s+\d+,\s*page\s+\d+\))/gi);
  return segments.map((segment, idx) =>
    /\(Source\s+\d+,\s*page\s+\d+\)/i.test(segment) ? (
      <Badge key={idx} variant="outline" className="mx-0.5 text-xs align-middle">
        <BookOpen className="size-3 mr-1 inline" aria-hidden="true" />
        {segment.replace(/[()]/g, "")}
      </Badge>
    ) : (
      <span key={idx}>{renderInlineBold(segment)}</span>
    ),
  );
}

function MitigationCard({ item }: { item: MitigationItem }) {
  const parts = item.body.split(/Reasoning:\s*/i);
  const actionText = parts[0]?.trim() ?? item.body;
  const reasoningText = parts[1]?.trim();

  return (
    <li className="border-l-2 border-primary/40 pl-4 py-2">
      <div className="flex items-start gap-2 mb-1">
        <span className="font-mono text-xs text-muted-foreground shrink-0 mt-0.5">
          {item.number}.
        </span>
        <h4 className="font-semibold text-sm">{item.title}</h4>
      </div>
      <p className="text-sm text-muted-foreground ml-5">{highlightPageRefs(actionText)}</p>
      {reasoningText && (
        <p className="text-xs text-muted-foreground ml-5 mt-2 italic">
          <span className="font-medium not-italic">Reasoning: </span>
          {highlightPageRefs(reasoningText)}
        </p>
      )}
      {item.pageRefs.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-2 ml-5">
          {item.pageRefs.map((ref, idx) => (
            <Badge key={idx} variant="secondary" className="text-xs">
              {ref.replace(/[()]/g, "")}
            </Badge>
          ))}
        </div>
      )}
    </li>
  );
}

export function QueryAnswerPanel({ query, result }: QueryAnswerPanelProps) {
  const [expanded, setExpanded] = useState(true);
  const hasStructured = result.mitigations.length > 0;

  return (
    <Card className="p-6 mb-6 cyber-chamfer border-2 border-primary/30">
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="flex items-start gap-3">
          <Sparkles className="size-6 text-primary shrink-0 mt-0.5" aria-hidden="true" />
          <div>
            <h2 className="text-lg font-bold">{STRINGS.QUERY_ANSWER_TITLE}</h2>
            <p className="text-sm text-muted-foreground font-mono mt-1 line-clamp-2">
              &ldquo;{query}&rdquo;
            </p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setExpanded((v) => !v)}
          aria-expanded={expanded}
        >
          {expanded ? (
            <>
              <ChevronUp className="size-4 mr-1" />
              {STRINGS.BTN_HIDE_ANSWER}
            </>
          ) : (
            <>
              <ChevronDown className="size-4 mr-1" />
              {STRINGS.BTN_VIEW_FULL_ANSWER}
            </>
          )}
        </Button>
      </div>

      <div
        className={cn(!expanded && "max-h-32 overflow-hidden relative")}
        aria-live="polite"
      >
        {!expanded && (
          <div className="absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-card to-transparent pointer-events-none" />
        )}

        {result.answer ? (
          hasStructured ? (
            <ol className="space-y-1 list-none" aria-label="Mitigation recommendations">
              {result.mitigations.map((item) => (
                <MitigationCard key={item.number} item={item} />
              ))}
            </ol>
          ) : (
            <div className="text-sm text-muted-foreground whitespace-pre-wrap leading-relaxed">
              {highlightPageRefs(result.answer)}
            </div>
          )
        ) : (
          <p className="text-sm text-muted-foreground">{STRINGS.QUERY_ANSWER_EMPTY}</p>
        )}
      </div>
    </Card>
  );
}

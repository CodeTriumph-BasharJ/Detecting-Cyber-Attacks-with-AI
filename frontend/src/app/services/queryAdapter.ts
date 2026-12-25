/**
 * Adapts POST /api/query answer text into display shapes for QueryAnswerPanel.
 * Incidents come from GET /api/incidents — not built here.
 */

import type {
  BackendQueryResponse,
  MitigationItem,
  QueryResult,
} from "../types/api";

export function cleanAnswerText(answer: string): string {
  return answer
    .replace(/\n*End of Query Answer\s*$/i, "")
    .replace(/^Response\s+\d+:\s*/i, "")
    .trim();
}

export function parseMitigations(answer: string): MitigationItem[] {
  const cleaned = cleanAnswerText(answer);
  const items: MitigationItem[] = [];
  const pattern = /(\d+)\.\s+\*\*(.+?)\*\*:\s*([\s\S]*?)(?=\n\d+\.\s+\*\*|$)/g;

  let match: RegExpExecArray | null;
  while ((match = pattern.exec(cleaned)) !== null) {
    const body = match[3].trim();
    const pageRefs = [...body.matchAll(/\(Source\s+\d+,\s*page\s+\d+\)/gi)].map((m) => m[0]);
    items.push({
      number: Number(match[1]),
      title: match[2].trim(),
      body,
      pageRefs,
    });
  }

  return items;
}

/** Parse LLM answer only — incidents are loaded via GET /api/incidents. */
export function adaptQueryAnswer(
  response: Pick<BackendQueryResponse, "answer">,
): QueryResult {
  const answer = response.answer ?? "";
  return {
    answer: cleanAnswerText(answer),
    mitigations: parseMitigations(answer),
  };
}

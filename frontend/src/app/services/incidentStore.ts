/**
 * Session-scoped store for the last query answer panel.
 * Incidents are loaded from GET /api/incidents — not cached here.
 */

import type { QueryResult } from "../types/api";

const STORAGE_KEY = "aciro_query_result";

export interface StoredQueryResult {
  query: string;
  result: QueryResult;
  storedAt: string;
}

function readStorage(): StoredQueryResult | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as StoredQueryResult;
  } catch {
    return null;
  }
}

function writeStorage(data: StoredQueryResult): void {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data));
}

export function getStoredQueryResult(): StoredQueryResult | null {
  return readStorage();
}

export function setQueryResult(query: string, result: QueryResult): void {
  writeStorage({
    query,
    result,
    storedAt: new Date().toISOString(),
  });
}

export function getStoredAnswer(): string {
  return readStorage()?.result.answer ?? "";
}

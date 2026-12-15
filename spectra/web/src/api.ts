export type Arm = 'graph' | 'vector' | 'hybrid' | 'graph_off';

export const armNames: Record<Arm, string> = {
  graph: 'SPECTRA',
  vector: 'Vector',
  hybrid: 'Hybrid',
  graph_off: 'Structure (graph off)',
};

export type Doc = {
  id: string;
  title: string;
  section: string;
  text: string;
  table: string;
  release: string;
};

export type Highlight = { doc_id: string; row: number; col: number };

export type Result = {
  question: string;
  arm: Arm;
  answer: string;
  model: string;
  latency_ms: number;
  usd: number;
  status: 'ok' | 'abstain' | 'error';
  path: string[];
  graph_path?: string[];
  evidence: Doc[];
  citations: number[];
  highlight: Highlight | null;
  mode: 'live' | 'example' | 'replay';
};

export type Status = {
  graph: boolean;
  model: string;
  articles: number;
  tables: number;
  questions: number;
  ready: boolean;
};

export type Metrics = {
  model?: string;
  retrieval?: Metrics;
  n: number;
  split: string;
  valid_gold?: number;
  arms: Partial<Record<Arm, {
    accuracy: number;
    recall1: number;
    recall5: number;
    mean_ms: number;
    p95_ms: number;
    mean_usd: number;
  }>>;
  cases?: { question: string; gold: string; answers: Partial<Record<Arm, string>> }[];
};

export async function json<T>(path: string, payload?: object, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    signal,
    ...(payload && {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  });
  if (!response.ok) {
    const details = await response.json().catch(() => null);
    const message = typeof details?.detail === 'string' ? details.detail : `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const milliseconds = (value: number) => value >= 1000
  ? `${(value / 1000).toFixed(2)} s`
  : `${Math.round(value).toLocaleString()} ms`;

export const dollars = (value: number) => `$${value.toFixed(value ? 5 : 2)}`;

export function tableRows(table: string): string[][] {
  return table.split(/\r?\n/).flatMap((line) => {
    const clean = line.trim();
    if (!clean.startsWith('|') || !clean.endsWith('|')) return [];
    const cells = clean.slice(1, -1).split('|').map((cell) => cell.trim());
    return cells.every((cell) => /^:?-+:?$/.test(cell)) ? [] : [cells];
  });
}

export function docName(doc: Doc) {
  return doc.title.split(' - ')[0];
}

export function tableName(doc: Doc) {
  return doc.text.match(/Table\s+\d+(?:\.\d+)*-\d+/i)?.[0] ?? '';
}

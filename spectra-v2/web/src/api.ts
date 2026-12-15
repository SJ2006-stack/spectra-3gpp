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
  projected?: boolean;
  model: string;
  articles: number;
  tables: number;
  questions: number;
  ready: boolean;
};

export type Outcome = {
  correct: boolean | null;
  rank: number | null;
  cited: boolean;
  status: string;
};

export type BenchmarkCase = {
  id?: number | string;
  question: string;
  gold: string;
  answers: Partial<Record<Arm, string>>;
  outcomes?: Partial<Record<Arm, Outcome>>;
};

export type Metrics = {
  model?: string;
  partial?: boolean;
  retrieval?: Metrics;
  n: number;
  split: string;
  valid_gold?: number;
  arms: Partial<Record<Arm, {
    accuracy: number | null;
    recall1: number;
    recall3: number;
    recall5: number;
    mean_ms: number;
    p95_ms: number;
    mean_usd: number;
  }>>;
  cases?: BenchmarkCase[];
};

export const recorded = (window as Window & {spectraData?: Record<string, unknown>}).spectraData;

export async function json<T>(path: string, payload?: object, signal?: AbortSignal): Promise<T> {
  if (recorded) {
    const url = (window as Window & { spectraFiles?: Record<string,string> }).spectraFiles?.[path];
    if (!(path in recorded) && url) {
      const response = await fetch(url, { signal });
      if (!response.ok) throw new Error('Could not load the archived results.');
      recorded[path] = await response.json();
    }
    if (!(path in recorded)) throw new Error('Start the local app to run a new question.');
    return recorded[path] as T;
  }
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

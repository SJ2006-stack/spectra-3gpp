import { useEffect, useState } from 'react';
import {
  ArrowRight, ArrowUpRight, ChartBar, CheckCircle, Circuitry, ClipboardText, Clock,
  Database, Flask, GitBranch, Lightning, ListMagnifyingGlass, Table, WarningCircle,
} from '@phosphor-icons/react';
import { armNames, docName, dollars, json, milliseconds, tableName, tableRows } from './api';
import type { Arm, Doc, Highlight, Metrics, Result } from './api';
import { Empty, ErrorNotice, Loading, Pill, SourceCard, SourceTable, Trace } from './evidence';

export type OpenSource = (doc: Doc, highlight?: Highlight | null) => void;

export function Mode({ value }: { value: Result['mode'] }) {
  if (value === 'example') return <Pill tone="blue">Source lookup example</Pill>;
  if (value === 'replay') return <Pill tone="blue">Recorded replay</Pill>;
  return <Pill tone="teal"><span className="signal-dot" /> Live run</Pill>;
}

export function AnswerText({ answer, onCite }: { answer: string; onCite: (index: number) => void }) {
  const measurement = answer.match(/^([+-]?\d[\d.,]*)\s+([a-zA-Z%°][a-zA-Z%°/²³⁻¹]*)$/);
  if (measurement) return <p className="answer-measurement">{measurement[1]} <small>{measurement[2]}</small></p>;
  return <div className="answer-copy">{answer.split(/\n{2,}/).map((paragraph, index) => (
    <p key={index}>{paragraph.split(/(\*\*[^*]+\*\*|\[\d+\])/g).map((part, partIndex) => {
      if (part.startsWith('**') && part.endsWith('**')) return <strong key={partIndex}>{part.slice(2, -2)}</strong>;
      if (/^\[\d+\]$/.test(part)) return <button type="button" key={partIndex} className="inline-cite" onClick={() => onCite(Number(part.slice(1, -1)) - 1)} aria-label={`Show source ${part.slice(1, -1)}`}>{part.slice(1, -1)}</button>;
      return part;
    })}</p>
  ))}</div>;
}

export function AnswerPanel({ result, pending, error, onCite }: {
  result: Result | null;
  pending: boolean;
  error: string;
  onCite: (index: number) => void;
}) {
  const [copied, setCopied] = useState(false);
  useEffect(() => setCopied(false), [result]);
  return <section className="panel answer-panel" aria-labelledby="answer-heading">
    <div className="pane-title">
      <span className="pane-icon answer"><Lightning size={20} /></span>
      <h2 id="answer-heading">Answer</h2>
      {result && !pending && <Mode value={result.mode} />}
    </div>
    {pending ? <Loading>Investigating the standards corpus…</Loading> : error ? <ErrorNotice message={error} /> : result ? (
      <div className="answer-body">
        <div className="answer-result">
          {result.status === 'ok' ? <AnswerText answer={result.answer} onCite={onCite} /> : <div className="answer-alert">
            <WarningCircle size={20} />
            <div><strong>{result.status === 'abstain' ? 'Insufficient evidence' : 'Run failed'}</strong><AnswerText answer={result.answer} onCite={onCite} /></div>
          </div>}
        </div>
        {result.citations.length > 0 && <div className="cited-sources">
          <h3>Citations</h3>
          {result.citations.map(index => result.evidence[index] && <SourceCard key={index} doc={result.evidence[index]} index={index} onClick={() => onCite(index)} />)}
        </div>}
        <div className="answer-meta">
          <span><Circuitry size={15} /> {result.mode === 'example' ? 'Source table lookup' : armNames[result.arm]}</span>
          {result.mode !== 'example' && <><span><Clock size={15} /> {milliseconds(result.latency_ms)}</span><span>{dollars(result.usd)}</span>{result.model && <span>{result.model}</span>}</>}
          {result.status === 'ok' && typeof navigator.clipboard !== 'undefined' && <button className="text-button meta-copy" onClick={async () => {
            try {
              await navigator.clipboard.writeText(result.answer);
              setCopied(true);
            } catch {
              setCopied(false);
            }
          }}>{copied ? <CheckCircle size={16} /> : <ClipboardText size={16} />} {copied ? 'Copied' : 'Copy'}</button>}
        </div>
      </div>
    ) : <Empty>Run a question to see an answer and its citations.</Empty>}
  </section>;
}

export function Configurator({ onOpen }: { onOpen: OpenSource }) {
  const [doc, setDoc] = useState<Doc>();
  const [error, setError] = useState('');
  const [scs, setScs] = useState(2);
  const [type, setType] = useState(1);
  useEffect(() => {
    const controller = new AbortController();
    json<Doc[]>('docs?table=7.3.5.1.1-1', undefined, controller.signal).then(docs => {
      const table = docs.find(item => tableName(item) === 'Table 7.3.5.1.1-1' && /\b38\.811\b/.test(item.title));
      if (table) setDoc(table);
      else setError('TR 38.811 Table 7.3.5.1.1-1 is missing from the corpus.');
    }, (error: Error) => { if (!controller.signal.aborted) setError(error.message); });
    return () => controller.abort();
  }, []);
  const rows = doc ? tableRows(doc.table) : [];
  const values = rows.flatMap((row, index) => /^\d+$/.test(row[0] ?? '') ? [{ label: row[0], index }] : []);
  const config = rows.find(row => row[0] === 'SCS (kHz)')?.slice(1) ?? [];
  const value = rows[scs]?.[type];
  const mark = doc ? { doc_id: doc.id, row: scs, col: type } : undefined;

  if (error) return <ErrorNotice message={error} />;
  if (!doc) return <Loading>Loading TR 38.811…</Loading>;
  return <div className="config-grid">
    <section className="panel config-controls">
      <div className="pane-title"><span className="pane-icon"><Flask size={19} /></span><h2>Radio configuration</h2></div>
      <div className="controls-body">
        <fieldset>
          <legend>Subcarrier spacing</legend>
          <div className="segment-row scs-row">
            {values.map(item => <button key={item.index} className={scs === item.index ? 'active' : ''} aria-pressed={scs === item.index} onClick={() => setScs(item.index)}>{item.label}<small>kHz</small></button>)}
          </div>
        </fieldset>
        <fieldset>
          <legend>DMRS configuration</legend>
          <div className="segment-row">
            {config.map((label, index) => <button key={label} className={type === index + 1 ? 'active' : ''} aria-pressed={type === index + 1} onClick={() => setType(index + 1)}>{label}</button>)}
          </div>
        </fieldset>
        <div className="measurement" aria-live="polite">
          <span><Lightning size={18} /> Minimum coherence bandwidth</span>
          <strong>{value ?? '—'} <small>kHz</small></strong>
          <p>PDSCH at {rows[scs]?.[0]} kHz SCS · {config[type - 1]}</p>
        </div>
      </div>
    </section>
    <section className="panel">
      <div className="pane-title"><span className="pane-icon"><Table size={19} /></span><h2>Source table</h2></div>
      <div className="evidence-body">
        <div className="source-eyebrow"><span className="source-badge">1</span>{docName(doc)}</div>
        <h3>{doc.text}</h3>
        <p className="source-section">{doc.section.split(' | ').at(-1)}</p>
        <SourceTable doc={doc} highlight={mark} />
        <div className="table-legend"><span /> Selected cell</div>
        <button className="secondary-button full" onClick={() => onOpen(doc, mark)}><ArrowUpRight size={16} /> Open source</button>
      </div>
    </section>
  </div>;
}

export function Comparison({ results, pending, error, onOpen }: {
  results: Result[];
  pending: boolean;
  error: string;
  onOpen: OpenSource;
}) {
  if (pending) return <section className="panel"><Loading>Running the same question across retrieval arms…</Loading></section>;
  if (error) return <ErrorNotice message={error} />;
  if (!results.length) return <section className="panel compare-empty"><Empty>Run a comparison to inspect answers, citations and latency across retrieval arms.</Empty></section>;
  const orderedResults = benchmarkOrder.flatMap(arm => results.filter(result => result.arm === arm));
  return <div className="comparison-grid">{orderedResults.map(result => (
    <section className={`panel compare-card ${result.arm === 'graph' ? 'spectra-arm' : ''}`} key={result.arm}>
      <div className="pane-title"><span className="pane-icon">{result.arm === 'graph' ? <GitBranch size={19} /> : <Database size={19} />}</span><h2>{armNames[result.arm]}</h2><Mode value={result.mode} /></div>
      <div className="compare-body">
        {result.status !== 'ok' && <Pill tone={result.status === 'error' ? 'red' : 'neutral'}>{result.status === 'error' ? 'Run failed' : 'Abstained'}</Pill>}
        <AnswerText answer={result.answer} onCite={index => {
          const doc = result.evidence[index];
          if (doc) onOpen(doc, result.highlight);
        }} />
        {result.citations.map(index => {
          const doc = result.evidence[index];
          return doc && <SourceCard key={index} doc={doc} index={index} onClick={() => onOpen(doc, result.highlight)} />;
        })}
        {!!result.path.length && <details><summary>Graph path</summary><Trace path={result.path} /></details>}
      </div>
      <div className="answer-meta"><span><Clock size={15} /> {milliseconds(result.latency_ms)}</span><span>{dollars(result.usd)}</span>{result.model && <span>{result.model}</span>}</div>
    </section>
  ))}</div>;
}

const benchmarkOrder: Arm[] = ['graph', 'graph_off', 'hybrid', 'vector'];
const rate = (value: number) => `${(100 * value).toFixed(1)}%`;

export function Benchmark({ onQuestion }: { onQuestion: (question: string) => void }) {
  const [metrics, setMetrics] = useState<Metrics>();
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    json<Metrics>('metrics', undefined, controller.signal).then(setMetrics, (error: Error) => {
      if (!controller.signal.aborted) setError(error.message);
    });
    return () => controller.abort();
  }, []);

  if (error) return <ErrorNotice message={error} />;
  if (!metrics) return <Loading>Loading recorded benchmark results…</Loading>;
  if (!metrics.n || !Object.keys(metrics.arms ?? {}).length) return <section className="panel"><Empty>No benchmark run has been recorded.</Empty></section>;

  const arms = benchmarkOrder.filter(arm => metrics.arms[arm]);
  const cases = metrics.cases?.filter(item => item.question.toLowerCase().includes(query.trim().toLowerCase())) ?? [];
  return <>
    <section className="panel benchmark-panel">
      <div className="pane-title"><span className="pane-icon"><ChartBar size={19} /></span><h2>Retrieval arm results</h2><Pill tone="blue">{metrics.n} questions · {metrics.split}</Pill></div>
      <div className="benchmark-note">{metrics.valid_gold !== undefined && <>Top 1 and Top 5 measure source retrieval on {metrics.retrieval?.n ?? metrics.n} questions. Answer accuracy uses {metrics.valid_gold} labeled questions. Latency and cost cover {metrics.n} generated responses per method. </>}{metrics.model} · Estimated API cost at list price.</div>
      <div className="table-scroll benchmark-table" tabIndex={0} aria-label="Benchmark results">
        <table>
          <thead><tr><th scope="col">Arm</th><th scope="col">Accuracy</th><th scope="col">Top 1</th><th scope="col">Top 5</th><th scope="col">Mean latency</th><th scope="col">p95 latency</th><th scope="col">Mean cost</th></tr></thead>
          <tbody>{arms.map(arm => {
            const row = metrics.arms[arm]!;
            return <tr key={arm} className={arm === 'graph' ? 'benchmark-main' : ''}>
              <th scope="row">{armNames[arm]}</th>
              <td>{rate(row.accuracy)}</td><td>{rate(metrics.retrieval?.arms[arm]?.recall1 ?? row.recall1)}</td><td>{rate(metrics.retrieval?.arms[arm]?.recall5 ?? row.recall5)}</td>
              <td>{milliseconds(row.mean_ms)}</td><td>{milliseconds(row.p95_ms)}</td><td>{dollars(row.mean_usd)}</td>
            </tr>;
          })}</tbody>
        </table>
      </div>
    </section>
    {!!metrics.cases?.length && <section className="panel benchmark-cases">
      <div className="pane-title"><span className="pane-icon"><ListMagnifyingGlass size={19} /></span><h2>Scored cases</h2><span className="count-label">{metrics.cases.length} cases</span></div>
      <div className="cases-body">
        <label className="filter-field"><ListMagnifyingGlass size={17} /><input placeholder="Filter questions" value={query} onChange={event => setQuery(event.target.value)} /></label>
        {!cases.length && <Empty>No questions match this filter.</Empty>}
        {cases.map((item, index) => <details key={`${item.question}-${index}`} className="case-row">
          <summary>{item.question}</summary>
          <dl><dt>Gold answer</dt><dd>{item.gold}</dd>{arms.map(arm => <div key={arm}><dt>{armNames[arm]}</dt><dd>{item.answers[arm] ?? '—'}</dd></div>)}</dl>
          <button className="text-button" onClick={() => onQuestion(item.question)}>Compare this question <ArrowRight size={15} /></button>
        </details>)}
      </div>
    </section>}
  </>;
}

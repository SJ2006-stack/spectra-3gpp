import { useEffect, useState } from 'react';
import { ArrowRight, TreeStructure } from '@phosphor-icons/react';
import { json, recorded } from './api';
import { Loading } from './evidence';

type Recovery = { id: string; question: string; before: number | null; after: number; source: string; route: string[]; same: boolean };
type Trace = { rank: number | null; cited: boolean; answer: string; path: string[] };
type Case = {
  id: string; question: string; gold: string; source: string; table: string;
  model: string; trace_sha256: string; explanation: string; kind: 'win' | 'loss' | 'disputed';
  graph: Trace; control: Trace; vector: Trace;
};
const outcomes = { win: 'Graph win', loss: 'Graph loss', disputed: 'Disputed' };
const methods = { graph: 'Graph', control: 'Matched control', vector: 'Vector' };

function requestedCase() {
  return new URLSearchParams(window.location.search).get('case');
}

function caseUrl(id: string) {
  const url = new URL(window.location.href);
  url.searchParams.set('case', id);
  url.hash = 'proof';
  return url;
}

export function Proof({ pending, rerun }: { pending: boolean; rerun: (value: string) => void }) {
  const [recoveries, setRecoveries] = useState<Recovery[]>([]);
  const [cases, setCases] = useState<Case[]>();
  const [caseId, setCaseId] = useState(requestedCase);
  const [copyStatus, setCopyStatus] = useState<{ id: string; copied: boolean }>();
  const [attempt, retry] = useState(0);
  useEffect(() => {
    function syncCase() {
      setCaseId(requestedCase());
      setCopyStatus(undefined);
    }
    window.addEventListener('popstate', syncCase);
    window.addEventListener('hashchange', syncCase);
    return () => {
      window.removeEventListener('popstate', syncCase);
      window.removeEventListener('hashchange', syncCase);
    };
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    json<{ cases: Case[]; recovered: Recovery[] }>('proof', undefined, controller.signal).then(data => {
      if (!controller.signal.aborted) { setCases(data.cases); setRecoveries(data.recovered ?? []); }
    }, () => {
      if (!controller.signal.aborted) setCases([]);
    });
    return () => controller.abort();
  }, [attempt]);

  if (!cases) return <section className="panel"><Loading>Loading recorded cases…</Loading></section>;
  const item = cases.find(entry => entry.id === caseId) ?? cases[0];
  if (!item) return <section className="panel proof-block" role="alert">
    Recorded cases unavailable. <button className="secondary-button" onClick={() => {
      setCases(undefined);
      retry(attempt + 1);
    }}>Retry</button>
  </section>;
  const activeId = item.id;

  function select(id: string) {
    const url = caseUrl(id);
    if (url.href !== window.location.href) {
      // File-based offline copies may reject query changes via the History API.
      try {
        window.history.pushState(null, '', url);
      } catch {
        window.location.assign(url);
        return;
      }
    }
    setCaseId(id);
    setCopyStatus(undefined);
  }

  async function copyLink() {
    const url = caseUrl(activeId).href;
    try {
      await navigator.clipboard.writeText(url);
      setCopyStatus({ id: activeId, copied: true });
    } catch {
      setCopyStatus({ id: activeId, copied: false });
    }
  }

  return <div className="proof">
    <details className="panel proof-block recovery-list">
      <summary>Full retrieval test · 19 sources recovered, 0 lost across 523 questions</summary>
      <p>Only the first three passages reach the reader. The matched control found 395 reference passages there. Graph ranking retained all 395 and added 19. These are source gains, not answer scores.</p>
      <p><strong>What do table cells add?</strong> Keeping the rest of the graph active, we found 400 sources without cell lookup and 414 with it. Cells rescued 15 and lost one. The S-band and Ka-band satellite antenna source fell from rank 2 to 5.</p>
      <p>All 19 rankings were replayed against HydraDB. The paths show why a passage was considered. A linked cell can differ from the answer.</p>
      {recoveries.map(r => <details key={r.id}>
        <summary><b>{r.before ?? 'Below 5'} → {r.after}</b> {r.question}</summary>
        <p>{r.source} · {r.same ? 'Top five reproduced' : 'Replay differs'}</p>
        <div className="proof-path">{r.route.map((step,i) => <span key={i}>{i>0 && '→ '}{step}</span>)}</div>
      </details>)}
    </details>
    <div className="proof-row proof-cases" role="group" aria-label="Benchmark cases">
      {cases.map((entry, i) => <button key={entry.id} title={entry.question}
        className="secondary-button" aria-pressed={entry.id === activeId} onClick={() => select(entry.id)}>
        {String(i + 1).padStart(2, '0')} · {outcomes[entry.kind]}
      </button>)}
    </div>
    <section className="panel proof-block" aria-live="polite">
      <div className="proof-row">
        <strong>Recorded benchmark · V2 · {item.model}</strong>
        <button type="button" className="secondary-button" onClick={() => void copyLink()}>Copy case link</button>
        {!recorded && <button className="primary-button" disabled={pending} onClick={() => rerun(item.question)}>
          {pending ? 'Comparison running…' : 'Rerun comparison'} <ArrowRight size={16} />
        </button>}
      </div>
      <div role="status">{copyStatus?.id === activeId && (copyStatus.copied ? 'Case link copied.' : 'Copy the case link below.')}</div>
      {copyStatus?.id === activeId && !copyStatus.copied &&
        <input className="proof-share-url" aria-label="Case link" readOnly value={caseUrl(activeId).href}
          onFocus={event => event.currentTarget.select()} />}
      <h2>{item.question}</h2>
      {caseId && caseId !== activeId && <p>Case unavailable. Showing the first recorded case.</p>}
      <dl className="proof-provenance">
        <dt>Question ID</dt><dd><code>{item.id}</code></dd>
        <dt>answers.jsonl SHA-256</dt><dd><code>{item.trace_sha256}</code></dd>
      </dl>
      <p><b>Benchmark reference</b> · {item.gold}</p>
      <div className="proof-methods">
        {(Object.keys(methods) as (keyof typeof methods)[]).map(key => <article key={key}>
          <strong>{key === 'graph' && <TreeStructure size={18} />} {methods[key]}</strong>
          <p>{item[key].answer || 'No answer recorded'}</p>
          <p>Reference source · {item[key].rank ? 'rank ' + item[key].rank : 'outside top 5'} · {item[key].cited ? 'cited' : 'uncited'}</p>
          <b>Retrieval path</b>
          <div className="proof-path">
            {item[key].path.map((step, i) => <span key={i}>{i > 0 && '→ '}{step}</span>)}
            {!item[key].path.length && 'No path recorded'}
          </div>
        </article>)}
      </div>
      <p><b>{outcomes[item.kind]}</b> · {item.explanation}</p>
    </section>
    <section className="panel proof-block" key={item.id}>
      <strong>Source table · {item.source}</strong>
      <pre tabIndex={0} aria-label="Raw source table">{item.table}</pre>
    </section>
  </div>;
}

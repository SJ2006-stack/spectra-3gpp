import { useEffect, useState } from 'react';
import { Check, DownloadSimple, Flag, ArrowRight, Printer } from '@phosphor-icons/react';
import { json } from './api';
import './review.css';

type Item = {
  id: string; parameter: string; scenario: string; proposed: string; observed: string;
  source: string; quote: string; path: string[]; status: 'match' | 'conflict' | 'ambiguous';
};
type Entry = {
  decision: 'Pending' | 'Approved' | 'Flagged';
  proposedKHz?: string;
  notes: string;
  updatedAt: string | null;
};
const blank: Entry = { decision: 'Pending', notes: '', updatedAt: null };
const labels = { invalid: 'Enter kHz', match: 'Match', conflict: 'Conflict', ambiguous: 'Ambiguous' };
// Bind decisions to the exact evidence shown, including the proposed setting.
const key = (item: Item) => 'spectra.review.v1.' + JSON.stringify(item);

function compare(item: Item, entry: Entry) {
  const value = entry.proposedKHz ?? String(item.proposed).replace(/\s*kHz$/i, '');
  const valid = Number.isFinite(Number(value)) && Number(value) > 0;
  const status: keyof typeof labels = !valid ? 'invalid' : item.status === 'ambiguous' ? 'ambiguous'
    : Number(value) === parseFloat(item.observed) ? 'match' : 'conflict';
  return { value, valid, status };
}

export function Review() {
  const [items, setItems] = useState<Item[]>();
  const [attempt, retry] = useState(0);
  const [index, select] = useState(0);
  const [entries, setEntries] = useState<Entry[]>([]);
  const [warning, warn] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    json<{ items: Item[] }>('review', undefined, controller.signal).then(({ items }) => {
      if (controller.signal.aborted) return;
      setEntries(items.map(item => {
        try {
          const value = JSON.parse(localStorage.getItem(key(item)) || 'null');
          if (!value) return blank;
          if (['Pending', 'Approved', 'Flagged'].includes(value.decision) &&
              typeof value.notes === 'string') return value;
        } catch { /* Keep the desk usable when browser storage is disabled. */ }
        warn(true);
        return blank;
      }));
      setItems(items);
    }).catch(() => { if (!controller.signal.aborted) setItems([]); });
    return () => controller.abort();
  }, [attempt]);

  if (!items) return <p role="status">Loading recorded assumptions…</p>;
  if (!items.length) return <div className="rv" role="alert">No review data available. <button
    onClick={() => { setItems(undefined); retry(attempt + 1); }}>Retry</button></div>;

  const item = items[index];
  const entry = entries[index];
  const comparison = compare(item, entry);
  const pending = entries.filter(e => e.decision === 'Pending').length;
  const next = entries.findIndex((e, i) => i > index && e.decision === 'Pending');
  const other = next >= 0 ? next : entries.findIndex((e, i) => i !== index && e.decision === 'Pending');

  function update(change: Partial<Entry>) {
    const value = { ...entry, ...change, updatedAt: new Date().toISOString() };
    setEntries(entries.map((e, i) => i === index ? value : e));
    try { localStorage.setItem(key(item), JSON.stringify(value)); }
    catch { warn(true); }
  }

  function download() {
    const report = {
      schema: 'spectra.review.v1', dataset: 'Recorded 3GPP simulation sample',
      exportedAt: new Date().toISOString(), pending,
      allApproved: entries.every((e,i) => e.decision === 'Approved' && compare(items![i],e).status === 'match'),
      items: items!.map((e, i) => ({ ...e, recordedProposed: e.proposed, recordedStatus: e.status,
        proposed: compare(e, entries[i]).value + ' kHz', status: compare(e, entries[i]).status, review: entries[i] })),
    };
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }));
    link.download = 'spectra-sample-review.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }

  return <>
    <section className="rv" aria-label="Simulation assumption review">
      <div className="rv-line rv-toolbar">
        <div><strong>Recorded sample · 3GPP simulation · Local review</strong>
          <p role="status"><progress aria-label="Review progress" max={items.length} value={items.length - pending} />{items.length - pending} of {items.length} reviewed · {entries.filter(e => e.decision === 'Flagged').length} flagged</p>
        </div>
        <div className="rv-actions">
          <button onClick={download}><DownloadSimple /> Export review JSON</button>
          <button onClick={() => window.print()}><Printer /> Print / Save PDF</button>
        </div>
      </div>
      {warning && <p role="alert">Browser storage unavailable or incomplete. Export before leaving.</p>}
      <div className="rv-grid">
        <div className="rv-list" aria-label="Assumptions" role="group">
          {items.map((row, i) => <button key={row.id} aria-pressed={index === i} onClick={() => select(i)}>
            <span className="rv-id">{row.id}</span>
            <strong>{row.scenario}</strong>
            <span className="rv-line"><b data-status={compare(row, entries[i]).status}>{labels[compare(row, entries[i]).status]}</b>{entries[i].decision}</span>
          </button>)}
        </div>
        <article>
          <div className="rv-line">
            <h2>{item.parameter}</h2><b data-status={comparison.status}>{labels[comparison.status]}</b>
          </div>
          <p className="rv-scenario">{item.id} · {item.scenario}</p>
          <div className="rv-pair" data-result={comparison.status}>
            <div><label>Proposed setting (kHz)
              <input type="number" step="any" min="0" required value={comparison.value}
                aria-invalid={!comparison.valid} onChange={e => update({
                  proposedKHz: e.target.value, decision: 'Pending',
                })} />
            </label>
            {!comparison.valid && <span role="alert">Enter a positive number.</span>}
            </div>
            <div>Recorded evidence<strong>{item.observed}</strong></div>
          </div>
          {comparison.status === 'ambiguous' && <p>Flag this assumption and request the configuration type before approval.</p>}
          {comparison.status === 'conflict' && <p>Correct the proposed input or flag the discrepancy for review.</p>}
          <SourceExcerpt item={item} />
          <details className="rv-trace">
            <summary>Graph path</summary>
          <div className="rv-path">{item.path.map((part, i) => <span key={i}>
            {i > 0 && <ArrowRight aria-hidden="true" />} {part}
          </span>)}</div>
          </details>
          <label>Reviewer notes
            <textarea rows={3} value={entry.notes} onChange={e => update({ notes: e.target.value })}
              placeholder="Record a justification or describe what needs checking." />
          </label>
          <div className="rv-line rv-decisions">
            <div className="rv-actions">
              <button disabled={comparison.status !== 'match'} className="rv-approve" aria-pressed={entry.decision === 'Approved'} onClick={() => update({ decision: 'Approved' })}><Check /> Approve</button>
              <button className="rv-flag" disabled={!comparison.valid} aria-pressed={entry.decision === 'Flagged'} onClick={() => update({ decision: 'Flagged' })}><Flag /> Flag</button>
              {entry.decision !== 'Pending' && <button onClick={() => update({ decision: 'Pending' })}>Reopen</button>}
            </div>
            {other >= 0 && <button className="rv-next" onClick={() => select(other)}>Next pending <ArrowRight /></button>}
          </div>
          <p role="status">{entry.decision}{!warning && ' · Settings, notes and decisions save in this browser only.'}</p>
        </article>
      </div>
    </section>
    <section className="rv-report" aria-label="Engineering review report">
      <header>
        <p className="rv-report-brand">SPECTRA · Recorded sample</p>
        <h1>Simulation assumption review</h1>
        <p>{items.length} assumptions · {entries.filter(e => e.decision === 'Approved').length} approved · {entries.filter(e => e.decision === 'Flagged').length} flagged · {pending} pending</p>
        <p>This report captures locally reviewed simulation inputs against bundled 3GPP evidence from a recorded graph lookup. The sample covers one reference table. Confirm the applicable release and configuration against the authoritative specification before using these settings in an engineering sign-off.</p>
        {warning && <p>Browser storage was unavailable or incomplete. This report reflects the entries currently shown in the Review desk.</p>}
      </header>
      {items.map((row, i) => {
        const review = entries[i];
        const { value, valid, status } = compare(row, review);
        const [document, release, table] = row.source.split(' · ');
        const column = row.path[6]?.split(' / ').at(-1) ?? 'Configuration types 1 and 2';
        const reference = row.status === 'ambiguous'
          ? row.path.slice(3).map(option => option.replace(' → ', ' = ')).join(' · ')
          : row.observed;
        const conditions = [
          status === 'invalid' && 'Enter a positive proposed setting in kHz.',
          row.status === 'ambiguous' && 'Confirm the configuration type to select the reference column.',
          status === 'conflict' && 'Resolve the discrepancy between the proposed setting and the reference value.',
          review.decision === 'Pending' && 'A reviewer decision is pending.',
          review.decision === 'Flagged' && 'A reviewer flagged this assumption for follow-up.',
        ].filter(Boolean).join(' ');

        return <section className="rv-report-item" key={row.id}>
          <h2>{row.id} · {row.parameter}</h2>
          <p>{row.scenario}</p>
          <dl>
            <div><dt>Proposed setting</dt><dd>{value ? `${value} kHz` : 'Missing'}{value && !valid && ' (invalid)'}</dd></div>
            <div><dt>Recorded reference</dt><dd>{reference || row.observed}</dd></div>
            <div><dt>Comparison</dt><dd>{valid ? labels[status] : 'Invalid proposed setting'}</dd></div>
            <div><dt>Reviewer decision</dt><dd>{review.decision}</dd></div>
            <div><dt>Specification</dt><dd>{document} · {release}</dd></div>
            <div><dt>Table</dt><dd>{table?.replace(/^Table /, '') ?? 'Unavailable'}</dd></div>
            <div><dt>Row</dt><dd>{row.path[2]?.replace(/khz/i, 'kHz')} SCS</dd></div>
            <div><dt>Column</dt><dd>{column}</dd></div>
          </dl>
          <h3>Recorded table excerpt</h3>
          <blockquote>{row.quote}</blockquote>
          <h3>Unresolved conditions</h3>
          <p>{conditions || 'None recorded.'}</p>
          <h3>Reviewer notes</h3>
          <p className="rv-report-notes">{review.notes.trim() || 'None recorded.'}</p>
        </section>;
      })}
    </section>
  </>;
}

function SourceExcerpt({ item }: { item: Item }) {
  const lines = item.quote.trim().split('\n');
  const [headers, values] = lines.slice(0, 2).map(line => line.split('|').map(part => part.trim()));
  const column = item.path[6]?.split(' / ').at(-1);
  const canTabulate = lines.length === 3 && headers.length > 1 && headers.length === values?.length;
  return <figure>
    <figcaption>{item.source}</figcaption>
    {canTabulate ? <table>
      <caption>{lines[2]}</caption>
      <thead><tr>{headers.map((label, i) =>
        <th key={i} scope="col" data-selected={label === column}>{label}</th>)}</tr></thead>
      <tbody><tr>{values.map((value, i) => i === 0
        ? <th key={i} scope="row">{value}</th>
        : <td key={i} data-selected={headers[i] === column}>{value}</td>)}</tr></tbody>
    </table> : <blockquote>{item.quote}</blockquote>}
  </figure>;
}

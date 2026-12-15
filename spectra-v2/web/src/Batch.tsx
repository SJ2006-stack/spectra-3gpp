import { useEffect, useRef, useState } from 'react';
import { ArrowRight, DownloadSimple, Plus, Trash, UploadSimple } from '@phosphor-icons/react';
import { json, recorded } from './api';
import {
  BATCH_MAX_BYTES, BATCH_MAX_ROWS, exportBatchCsv, parseBatchCsv, scoreBatchRow,
  type BatchRow, type VerifiedCell,
} from './batchLogic';
import './batch.css';

type Evidence = {
  source: string;
  mode: 'live' | 'recorded' | 'projected';
  headers: string[][];
  rows: string[][];
  cells: VerifiedCell[];
};

const fields = [
  ['id', 'Assumption ID'],
  ['release', 'Release'],
  ['scs_khz', 'SCS (kHz)'],
  ['configuration', 'Configuration type'],
  ['bandwidth_khz', 'Proposed bandwidth (kHz)'],
] as const;

const samples: BatchRow[] = [
  { id: 'A01', release: '15', scs_khz: '60', configuration: '2', bandwidth_khz: '120' },
  { id: 'A02', release: '15', scs_khz: '30', configuration: '1', bandwidth_khz: '60' },
  { id: 'A03', release: '15', scs_khz: '60', configuration: '', bandwidth_khz: '120' },
];
const labels = { supported: 'Supported', contradicted: 'Contradicted', unresolved: 'Unresolved' };

export function Batch() {
  const [source, setSource] = useState<Evidence>();
  const [error, setError] = useState('');
  const [importMessage, setImportMessage] = useState('');
  const [importError, setImportError] = useState('');
  const [attempt, retry] = useState(0);
  const [rows, setRows] = useState<BatchRow[]>([]);
  const importVersion = useRef(0);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    json<Evidence>('batch', undefined, controller.signal).then(data => {
      if (!controller.signal.aborted) setSource(data);
    }).catch(() => {
      if (!controller.signal.aborted) setError(
        recorded ? 'This saved copy does not include batch audit evidence.' : 'Batch audit evidence could not be loaded.',
      );
    });
    return () => controller.abort();
  }, [attempt]);

  if (error) return <section className="batch-audit panel">
    <p role="alert">{error}</p>
    {!recorded && <button type="button" onClick={() => { setError(''); retry(attempt + 1); }}>Retry</button>}
  </section>;
  if (!source) return <p role="status">Loading reference table…</p>;

  const { cells, source: citation, mode } = source;
  const results = rows.map(row => scoreBatchRow(row, cells));
  const outcomes = Object.entries(labels).map(([status, label]) =>
    `${results.filter(result => result.status === status).length} ${label.toLowerCase()}`,
  );

  async function importFile(file: File) {
    const version = ++importVersion.current;
    setImportError('');
    setImportMessage('');
    try {
      if (file.size > BATCH_MAX_BYTES) throw new Error(`Choose a CSV smaller than ${BATCH_MAX_BYTES.toLocaleString()} bytes.`);
      const imported = parseBatchCsv(await file.text());
      if (version !== importVersion.current) return;
      setRows(imported);
      setImportMessage(`Imported ${imported.length} assumptions from ${file.name}.`);
    } catch (cause) {
      if (version !== importVersion.current) return;
      setImportError(cause instanceof Error ? cause.message : 'The CSV could not be imported.');
    }
  }

  function download() {
    const link = window.document.createElement('a');
    link.href = URL.createObjectURL(new Blob([exportBatchCsv(rows, cells, citation)], { type: 'text/csv;charset=utf-8' }));
    link.download = 'spectra-batch-audit.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }

  function loadSamples() {
    importVersion.current++;
    setRows(samples);
    setImportError('');
    setImportMessage('Loaded three sample assumptions.');
  }

  return <section className="batch-audit panel" aria-label="Batch assumption audit">
    <div className="batch-toolbar">
      <div>
        <h2>Audit coherence bandwidth</h2>
        <p>{citation} · SCS 15, 30, 60 and 120 kHz · Configuration types 1 and 2</p>
      </div>
      <div className="batch-actions">
        <button type="button" onClick={loadSamples}>Load sample rows</button>
        <button type="button" onClick={() => fileInput.current?.click()}><UploadSimple /> Import CSV</button>
        <button type="button" disabled={!rows.length} onClick={download}><DownloadSimple /> Export audit CSV</button>
        <input ref={fileInput} className="batch-file" type="file" accept=".csv,text/csv" aria-label="Import assumptions CSV"
          onChange={event => {
            const file = event.target.files?.[0];
            event.target.value = '';
            if (file) void importFile(file);
          }} />
      </div>
    </div>
    <p>Importing a CSV or loading samples replaces the current rows. Files stay in this browser. {mode === 'projected' ? 'Evidence from a verified HydraDB snapshot.' : mode === 'live' ? 'Evidence from a verified HydraDB lookup.' : 'Evidence from a recorded HydraDB lookup.'}</p>
    <details>
      <summary>CSV format</summary>
      <p><code>id,release,scs_khz,configuration,bandwidth_khz</code></p>
      <p>Use numeric values in kHz, for example <code>A01,15,60,2,120</code>. Up to {BATCH_MAX_ROWS} assumptions.</p>
    </details>
    {importError && <p role="alert">{importError}</p>}
    {importMessage && <p role="status">{importMessage}</p>}
    <p className="batch-summary">{outcomes.join(' · ')}</p>
    <div className="batch-rows">
      {rows.map((row, index) => {
        const result = results[index];
        const { status, cell, reason } = result;
        const candidates = result.status === 'unresolved' ? result.candidates : undefined;
        return <div className="batch-row" role="group" aria-label={`Assumption ${index + 1}`} key={index}>
          <strong className="batch-number">{index + 1}</strong>
          {fields.map(([field, label]) => <label key={field}>{label}
            <input value={row[field]} inputMode={field.endsWith('_khz') ? 'decimal' : undefined} onChange={event => {
              const value = event.target.value;
              setRows(current => current.map((entry, i) => i === index ? { ...entry, [field]: value } : entry));
            }} />
          </label>)}
          <div className="batch-result">
            <span className="batch-status" data-status={status}>{labels[status]}</span>
            {cell && <p>{cell.value} kHz reference</p>}
          </div>
          <button type="button" className="batch-remove" aria-label={`Remove assumption ${index + 1}`}
            onClick={() => setRows(current => current.filter((_, i) => i !== index))}><Trash /></button>
          <div className="batch-evidence">
            {cell ? <details>
              <summary>Inspect reference</summary>
              <p>{reason}</p>
              <p>{citation} · {cell.scs} kHz SCS · Configuration type {cell.kind}</p>
              <div className="batch-path" aria-label="Graph path">{cell.path.map((step, i) => <span key={i}>
                {i > 0 && <ArrowRight size={12} aria-hidden="true" />} {step}
              </span>)}</div>
              <div className="batch-excerpt"><table aria-label="Reference table excerpt">
                <thead>{source.headers.map((header, i) => <tr key={i}>{header.map((value, j) =>
                  <th key={j}>{value}</th>,
                )}</tr>)}</thead>
                <tbody>{source.rows.filter(values => Number(values[0]) === cell.scs).map((values, i) =>
                  <tr key={i}>{values.map((value, j) => <td key={j} data-selected={j === cell.col}>{value}</td>)}</tr>,
                )}</tbody>
              </table></div>
            </details> : <><p>{reason}</p>{candidates && <details>
              <summary>Compare candidate cells</summary>
              <p>{citation} · {candidates[0].scs} kHz SCS</p>
              {candidates.map(c => <div key={c.col} className="batch-path">
                <strong>Type {c.kind} · {c.value} kHz</strong>
                <span>{c.path.join(' → ')}</span>
              </div>)}
            </details>}</>}
          </div>
        </div>;
      })}
    </div>
    <div className="batch-actions">
      <button type="button" disabled={rows.length >= BATCH_MAX_ROWS} onClick={() => setRows(current => [
        ...current, { id: '', release: '15', scs_khz: '', configuration: '', bandwidth_khz: '' },
      ])}><Plus /> Add assumption</button>
    </div>
  </section>;
}

import { useEffect, useRef, useState } from 'react';
import {
  ArrowDown, ArrowUpRight, Check, CircleNotch, ClipboardText, Code, FileText,
  GitBranch, MagnifyingGlass, Table, X,
} from '@phosphor-icons/react';
import type { ReactNode } from 'react';
import { docName, tableName, tableRows } from './api';
import type { Doc, Highlight, Result } from './api';

export function Pill({ children, tone = 'neutral' }: { children: ReactNode; tone?: string }) {
  return <span className={`pill ${tone}`}>{children}</span>;
}

export function Loading({ children }: { children: ReactNode }) {
  return <div className="empty-state" role="status"><CircleNotch className="spin" size={21} />{children}</div>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty-state"><MagnifyingGlass size={21} />{children}</div>;
}

export function ErrorNotice({ message }: { message: string }) {
  return <div className="error-notice" role="alert">{message}</div>;
}

export function SourceTable({ doc, highlight, isRaw = false }: { doc: Doc; highlight?: Highlight | null; isRaw?: boolean }) {
  const rows = tableRows(doc.table);
  const mark = highlight?.doc_id === doc.id ? highlight : null;
  if (isRaw || !rows.length) return <pre className="raw-table">{doc.table}</pre>;

  const headerCount = rows[0]?.[0] === '' && rows[1]?.[0] ? 2 : 1;
  const width = Math.max(...rows.map(row => row.length));
  function renderRow(row: string[], rowIndex: number) {
    return <tr key={rowIndex} className={rowIndex === mark?.row ? 'selected-row' : undefined}>
      {Array.from({ length: width }, (_, colIndex) => {
        const isHeader = rowIndex < headerCount;
        const Cell = isHeader || colIndex === 0 ? 'th' : 'td';
        const isSelected = rowIndex === mark?.row && colIndex === mark.col;
        return <Cell
          key={colIndex}
          scope={isHeader ? 'col' : colIndex === 0 ? 'row' : undefined}
          className={isSelected ? 'selected-cell' : undefined}
        >{row[colIndex]}{isSelected && <span className="sr-only"> (cited cell)</span>}</Cell>;
      })}
    </tr>;
  }

  return <div className="table-scroll" tabIndex={0} aria-label={tableName(doc) || 'Source table'}>
    <table className="source-table">
      <thead>{rows.slice(0, headerCount).map(renderRow)}</thead>
      <tbody>{rows.slice(headerCount).map((row, index) => renderRow(row, index + headerCount))}</tbody>
    </table>
  </div>;
}

export function SourceCard({ doc, index, onClick }: { doc: Doc; index: number; onClick: () => void }) {
  return <button type="button" className="source-card" onClick={onClick}>
    <span className="source-badge">{index + 1}</span>
    <span><strong>{docName(doc)}</strong><small>{tableName(doc) || doc.section.split(' | ').at(-1) || 'Source excerpt'}</small></span>
    <ArrowUpRight size={15} />
  </button>;
}

export function Trace({ path }: { path: string[] }) {
  const [expanded, setExpanded] = useState(false);
  if (!path.length) return <Empty>No graph path was returned for this answer.</Empty>;

  const hasMore = path.length > 6;
  const steps = hasMore && !expanded ? [...path.slice(0, 3), ...path.slice(-2)] : path;
  return <div className="trace-grid">
    <ol className="trace-list">
      {steps.map((step, index) => <li key={`${index}-${step}`}>
        {hasMore && !expanded && index === 3 && <button className="trace-more" onClick={() => setExpanded(true)}>
          <ArrowDown size={12} /> Show {path.length - steps.length} more steps
        </button>}
        <span className={index === steps.length - 1 ? 'trace-node last' : 'trace-node'}>
          {index === steps.length - 1 ? <Check size={15} weight="bold" /> : <GitBranch size={15} />}
        </span>
        <span>{step}</span>
      </li>)}
    </ol>
    {hasMore && expanded && <button className="text-button" onClick={() => setExpanded(false)}>Show fewer steps</button>}
  </div>;
}

export function EvidencePane({ result, selected, setSelected, onOpen }: {
  result: Result | null;
  selected: number;
  setSelected: (index: number) => void;
  onOpen: (doc: Doc, mark?: Highlight | null) => void;
}) {
  const [tab, setTab] = useState<'source' | 'path'>('source');
  const doc = result?.evidence[selected];
  const ids = result?.citations ?? [];
  return <aside className="evidence-pane panel" aria-label="Evidence inspector">
    <div className="pane-title">
      <span className="pane-icon"><FileText size={19} /></span>
      <h2>Evidence</h2>
      {result && <span className="count-label">{result.evidence.length} sources</span>}
    </div>
    <div className="tab-strip" aria-label="Evidence view">
      <button className={tab === 'source' ? 'active' : ''} aria-pressed={tab === 'source'} onClick={() => setTab('source')}><Table size={16} /> Sources</button>
      <button className={tab === 'path' ? 'active' : ''} aria-pressed={tab === 'path'} onClick={() => setTab('path')}><GitBranch size={16} /> Graph path</button>
    </div>
    {tab === 'path' ? <>
      {result && <p className="trace-caption">{result.mode === 'example' ? 'Source lookup path' : result.graph_path?.length ? 'Graph traversal to evidence' : 'Retrieval path to evidence'}</p>}
      <Trace key={result?.question} path={result?.path ?? []} />
    </> : doc ? (
      <div className="evidence-body">
        <div className="source-eyebrow">
          <span className="source-badge">{selected + 1}</span>
          <span>{docName(doc)}</span>
          {ids.includes(selected) && <Pill tone="teal">Cited</Pill>}
        </div>
        <h3>{doc.text || doc.title}</h3>
        <p className="source-section">{doc.section.split(' | ').at(-1)}</p>
        {doc.table && <SourceTable doc={doc} highlight={result?.highlight} />}
        {result?.highlight?.doc_id === doc.id && <div className="table-legend"><span /> Cited cell</div>}
        <button className="secondary-button full" onClick={() => onOpen(doc, result?.highlight)}><ArrowUpRight size={16} /> Open source</button>
        {!!result && result.evidence.length > 1 && <div className="source-switch">
          {result.evidence.map((item, index) => <button key={item.id} className={selected === index ? 'current' : ''} onClick={() => setSelected(index)} aria-label={`Source ${index + 1}: ${docName(item)}`} aria-pressed={selected === index}>{index + 1}</button>)}
        </div>}
      </div>
    ) : <Empty>Source evidence appears here after an investigation.</Empty>}
  </aside>;
}

export function SourceDialog({ doc, highlight, onClose }: { doc: Doc; highlight?: Highlight | null; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [raw, setRaw] = useState(false);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return <dialog ref={ref} className="source-dialog" onCancel={onClose} onClick={event => {
    if (event.target === event.currentTarget) onClose();
  }} aria-labelledby="source-title">
    <div className="dialog-content">
      <div className="dialog-bar"><span className="mono">{docName(doc)}{doc.release && ` · ${doc.release}`}</span><button className="icon-button" onClick={onClose} aria-label="Close source"><X size={20} /></button></div>
      <h2 id="source-title">{tableName(doc) || doc.title}</h2>
      {tableName(doc) && <p className="source-caption">{doc.text}</p>}
      <p className="source-section">{doc.section}</p>
      {doc.table ? <>
        <div className="dialog-tabs">
          <button className="secondary-button" onClick={() => setRaw(!raw)}><Code size={16} /> {raw ? 'Formatted table' : 'Raw table'}</button>
          <button className="secondary-button" onClick={async () => {
            try {
              await navigator.clipboard.writeText(doc.table);
              setCopied(true);
            } catch {
              setRaw(true);
            }
          }}>{copied ? <Check size={16} /> : <ClipboardText size={16} />} {copied ? 'Copied' : 'Copy table'}</button>
        </div>
        <SourceTable doc={doc} highlight={highlight} isRaw={raw} />
      </> : <p className="excerpt">{doc.text}</p>}
    </div>
  </dialog>;
}

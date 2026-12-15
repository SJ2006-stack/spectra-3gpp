import { useEffect, useState } from 'react';
import {
  ArrowDown, ArrowRight, ArrowUp, ChartBar, CirclesThreePlus, Compass, Database,
  ListMagnifyingGlass, TreeStructure, Flask, GitDiff, Plugs, CellSignalFull,
} from '@phosphor-icons/react';
import type { FormEvent } from 'react';
import { armNames, json, recorded } from './api';
import type { Arm, Doc, Highlight, Result, Status } from './api';
import { EvidencePane, Loading, SourceDialog } from './evidence';
import { AnswerPanel, Benchmark, Comparison, Configurator } from './workspaces';

import { Review } from './Review';
import { Analysis } from './Analysis';
import { Edition } from './Edition';
import { Batch } from './Batch';
import { Proof } from './Proof';

type View = 'analysis' | 'edition' | 'batch' | 'review' | 'proof' | 'investigate' | 'configure' | 'prove-it' | 'benchmark';

const navItems = [
  { id: 'review', label: 'Review', icon: CellSignalFull },
  { id: 'edition', label: 'Version check', icon: GitDiff },
  { id: 'analysis', label: 'Analysis', icon: ChartBar },
  { id: 'batch', label: 'Audit CSV', icon: Database },
  { id: 'proof', label: 'Proof', icon: TreeStructure },
  { id: 'investigate', label: 'Investigate', icon: Compass },
  { id: 'configure', label: 'Configurator', icon: Flask },
  { id: 'prove-it', label: 'Compare', icon: GitDiff },
  { id: 'benchmark', label: 'Benchmark', icon: ChartBar },
] as const;

const available = navItems.filter(item => !recorded || !['investigate','prove-it'].includes(item.id));
const headings: Record<View, { title: string; description: string }> = {
  review: { title: 'Review simulation inputs', description: 'Check each proposed value against the source. Resolve or flag exceptions before sign-off.' },
  edition: { title: 'Version check', description: 'Verify a simulation input against a specific edition of the standard.' },
  analysis: { title: 'Evidence and analysis', description: 'Explore two completed runs and check how a simulator update changed the evidence.' },
  batch: { title: 'Audit simulation inputs', description: 'Check a sheet against 3GPP table cells. Your data stays in this browser.' },
  proof: { title: 'Proof', description: 'Explore recorded benchmark cases and check each answer against the source table.' },
  investigate: { title: 'Investigate a standard', description: 'Ask a 3GPP question and trace the answer back to the source.' },
  configure: { title: 'Configuration playground', description: 'Find the minimum PDSCH coherence bandwidth for an NTN radio configuration.' },
  'prove-it': { title: 'Compare', description: 'Run one question across retrieval arms and inspect the evidence behind each answer.' },
  benchmark: { title: 'Benchmark results', description: 'Inspect recorded retrieval accuracy, answer accuracy, latency and cost.' },
};

function getView(): View {
  const hash = window.location.hash.slice(1);
  if (!hash && new URLSearchParams(window.location.search).has('case')) return 'proof';
  return available.find(item => item.id === hash)?.id ?? 'review';
}

function Sidebar({ view, status }: { view: View; status: Status | null | undefined }) {
  return <aside className="sidebar">
    <a href="#review" className="brand" aria-label="SPECTRA investigate">
      <span className="brand-mark" aria-hidden="true"><CellSignalFull size={26} weight="bold" /></span>
      <span><strong>SPECTRA</strong><small>Standards workbench</small></span>
    </a>
    <div className="sidebar-main">
      <span className="nav-label">Workspace</span>
      <nav aria-label="Workspace">{available.map(({ id, label, icon: Icon }) => (
        <a href={`#${id}`} key={id} aria-current={view === id ? 'page' : undefined} className={view === id ? 'active' : undefined}>
          <Icon size={19} weight={view === id ? 'duotone' : 'regular'} /><span>{label}</span>
          {view === id && <span className="nav-indicator" />}
        </a>
      ))}
        <a href="./explorer.html"><ListMagnifyingGlass size={19} /><span>523 questions</span></a>
        <a href={recorded ? "./ambiguity.html" : "/ambiguity.html"}><GitDiff size={19} /><span>Ambiguity audit</span></a>
        <a href={recorded ? "./pilot.html" : "/pilot.html"}><ArrowRight size={19} /><span>Pilot</span></a>
      </nav>
    </div>
    <div className="sidebar-foot">
      <div className="corpus-summary"><Database size={18} /><div><strong>Telco-DPR</strong><small>3GPP standards corpus</small></div></div>
      {status && <div className="corpus-totals"><span><strong>{status.articles.toLocaleString()}</strong> sections</span><span><strong>{status.tables.toLocaleString()}</strong> tables</span></div>}
    </div>
  </aside>;
}

function Composer({ id, value, setValue, arm, setArm, examples, pending, onSubmit }: {
  id: 'investigate' | 'prove-it';
  value: string;
  setValue: (value: string) => void;
  arm: Arm;
  setArm: (value: Arm) => void;
  examples: string[];
  pending: boolean;
  onSubmit: () => void;
}) {
  const [showExamples, setShowExamples] = useState(false);
  const compare = id === 'prove-it';
  const canSubmit = value.trim().length >= 3 && !pending;

  function submit(event?: FormEvent) {
    event?.preventDefault();
    if (!canSubmit) return;
    setShowExamples(false);
    onSubmit();
  }

  return <section className="composer panel" aria-label={compare ? 'Comparison question' : 'Investigation question'}>
    <form onSubmit={submit}>
      <div className="composer-input">
        <label htmlFor={`${id}-question`}><span><Compass size={17} /></span> Engineering question</label>
        <textarea id={`${id}-question`} value={value} onChange={event => setValue(event.target.value)} rows={2} maxLength={700}
          placeholder="Ask about a 3GPP table, threshold or configuration…"
          onKeyDown={event => {
            if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') submit(event);
          }} />
      </div>
      <div className="composer-toolbar">
        {!!examples.length && <button className="secondary-button example-button" type="button" aria-expanded={showExamples} aria-controls={`${id}-examples`} onClick={() => setShowExamples(!showExamples)}>
          <CirclesThreePlus size={16} /> Examples <ArrowDown size={13} />
        </button>}
        <div className="composer-actions">
          {!compare && <label className="arm-selector"><span className="sr-only">Retrieval arm</span><select value={arm} onChange={event => setArm(event.target.value as Arm)}>
            {(Object.entries(armNames) as [Arm, string][]).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>}
          <button className="primary-button" type="submit" disabled={!canSubmit}>
            {pending ? 'Running…' : compare ? 'Compare arms' : 'Run investigation'} {compare ? <ArrowRight size={17} weight="bold" /> : <ArrowUp size={17} weight="bold" />}
          </button>
        </div>
      </div>
      {showExamples && <div id={`${id}-examples`} className="example-list">
        {examples.map(question => <button key={question} type="button" onClick={() => {
          setValue(question);
          setShowExamples(false);
          document.getElementById(`${id}-question`)?.focus();
        }}><ArrowRight size={15} />{question}</button>)}
      </div>}
    </form>
  </section>;
}

export default function App() {
  const [view, setView] = useState<View>(getView);
  const [status, setStatus] = useState<Status | null>();
  const [loadingExample, setLoadingExample] = useState(true);
  const [examples, setExamples] = useState<string[]>([]);
  const [question, setQuestion] = useState('');
  const [comparisonQuestion, setComparisonQuestion] = useState('');
  const [arm, setArm] = useState<Arm>('graph');
  const [result, setResult] = useState<Result | null>(null);
  const [results, setResults] = useState<Result[]>([]);
  const [activeSource, setActiveSource] = useState(0);
  const [dialog, setDialog] = useState<{ doc: Doc; highlight?: Highlight | null }>();
  const [investigationPending, setInvestigationPending] = useState(false);
  const [comparisonPending, setComparisonPending] = useState(false);
  const [investigationError, setInvestigationError] = useState('');
  const [comparisonError, setComparisonError] = useState('');

  useEffect(() => {
    function changeView() {
      if (window.location.hash === '#workspace') return;
      setView(getView());
      window.scrollTo(0, 0);
    }
    window.addEventListener('hashchange', changeView);
    return () => window.removeEventListener('hashchange', changeView);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const refresh = () => json<Status>('status', undefined, controller.signal).then(setStatus, () => {
      if (!controller.signal.aborted) setStatus(null);
    });
    void refresh();
    const timer = window.setInterval(refresh, 30_000);
    json<{ questions: string[]; default: Result }>('examples', undefined, controller.signal).then(data => {
      setExamples(data.questions);
      if (data.default) {
        setQuestion(existing => existing || data.default.question);
        setComparisonQuestion(existing => existing || data.default.question);
        setResult(existing => existing || data.default);
        setActiveSource(data.default.citations[0] ?? 0);
      }
      setLoadingExample(false);
    }, (error: Error) => {
      if (!controller.signal.aborted) {
        setInvestigationError(error.message);
        setLoadingExample(false);
      }
    });
    return () => {
      window.clearInterval(timer);
      controller.abort();
    };
  }, []);

  function openSource(doc: Doc, highlight?: Highlight | null) {
    setDialog({ doc, highlight });
  }

  async function investigate() {
    setInvestigationPending(true);
    setInvestigationError('');
    try {
      const next = await json<Result>('ask', { question: question.trim(), arm });
      setResult(next);
      setActiveSource(next.citations[0] ?? 0);
    } catch (error) {
      setResult(null);
      setInvestigationError(error instanceof Error ? error.message : 'Investigation failed.');
    } finally {
      setInvestigationPending(false);
    }
  }

  async function compare(value = comparisonQuestion) {
    setComparisonPending(true);
    setComparisonError('');
    try {
      setResults((await json<{ results: Result[] }>('compare', { question: value.trim() })).results);
    } catch (error) {
      setResults([]);
      setComparisonError(error instanceof Error ? error.message : 'Comparison failed.');
    } finally {
      setComparisonPending(false);
    }
  }

  function goToComparison(value: string) {
    setComparisonQuestion(value);
    setResults([]);
    setComparisonError('');
    window.location.hash = 'prove-it';
  }

  const heading = headings[view];
  const activeNav = available.find(item => item.id === view);
  return <div className="shell">
    <a className="skip-link" href="#workspace">Skip to workspace</a>
    <Sidebar view={view} status={status} />
    <div className="workspace">
      <header className="topbar">
        <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>{activeNav?.label}</strong></div>
        <div className="environment" title={status?.model || 'Model status unavailable'}><Plugs size={16} /><span className={status?.graph ? 'connected' : 'offline'}><i />{recorded ? 'Recorded demo' : status === undefined ? 'Checking graph…' : status?.projected ? 'Graph snapshot' : status?.graph ? 'Graph connected' : 'Graph unavailable'}</span></div>
      </header>
      <main className="main-content" id="workspace">
        <header className="page-heading">
          <h1>{heading.title}</h1>
          <p>{heading.description}</p>
        </header>
        {view === 'analysis' && <Analysis />}
        {view === 'review' && <Review />}
        {view === 'edition' && <Edition />}
        {view === 'batch' && <Batch />}
        {view === 'proof' && <Proof pending={comparisonPending} rerun={value => {
          goToComparison(value);
          void compare(value);
        }} />}
        {view === 'investigate' && <>
          <a className="proof-link" href="#proof"><TreeStructure size={18} /> Explore benchmark proof <ArrowRight size={15} /></a>
          <Composer id="investigate" value={question} setValue={setQuestion} arm={arm} setArm={setArm} examples={examples} pending={investigationPending} onSubmit={investigate} />
          <div className="investigation-grid">
            <div className="investigation-main">
              {loadingExample && !investigationPending ? <section className="panel"><Loading>Loading source lookup example…</Loading></section> : <AnswerPanel result={result} pending={investigationPending} error={investigationError} onCite={index => {
                if (!result?.evidence[index]) return;
                setActiveSource(index);
                openSource(result.evidence[index], result.highlight);
              }} />}
              {result && !investigationPending && !investigationError && <button className="text-button compare-link" onClick={() => goToComparison(result.question)}>Compare this question <ArrowRight size={16} /></button>}
            </div>
            <EvidencePane key={result?.question} result={investigationPending ? null : result} selected={activeSource} setSelected={setActiveSource} onOpen={openSource} />
          </div>
        </>}
        {view === 'configure' && <Configurator onOpen={openSource} />}
        {view === 'prove-it' && <>
          <Composer id="prove-it" value={comparisonQuestion} setValue={setComparisonQuestion} arm={arm} setArm={setArm} examples={examples} pending={comparisonPending} onSubmit={compare} />
          <Comparison results={results} pending={comparisonPending} error={comparisonError} onOpen={openSource} />
        </>}
        {view === 'benchmark' && <Benchmark onQuestion={goToComparison} />}
      </main>
    </div>
    {dialog && <SourceDialog {...dialog} onClose={() => setDialog(undefined)} />}
  </div>;
}

import { useState } from 'react';
import { CaretLeft, CaretRight } from '@phosphor-icons/react';
import { armNames } from './api';
import type { Arm, BenchmarkCase } from './api';
import { Pill } from './evidence';
import './answer-diff.css';

type RecordedCase = BenchmarkCase & {
  responders?: Partial<Record<Arm, { model?: string; citations?: string[] }>>;
};
type CaseRow = { item: RecordedCase; comparison?: string };
type Props = { cases: CaseRow[]; baseline: 'graph_off' | 'vector'; arms: Arm[]; onQuestion?: (question: string) => void };

function Response({ item, arm }: { item: RecordedCase; arm: Arm }) {
  const outcome = item.outcomes?.[arm];
  const capture = item.responders?.[arm];
  const verdict = outcome?.correct === true ? 'Correct' : outcome?.correct === false ? 'Incorrect' : 'Unscored';
  const answer = item.answers[arm];
  return <article className="answer-diff-response">
    <header><h4>{armNames[arm]}</h4><Pill tone={verdict === 'Correct' ? 'teal' : verdict === 'Incorrect' ? 'red' : 'neutral'}>{verdict}</Pill></header>
    <p className="answer-diff-value">{answer === undefined ? 'No recorded response' : answer === '' ? 'Empty response' : answer}</p>
    {outcome && <p className="answer-diff-evidence">
      {outcome.rank ? `Gold source at rank ${outcome.rank}` : 'Gold source absent'} · {outcome.cited ? 'Gold source cited' : 'Gold source uncited'}
      {outcome.status !== 'ok' && ` · ${outcome.status}`}
    </p>}
    {capture?.model && <p className="answer-diff-evidence">{capture.model}</p>}
    {capture?.citations && <details className="answer-diff-citations">
      <summary>Recorded citations ({capture.citations.length})</summary>
      {capture.citations.length > 0 ? <ol>{capture.citations.map((citation, index) =>
        <li key={`${citation}-${index}`}>{citation}</li>
      )}</ol> : <p>No sources cited.</p>}
    </details>}
  </article>;
}

export function AnswerDiff({ cases, baseline, arms, onQuestion }: Props) {
  const [selected, setSelected] = useState<RecordedCase>();
  const index = Math.max(0, cases.findIndex(({ item }) => item === selected));
  const row = cases[index];
  if (!row) return null;
  const { item, comparison } = row;
  const otherArms = arms.filter(arm => arm !== 'graph' && arm !== baseline);
  return <div className="answer-diff">
    <div className="answer-diff-nav">
      <label htmlFor="answer-diff-question">Question</label>
      <select id="answer-diff-question" value={index} onChange={event => setSelected(cases[Number(event.target.value)]?.item)}>
        {cases.map(({ item }, index) => <option key={item.id ?? index} value={index}>{item.question}</option>)}
      </select>
      <div className="answer-diff-pager">
        <button type="button" aria-label="Previous question" disabled={index === 0} onClick={() => setSelected(cases[index - 1]?.item)}><CaretLeft size={16} /></button>
        <span aria-live="polite">{index + 1} / {cases.length}</span>
        <button type="button" aria-label="Next question" disabled={index + 1 >= cases.length} onClick={() => setSelected(cases[index + 1]?.item)}><CaretRight size={16} /></button>
      </div>
    </div>
    <div className="answer-diff-heading">
      <h3>{item.question}</h3>
      {comparison && <Pill tone={comparison === 'wins' ? 'teal' : 'red'}>{comparison === 'wins' ? 'Graph win' : 'Graph loss'}</Pill>}
    </div>
    <dl className="answer-diff-reference"><dt>Reference answer</dt><dd>{item.gold || 'No reference answer recorded'}</dd></dl>
    <div className="answer-diff-pair"><Response item={item} arm="graph" /><Response item={item} arm={baseline} /></div>
    {otherArms.length > 0 && <details className="answer-diff-other" key={item.id ?? item.question}><summary>Other retrieval arms</summary>
      <div className="answer-diff-pair">{otherArms.map(arm => <Response key={arm} item={item} arm={arm} />)}</div>
    </details>}
    {onQuestion && <button type="button" className="text-button" onClick={() => onQuestion(item.question)}>Compare this question</button>}
  </div>;
}

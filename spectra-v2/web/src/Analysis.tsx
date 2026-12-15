import { ArrowRight, ChartBar, FileArrowDown, GitDiff, ListMagnifyingGlass, Scales, Table } from '@phosphor-icons/react';
import './analysis.css';

const tools = [
  ['review', 'Review disagreements', 'Inspect 161 flagged answers, record decisions and export a review queue.', ListMagnifyingGlass],
  ['compare', 'Compare V1 and V2', 'Search 523 questions across four retrieval methods and two readers.', GitDiff],
  ['cost', 'Estimate reader costs', 'Model spend and expected exact answers with matching citations.', Scales],
  ['breakdown', 'Explore performance', 'Compare results by 3GPP report and table type. Check sample sizes.', Table],
  ['report', 'Download audit report', 'Take the evidence and limitations into a sign-off meeting.', FileArrowDown],
] as const;

export function Analysis() {
  return <div className="analysis-grid">
    <section className="panel revision-highlight">
      <span>NS-3 SOURCE AUDIT &nbsp; / &nbsp; TR 38.811</span>
      <h2>Did the proposed fix correct the S-band values?</h2>
      <p>Compare two revisions against the official tables across nine elevation angles.</p>
      <div className="revision-totals">
        <div><small>Reference revision</small><strong>330</strong> differences</div>
        <ArrowRight aria-hidden size={23}/>
        <div><small>Proposed fix</small><strong>0</strong> differences</div>
      </div>
      <a href="./ns3.html">Inspect the 1,260 checks <ArrowRight size={17}/></a>
      <p><a href="./ns3.html#impact">Trace CR0008 through 77 changed cells <ArrowRight size={17}/></a></p>
      <p className="audit-note">Static comparison of source values. Upstream developers proposed the fix in merge request !3096. Simulation output was outside the audit.</p>
    </section>
    <nav className="panel analysis-links" aria-label="Analysis tools">
      {tools.map(([page,title,description,Icon])=><a key={page} href={'./'+page+'.html'}>
        <Icon aria-hidden size={22}/><div><strong>{title}</strong><span>{description}</span></div><ArrowRight aria-hidden size={17}/>
      </a>)}
    </nav>
    <section className="panel queue-study">
      <h2><ChartBar size={20}/> Where to spend 161 reviews</h2>
      <p>Failed exact-answer or citation checks found among 402 non-abstaining, labeled V2 graph answers.</p>
      {([['Disagreements first',133],['Random sample, expected',92.1]] as const).map(([label,n])=>
        <div key={label}><span>{label}</span><div><i style={{width:n/161*100+'%'}}/></div><b>{n}</b></div>)}
      <p>Retrospective analysis. The two versions agreed on 241 answers and citations, yet 97 still failed a check. Agreement alone cannot approve a value.</p>
    </section>
  </div>;
}

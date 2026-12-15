import { useRef, useState } from 'react';
import { ArrowRight, ArrowUpRight, CheckCircle, WarningCircle, PlayCircle, GithubLogo, X, List, CaretRight } from '@phosphor-icons/react';
import OrbitArt from './OrbitArt';
import data from './edition-data.json';
import './home.css';

const repo = 'https://github.com/SJ2006-stack/spectra-3gpp';
const demo = './compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad';

export function Wordmark() {
  return <a className="sp-logo" href="#home" aria-label="SPECTRA home">
    <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true">
      {[9,20,31,16,25,10].map((h,i)=><rect key={i} x={i*6} y={(36-h)/2} width="4" height={h} rx="2" fill="currentColor"/>)}
    </svg>SPECTRA
  </a>;
}

function BandCheck() {
  const [version,pick] = useState(0);
  const row = data.rows[0];
  const ok = row.values[0] === row.values[version];
  return <>
    <div><h3>Would you approve {row.values[0]}?</h3>
      <p>At {row.degrees}°, this setting controls how widely signals arrive. Switch between the two editions to check the same input.</p>
      <a className="sp-link" href="#edition">Open version check <ArrowRight/></a>
    </div>
    <div className="sp-display">
      <div className="sp-choice" role="group" aria-label="Report edition">{data.editions.map((e,i)=>
        <button key={e.version} aria-pressed={version===i} onClick={()=>pick(i)}>v{e.version}</button>)}</div>
      <div className="sp-readings"><div>Proposed<strong>{row.values[0]}</strong></div><div>Published<strong>{row.values[version]}</strong></div></div>
      <div className="sp-result" role="status"><b className={ok?'':'is-wrong'}>{ok?<CheckCircle/>:<WarningCircle/>}{ok?'Match':'Mismatch'}</b><a href={data.editions[version].url}>TR 38.901 · Table 7.7.5.1-1 (ZIP) <ArrowUpRight/></a></div>
    </div>
  </>;
}

function Trace() {
  const [links,toggle] = useState(false);
  return <>
    <div><h3>Follow the table reference</h3>
      <p>Gemini can read three excerpts. The table for 20 groups of radio paths ranks fourth. Switch to the graph to see how following a reference changes the answer.</p>
      <a className="sp-link" href={demo}>Compare recorded answers <ArrowUpRight/></a>
    </div>
    <div className="sp-display">
      <div className="sp-choice" role="group" aria-label="Retrieval method">
        <button onClick={()=>toggle(false)} aria-pressed={!links}>Structured search</button>
        <button onClick={()=>toggle(true)} aria-pressed={links}>With graph</button>
      </div>
      <div className="sp-path">Section 7.5 <CaretRight/> Table 7.5-4 <CaretRight/> Rank {links?3:4}</div>
      <div className="sp-ranks" aria-hidden="true">
        {[1,2,3,4].map(rank=><span key={rank} className={rank===(links?3:4)?'sp-selected':''}>{rank}</span>)}
      </div>
      <div className="sp-limit">Gemini reads the first three</div>
      <div className="sp-result" role="status">{links?'Gemini answered 1.178 and cited excerpt 3.':'Gemini reported insufficient evidence.'}</div>
    </div>
  </>;
}

function Scores() {
  return <>
    <div><h3>Check the full test split</h3>
      <p>Same documents, same Gemini 3.5 Flash-Lite reader. SPECTRA found 180 more sources than vector search. On answer accuracy, SPECTRA and structured search were statistically tied.</p>
      <a className="sp-link" href="./compare.html">Explore all 523 questions <ArrowUpRight/></a>
    </div>
    <div className="sp-display"><table><caption>Telco-DPR · V2 recorded results</caption>
      <thead><tr><th>Method</th><th>Source in top 3</th><th>Exact answer</th></tr></thead>
      <tbody>{[['Vector RAG',234,103],['Hybrid',313,141],['Structured',395,184],['SPECTRA',414,185]].map(([name,hits,exact])=><tr key={name}><th>{name}</th><td>{hits}/523</td><td>{exact}/519</td></tr>)}</tbody>
    </table><small>Four questions had no reference answer.</small></div>
  </>;
}

const steps = ['Check a value','Trace the graph','See results'];
export default function Home(){
  const [step,select] = useState(0);
  const [menu,setMenu] = useState(false);
  const guide = useRef<HTMLElement>(null);
  function go(i:number){
    setMenu(false);
    select(i);
    guide.current?.focus({preventScroll:true});
    guide.current?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
  }
  return <div className="sp-home" onKeyDown={e=>{if(e.key==='Escape')setMenu(false)}}>
    <header><div className="sp-wrap sp-head">
      <Wordmark/>
      <div className="sp-nav" role="navigation" aria-label="Main" id="sp-menu" data-open={menu}>
        <button onClick={()=>go(0)}>Guided demo</button>
        <a href="#batch">Audit CSV</a>
        <button onClick={()=>go(2)}>Benchmark</button>
        <a href="./pilot.html">Pilot</a>
        <a href={repo}><GithubLogo size={20}/> GitHub</a>
      </div>
      <a href="#review" className="sp-work">Open workspace <ArrowUpRight/></a>
      <button className="sp-menu" aria-label={menu?'Close menu':'Open menu'} aria-controls="sp-menu" aria-expanded={menu} onClick={()=>setMenu(!menu)}>{menu?<X/>:<List/>}</button>
    </div></header>
    <main>
      <div className="sp-wrap sp-hero">
        <div className="sp-copy">
          <div className="sp-tag"><i/> 3GPP standards workbench</div>
          <h1>Verify your wireless<br/>simulation inputs.</h1>
          <p>Trace each number to the exact standards table, frequency band and edition before you sign off.</p>
          <div className="sp-actions">
            <button className="sp-primary" onClick={()=>go(0)}>Try the demo <ArrowRight size={21}/></button>
            <a href="./walkthrough.mp4"><PlayCircle size={24}/> Watch 60s overview</a>
          </div>
        </div>
        <div className="sp-art"><OrbitArt/></div>
      </div>
      <section className="sp-guide" ref={guide} tabIndex={-1} aria-label="Guided demo">
        <div className="sp-wrap">
          <div className="sp-steps" role="group" aria-label="Choose a recorded example">
            {steps.map((s,i)=><button key={s} aria-pressed={step===i} onClick={()=>select(i)}><span>0{i+1}</span>{s}</button>)}
          </div>
          <div className="sp-case">{step===0?<BandCheck/>:step===1?<Trace/>:<Scores/>}</div>
          <div className="sp-bottom"><span>Recorded demo · SelfGraph + HydraDB</span>
          {step<2?<button className="sp-link" onClick={()=>go(step+1)}>Next · {steps[step+1]} <ArrowRight/></button>:<a className="sp-link" href="#review">Review inputs <ArrowRight/></a>}</div>
        </div>
      </section>
      <section className="sp-wrap sp-audit">
        <h2>Wrong edition or wrong band?</h2>
        <p>In a satellite simulator, 52 values matched neither edition of the S-band table. All 52 matched Ka-band. Inspect the separate source-code audit and the ns-3 developers’ proposed fix.</p>
        <a className="sp-link" href="./impact.html#ASD-ZSD-50">Inspect the 0.54 example <ArrowUpRight/></a>
      </section>
    </main>
    <footer className="sp-wrap"><Wordmark/><a href="#analysis">Analysis</a><a href="#proof">Proof</a><a href={repo}>Source code <ArrowUpRight/></a></footer>
  </div>
}

import { useState } from 'react';
import { ArrowRight, CheckCircle, Info, WarningCircle } from '@phosphor-icons/react';
import data from './edition-data.json';
import './edition.css';
import ntn from './ntn-data.json';

function Terrestrial() {
  const [edition, setEdition] = useState(-1);
  const [row, setRow] = useState(0);
  const [value, setValue] = useState(data.rows[0].values[0]);
  const choice = data.rows[row];
  const valid = /^\d+(?:\.\d+)?$/.test(value.trim());
  const outcome = edition < 0 ? 'Version required' : !valid ? 'Enter a decimal value'
    : Number(value) === Number(choice.values[edition]) ? 'Supported' : 'Mismatch';
  const Icon = outcome === 'Supported' ? CheckCircle : edition < 0 ? Info : WarningCircle;
  const explanation = edition < 0 ? 'Both tables belong to Release 19. Select the edition in your simulation plan.'
    : !valid ? 'Use digits and a decimal point, for example 0.0352.'
    : `At ${choice.degrees}°, v${data.editions[edition].version} lists ${choice.values[edition]} for CDL-A.`;
  return <section className="edition panel">
    <small>3GPP TR 38.901 · TABLE 7.7.5.1-1 · CDL-A</small>
    <h2>One release, two scale factors</h2>
    <p>The scale factor helps model the range of vertical angles at which signals arrive. Compare both editions at the same zenith angle of arrival (ZOA) spread.</p>
    <div className="edition-fields">
      <label>Report version<select value={edition} onChange={e=>setEdition(Number(e.target.value))}>
        <option value={-1}>Release 19 only</option>
        {data.editions.map((e,i)=><option key={e.version} value={i}>v{e.version}</option>)}
      </select></label>
      <label>Desired ZOA spread<select value={row} onChange={e=>setRow(Number(e.target.value))}>
        {data.rows.map((r,i)=><option key={r.degrees} value={i}>{r.degrees}°</option>)}
      </select></label>
      <label>Proposed scale factor<input value={value} inputMode="decimal" onChange={e=>setValue(e.target.value)} /></label>
    </div>
    <div className="edition-compare" role="group" aria-label={`Published scale factors at ${choice.degrees} degrees`}>
      {data.editions.map((e,i)=><button type="button" key={e.version} aria-pressed={edition===i} onClick={()=>setEdition(i)}>
        <span>{i===0 ? 'Original' : 'Corrected'} <span>v{e.version}</span></span>
        <strong>{choice.values[i]}</strong>
        {edition===i && <CheckCircle aria-hidden="true" weight="fill" size={18} />}
      </button>)}
      <ArrowRight aria-hidden="true" weight="bold" size={20} />
    </div>
    <div className="edition-result" role="status" data-result={outcome}>
      <Icon size={20} weight="fill" aria-hidden="true" />
      <div><strong>{outcome}</strong><span>{explanation}</span></div>
    </div>
    <h3>Published scale factors</h3>
    <table aria-label="CDL-A scale factors by spread and version"><thead><tr><th>Spread</th>{data.editions.map(e=><th key={e.version}>v{e.version} <span>{e.date}</span></th>)}</tr></thead>
    <tbody>{data.rows.map((r,i)=><tr key={r.degrees}><th>{r.degrees}°</th>{r.values.map((v,j)=><td key={j} data-active={i===row && (edition===-1 || edition===j)}>{v}</td>)}</tr>)}</tbody></table>
    <h3>Check the original tables</h3>
    <p className="edition-links">{data.editions.map(e=><a key={e.version} href={e.url}>3GPP v{e.version} (ZIP)</a>)}<a href={data.pdf}>ETSI v19.1.0 · page 97 (PDF)</a></p>
    <p>These three rows come from recorded copies of the published tables. <a href="https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_109/Docs/RP-252622.zip">CR 0028 · RP-252622 (ZIP)</a> records the correction in v19.1.0.</p>
    <details><summary>Archive fingerprints</summary>{data.editions.map(e=><p key={e.version}>v{e.version} · SHA-256 <code>{e.sha256}</code></p>)}</details>
  </section>;
}

function Satellite() {
  const [pair, setPair] = useState(ntn.changes[0].pair);
  const filtered = ntn.changes.filter(c => c.pair === pair);
  return <section className="edition panel">
    <small>3GPP TR 38.811 · TABLE 6.7.2-4a · S-BAND</small>
    <h2>77 changed correlation values in Release 15</h2>
    <p>For satellite links blocked by buildings, compare the original and corrected S-band values before reusing an urban simulation setup.</p>
    <div className="edition-fields"><label>Cross-correlation pair
      <select value={pair} onChange={e=>setPair(e.target.value)}>
        {Array.from(new Set(ntn.changes.map(c=>c.pair))).map(p=><option key={p}>{p}</option>)}
      </select>
    </label></div>
    <div className="edition-result" role="status"><Info weight="fill" size={20} aria-hidden="true" />
      <div><strong>{filtered.length} changed {filtered.length===1 ? 'elevation' : 'elevations'}</strong>
      <span>Only angles where the published values differ are shown.</span></div></div>
    <table aria-label="Satellite correlations by elevation"><thead><tr><th>Elevation</th><th>v15.3.0 <span>Original</span></th><th>v15.4.0 <span>Corrected</span></th></tr></thead>
      <tbody>{filtered.map(c=><tr key={c.angle}><th>{c.angle}</th><td>{c.old}</td><td data-active="true">{c.new}</td></tr>)}</tbody>
    </table>
    <h3>Trace the correction</h3>
    <p>Release 15 → Table 6.7.2-4a → {pair} → change request 0008 (RP-201957).</p>
    <p className="edition-links"><a href={ntn.source[0]}>v15.3.0 (ZIP)</a><a href={ntn.request}>CR 0008 (ZIP)</a><a href={ntn.source[1]}>v15.4.0 (ZIP)</a></p>
  </section>;
}

export function Edition() {
  const [ntnMode,setNtnMode]=useState(false);
  return <div className="version-space">
    <div className="version-choice" role="group" aria-label="Report">
      <button aria-pressed={!ntnMode} onClick={()=>setNtnMode(false)}>38.901 · Scale factors</button>
      <button aria-pressed={ntnMode} onClick={()=>setNtnMode(true)}>38.811 · Satellite corrections</button>
    </div>
    {ntnMode ? <Satellite /> : <Terrestrial />}
    <nav className="edition-links" aria-label="More version resources"><a href="./impact.html">Wrong edition or wrong band?</a><a href="#analysis">Explore audits and results</a><a href="./editions.html">Inspect all 375 version checks</a><a href="./walkthrough.mp4">Watch 60s demo</a><a href="./sample-audit.csv" download>Download 80 changes (CSV)</a></nav>
  </div>;
}

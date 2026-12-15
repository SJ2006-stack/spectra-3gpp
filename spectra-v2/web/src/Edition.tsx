import { useState } from 'react';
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
  return <section className="edition panel">
    <small>3GPP TR 38.901 · TABLE 7.7.5.1-1 · CDL-A</small>
    <h2>Two versions of Release 19 give different answers</h2>
    <p>Check the scale factor for the desired zenith angle of arrival (ZOA) spread. Select the version used in your simulation plan.</p>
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
    <div className="edition-result" role="status" data-result={outcome}><strong>{outcome}</strong>
      <span>{edition<0 ? 'Both columns below are from Release 19. Choose an edition before accepting a value.' :
      'CDL-A → '+choice.degrees+'° → Scale Factor (ZOA) → '+choice.values[edition]}</span>
    </div>
    <table><thead><tr><th>Spread</th>{data.editions.map(e=><th key={e.version}>v{e.version} · {e.date}</th>)}</tr></thead>
    <tbody>{data.rows.map((r,i)=><tr key={r.degrees}><th>{r.degrees}°</th>{r.values.map((v,j)=><td key={j} data-active={i===row && (edition===-1 || edition===j)}>{v}</td>)}</tr>)}</tbody></table>
    <h3>Check the original tables</h3>
    <p>{data.editions.map(e=><a key={e.version} href={e.url}>3GPP v{e.version} (ZIP)</a>)}<a href={data.pdf}>ETSI v19.1.0 · page 97 (PDF)</a></p>
    <p>Recorded document comparison covering three scale factors. The published tables establish the version differences. <a href="https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_109/Docs/RP-252622.zip">CR 0028 · RP-252622 (ZIP)</a> records the correction in v19.1.0.</p>
    <details><summary>Archive fingerprints</summary>{data.editions.map(e=><p key={e.version}>v{e.version} · SHA-256 <code>{e.sha256}</code></p>)}</details>
  </section>;
}

function Satellite() {
  const [pair, setPair] = useState(ntn.changes[0].pair);
  const filtered = ntn.changes.filter(c => c.pair === pair);
  return <section className="edition panel">
    <small>3GPP TR 38.811 · TABLE 6.7.2-4a · S-BAND</small>
    <h2>77 changed correlation values in Release 15</h2>
    <p>Urban non-line-of-sight channel model. Compare the two editions before reusing a satellite simulation configuration.</p>
    <div className="edition-fields"><label>Cross-correlation pair
      <select value={pair} onChange={e=>setPair(e.target.value)}>
        {Array.from(new Set(ntn.changes.map(c=>c.pair))).map(p=><option key={p}>{p}</option>)}
      </select>
    </label></div>
    <div className="edition-result" role="status"><strong>{filtered.length} changed elevations</strong>
      <span>Only changed cells are shown. Missing angles are outside this comparison.</span></div>
    <table><thead><tr><th>Elevation</th><th>v15.3.0</th><th>v15.4.0</th></tr></thead>
      <tbody>{filtered.map(c=><tr key={c.angle}><th>{c.angle}</th><td>{c.old}</td><td data-active="true">{c.new}</td></tr>)}</tbody>
    </table>
    <h3>Trace the correction</h3>
    <p>Release 15 → Table 6.7.2-4a → {pair} → change request 0008 (RP-201957).</p>
    <p><a href={ntn.source[0]}>v15.3.0 (ZIP)</a><a href={ntn.request}>CR 0008 (ZIP)</a><a href={ntn.source[1]}>v15.4.0 (ZIP)</a></p>
  </section>;
}

export function Edition() {
  const [ntnMode,setNtnMode]=useState(false);
  return <div className="version-space">
    <div className="version-choice" role="group" aria-label="Report">
      <button aria-pressed={!ntnMode} onClick={()=>setNtnMode(false)}>38.901 · Scale factors</button>
      <button aria-pressed={ntnMode} onClick={()=>setNtnMode(true)}>38.811 · Satellite corrections</button>
    </div>
    <p style={{marginBottom: 16}}><a href="./impact.html">Wrong edition or wrong band?</a> · <a href="#analysis">Explore audits and results</a> · <a href="./editions.html">Inspect all 375 version checks</a> · <a href="./walkthrough.mp4">Watch 60s demo</a> · <a href="./sample-audit.csv" download>Download 80 changes (CSV)</a></p>
    {ntnMode ? <Satellite /> : <Terrestrial />}
  </div>;
}

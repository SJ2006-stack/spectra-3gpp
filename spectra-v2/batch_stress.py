"""Exercise the actual TypeScript checker against an independent flat table lookup."""
import json
import subprocess

from batch_source import verified
from corpus import ROOT, load_docs
from retrieval import parse_table
from review_desk import TABLE


def run():
    docs = [d for d in load_docs() if d['text'].startswith(f'Table {TABLE}:')
            and '38.811' in d['title'] and d['release'] == 'Release 15']
    assert len(docs) == 1
    table = parse_table(docs[0]['table'])
    cases = []
    for scs, first, second in table[2:]:
        for kind, value, other in [('1', first, second), ('2', second, first)]:
            for label, release, config, proposed, expected in [
                ('original', '15', kind, value, 'supported'),
                ('swapped', '15', kind, other, 'contradicted'),
                ('missing', '15', '', value, 'unresolved'),
                ('release', '16', kind, value, 'unresolved'),
            ]:
                row = dict(id=f'synthetic-{label}-{scs}-{kind}', release=release,
                           scs_khz=scs, configuration=config, bandwidth_khz=proposed)
                cases.append(dict(row=row, expected=expected, reference=value,
                                  options=[first, second] if not config else []))
    subprocess.run(['node', '--experimental-strip-types', '--input-type=module', '-e', SCRIPT],
                   cwd=ROOT, input=json.dumps(dict(source=verified(),cases=cases)),text=True,check=True)


SCRIPT = """
import {readFileSync, writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {scoreBatchRow, parseBatchCsv, exportBatchCsv} from './web/src/batchLogic.ts'
const {cases,source} = JSON.parse(readFileSync(0,'utf8'))
const inputs = cases.map(c=>c.row)
const csv = exportBatchCsv(inputs)
const rows = parseBatchCsv(csv)
assert.deepEqual(rows,inputs)
for (const [i,row] of rows.entries()) {
  const actual = scoreBatchRow(row,source.cells)
  assert.equal(actual.status,cases[i].expected)
  if (actual.cell) assert.equal(String(actual.cell.value),cases[i].reference)
  assert.deepEqual((actual.candidates??[]).map(c=>String(c.value)),cases[i].options)
}
const report=exportBatchCsv(rows,source.cells,source.source)
assert.deepEqual(parseBatchCsv(report),rows)
assert(report.includes('Type 1 → 120 kHz · Type 2 → 300 kHz'))
assert.equal(scoreBatchRow({...rows[0],configuration:'3'},source.cells).status,'unresolved')
assert.equal(scoreBatchRow({...rows[0],scs_khz:'25'},source.cells).status,'unresolved')
assert(exportBatchCsv([{...rows[0],id:'=SUM(1)'}]).includes("'=SUM"))
assert.throws(()=>parseBatchCsv(csv+'bad,row'))
assert.throws(()=>exportBatchCsv(Array(501).fill(rows[0])))
writeFileSync('docs/synthetic-input.csv',csv)
writeFileSync('docs/synthetic-audit.csv',report)
console.log('Synthetic checks passed:',rows.length)
"""

if __name__ == '__main__':
    run()

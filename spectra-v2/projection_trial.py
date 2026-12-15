"""Measure retrieval only. No language model requests or changes to benchmark traces."""
import asyncio
import json
from time import perf_counter
from statistics import mean
import engine
import graph_engine as graph
from corpus import ROOT, questions, sha
from latency_trial import load_frozen, percentiles
from projection import install


async def run():
    setup = await install()
    print('Projection loaded', setup, flush=True)
    cases = [(i,q) for i,q,_,_ in questions()]
    frozen, fingerprint = load_frozen(ROOT/'frozen/retrieval.jsonl', cases)
    engine.retriever().warm([q for _,q in cases])
    times = {'graph': [], 'graph_off': []}
    diffs = {a: {k:[] for k in ('ids','context_sha256','graph_candidates','graph_path')} for a in times}
    for n,(key,q) in enumerate(cases):
        for arm in (list(times) if n % 2 == 0 else list(reversed(times))):
            start = perf_counter()
            ids, paths = await engine.rank(q, arm)
            times[arm].append((perf_counter()-start)*1000)
            actual = dict(ids=ids,context_sha256=sha(engine.context(ids,q)),
                          graph_candidates=len(paths),graph_path=paths.get(ids[0],[]))
            for field,value in actual.items():
                if value != frozen[arm][key][field]:
                    diffs[arm][field].append(key)
    result = dict(questions=len(cases), fingerprint=fingerprint, startup=setup,
                  timings={a: dict(**percentiles(t), mean_ms=round(mean(t),2)) for a,t in times.items()},
                  differences=diffs, samples_ms=times)
    path=ROOT/'docs/projection-report.json'
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(result['timings'],{a:{k:len(v) for k,v in d.items()} for a,d in diffs.items()})
    return int(any(v for d in diffs.values() for v in d.values()))


async def main():
    try:
        return await run()
    finally:
        await graph.close()


if __name__=='__main__':
    raise SystemExit(asyncio.run(main()))

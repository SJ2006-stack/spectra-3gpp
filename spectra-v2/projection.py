"""Opt-in serving adapter for the immutable, indexed SPECTRA corpus."""
import json
from time import perf_counter
import graph_engine as graph
from corpus import ROOT, load_docs, sha
from export_projection import FILE
from fast_adjacency import FastAdjacency
from fast_cells import CellIndex
from projection_lookup import RowIndex


class Projection(FastAdjacency):
    async def close(self):
        graph._lookup_cells = self.original_lookup

    async def lookup(self, question, limit, seed_table_keys=None, evidence=None):
        if (not seed_table_keys or limit <= 0 or graph._TABLE.search(question)
                or graph._CONFIG_REQUEST.search(question)):
            return await self.original_lookup(question,limit,seed_table_keys,evidence)
        if evidence is not None:
            evidence.extend(self.cells.traverse(seed_table_keys))
        return self.index.search(question,seed_table_keys,limit)


def load(path):
    data = json.loads(path.read_text())
    if (data['namespace'] != graph._NAMESPACE
            or data['manifest'] != sha((ROOT/'data/manifest.json').read_text())):
        raise ValueError('Projection namespace or corpus changed. Re-export the graph.')
    if not all(data[k] for k in ('entities','edges','cells')):
        raise ValueError('Empty projection')
    proj = Projection(data['namespace'],data['entities'],data['edges'],cells=CellIndex(data['cells']))
    proj.index = RowIndex(data['cells'])
    return proj, data['export_s']


async def install():
    """Install before accepting requests. No mutation of a running evaluation."""
    if isinstance(graph._graph, Projection):
        raise RuntimeError('Projection already installed')
    start = perf_counter()
    docs = sorted(load_docs(), key=lambda d:d['id'])
    fingerprint = sha(json.dumps(docs,sort_keys=True))
    try:
        marker = await graph._connection().entities.get(graph._MANIFEST)
        if marker is None or marker.properties.get('sha256') != fingerprint:
            raise ValueError('HydraDB corpus marker differs from local documents')
    finally:
        await graph.close()
    proj, export_s = load(FILE)
    proj.original_lookup = graph._lookup_cells
    graph._lookup_cells = proj.lookup
    graph._graph = proj
    return dict(export_s=export_s, startup_s=round(perf_counter()-start,3))

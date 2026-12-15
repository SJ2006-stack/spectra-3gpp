"""Check the public release trace independently against the archived source rows."""
import json
from collections import Counter
from pathlib import Path


def test_public_correction_trace():
    page = (Path(__file__).parent / "web/public/ns3.html").read_text()
    data = json.loads(page.split('id="audit-data" type="application/json">')[1].split('</script>')[0])
    ka = {(r[3], r[5]): r for r in data if r[0] == "6.7.2-4b" and r[4] == "correlations"}
    changes = [r for r in data if len(r) == 14]
    assert len({(r[3], r[5]) for r in changes}) == 77
    assert Counter(r[12] for r in changes) == {
        "Matches neither": 52, "Already matches": 23, "Matches older spec": 2}
    for row in changes:
        other = ka[row[3], row[5]]
        assert row[0] == "6.7.2-4a" and row[10] == "match"
        assert other[8] == row[13] and other[6] == row[6] and other[9] == "match"
        if row[12] == "Matches neither":
            assert float(row[6]) not in (float(row[8]), float(row[11]))

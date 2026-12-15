import json
import re
import subprocess
from pathlib import Path

from review_audit import audit
from review_desk import review


def test_curated_approval_counts():
    result = audit()
    assert result["sample_decisions"] == 3
    assert result["blocked_approvals"] == 2
    assert result["blocked_by_reason"] == {"conflict": 1, "missing_condition": 1}


def test_audit_matches_review_desk_ui():
    source = (Path(__file__).parent / "web/src/Review.tsx").read_text()
    compare = source[source.index("function compare("):source.index("export function Review()")]
    gate = re.search(
        r"<button disabled={([^{}]+)}[^\n]*>\s*<Check /> Approve</button>", source
    )
    assert gate is not None, "Could not find the Review Desk Approve button gate"
    script = compare + """
        const rows = JSON.parse(process.argv[1]);
        console.log(JSON.stringify(rows.map(item => {
          const comparison = compare(item, {});
          return { id: item.id, status: comparison.status,
                   approval_enabled: !(""" + gate[1] + """) };
        })));
    """
    result = subprocess.run(
        ["node", "--input-type=module-typescript", "-e", script, json.dumps(review()["items"])],
        check=True, capture_output=True, text=True,
    )
    assert json.loads(result.stdout) == audit()["decisions"]

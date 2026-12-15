from packing import BYTE_LIMIT, compact as baseline
from packing_graph import compact


def document(table, text="Table 1-1: Performance"):
    return dict(id="source", title="TR 38.811", section="Annex B", release="Release 15",
                text=text, table=table)


def hit(row=3, col=1, value="γ", id="source"):
    return dict(id=id, row=row, col=col, value=value, path=["HAS_ROW", "HAS_CELL"])


def test_graph_focus_preserves_stacked_headers_neighbors_and_lexical_fill():
    doc = document(
        "| Scenarios | Urban | Rural |\n"
        "| Scenarios | Case 1 | Case 2 |\n"
        "| Coastal | β | 10 |\n"
        "| Inland | γ | 20 |\n"
        "| Mountains | δ | 30 |\n"
        "| Downtown | ε | 40 |"
    )
    question = "Which value applies Downtown in the Urban case?"
    assert compact(doc, question, hit()).splitlines() == [
        "Table 1-1: Performance",
        "Scenarios|Urban|Rural",
        "Scenarios|Case 1|Case 2",
        "Inland|γ|20",
        "Coastal|β|10",
        "Mountains|δ|30",
        "Downtown|ε|40",
    ]
    assert compact(doc, question).splitlines()[3] == "Downtown|ε|40"


def test_numeric_control_and_invalid_evidence():
    doc = document(
        "| Frequency | Delay |\n| 2 GHz | 2.25 ms |\n| 20 GHz | 18 ms |\n"
    )
    question = "What is the delay for 20 GHz?"
    control = compact(doc, question)
    assert control.splitlines()[2] == "20 GHz|18 ms"
    assert compact(doc, question, hit(1, 1, "2.25 ms", "another-source")) == control
    assert compact(doc, question, hit(1, 1, "18 ms")) == control
    assert compact(doc, question, hit(0, 1, "Delay")) == control


def test_byte_limit_retains_complete_headers_and_target():
    doc = document(
        f"| Frequency | Delay |\n| 2 GHz | {'β' * 490} |\n"
        f"| 20 GHz | {'ε' * 490} |\n",
        text="σ" * 210,
    )
    question = "What is the delay for 20 GHz?"
    for evidence, last in [(None, f"20 GHz|{'ε' * 490}"), (hit(1, 1, "β" * 490), f"2 GHz|{'β' * 490}")]:
        packed = compact(doc, question, evidence)
        assert len(packed.encode("utf-8")) <= BYTE_LIMIT
        assert packed.splitlines()[-2:] == ["Frequency|Delay", last]


def test_oversized_header_does_not_create_partial_column_labels():
    doc = document(f"| Frequency | {'σ' * BYTE_LIMIT} |\n| 2 GHz | 20 |")
    assert compact(doc, "What is the frequency?") == doc["text"]


def test_prose_representation_matches_production():
    doc = document("", text="Multibyte text ° " * BYTE_LIMIT)
    assert compact(doc, "What does the source say?", hit()) == baseline(doc, "What does the source say?")

import re

import reader_prompt
import visible_prompt
from visible_prompt import SYSTEM


def parse(text):
    # Mirrors engine.read: first [1-3] is the citation, all citations stripped.
    m = re.search(r"\[([123])\]", text)
    value = re.sub(r"\[([123])\]", "", text).strip(" \n.*")
    return value, int(m[1]) - 1 if m else -1


def test_contract_kept():
    assert isinstance(SYSTEM, str) and SYSTEM == SYSTEM.strip()
    for token in ("[1]", "[2]", "[3]", "exactly one citation", "UNKNOWN", "Yes or No"):
        assert token in SYSTEM
    assert "\n" not in SYSTEM and "{" not in SYSTEM  # no template slots, one text for all arms


def test_targets_column_and_abstention():
    low = SYSTEM.casefold()
    for phrase in ("column", "row", "every qualifier", "every condition", "do not return unknown",
                   "sign", "decimals", "unit", "do not explain"):
        assert phrase in low


def test_concise():
    assert len(SYSTEM.split()) < 2.5 * len(reader_prompt.SYSTEM.split())
    assert len(SYSTEM) < 1700


def test_arm_neutral_and_no_leaks():
    low = SYSTEM.casefold()
    for word in ("graph", "vector", "hybrid", "retriev", "arm"):
        assert not re.search(r"\b" + word, low)
    # Only generic formatting examples; no table-specific numeric answers.
    assert set(re.findall(r"\d+(?:\.\d+)?", SYSTEM)) <= {"1", "2", "3", "50", "95", "6.6", "6.60"}


def test_engine_parse_compatible():
    assert parse("3.70 Mbps [2]") == ("3.70 Mbps", 1)
    assert parse("-1.200 dB [1]") == ("-1.200 dB", 0)
    assert parse("UNKNOWN") == ("UNKNOWN", -1)


def test_module_is_standalone():
    assert [n for n in vars(visible_prompt) if not n.startswith("__")] == ["SYSTEM"]

"""Question-aware source packing for the answer prompt."""
import math
import re
import unicodedata
from collections import Counter

from retrieval import parse_table

BYTE_LIMIT = 1100
STOP_WORDS = frozenset(
    "a an and are as at be by can do does for from how in is it of on or "
    "that the this to use used was were what when where which with".split()
)
TOKEN = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]+", re.UNICODE)


def _tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"(\d)\s*%", r"\1 percent", text)
    text = re.sub(r"(\d)\s*°", r"\1 degrees", text)
    text = text.replace("\uf06d", " mean μ").replace("\uf073", " sigma σ")
    return set(TOKEN.findall(text)) - STOP_WORDS


def _clean(text):
    return " ".join(text.split())


def _clip(text, limit):
    return text.encode("utf-8")[:limit].decode("utf-8", errors="ignore")


def _header_count(rows):
    first = rows[0][0].casefold()
    if first.startswith("offered traffic per cell"):
        count = 1
        for row in rows[1:]:
            if row[0].casefold() not in {
                "aerial ue ratio case", "aerial ue antenna", "antenna steering",
                "ue specific alpha combination",
            }:
                break
            count += 1
        return count
    if len(rows) > 2 and (
        (first == "scenarios" and rows[1][0].casefold() == first)
        or (not first and not rows[1][0])
    ):
        return 2
    return 1


def _line(row):
    # Keep empty interior cells so column positions match the header.
    return " | ".join(map(_clean, row))


def compact(doc, question):
    """Return up to 1100 UTF-8 bytes, retaining headers and relevant complete rows."""
    label = " · ".join(filter(None, (
        doc["title"].split(" - ")[0],
        doc["release"],
        doc["section"].split("|")[-1].strip(),
    )))
    caption = _clean(doc["text"])
    rows = parse_table(doc["table"])
    if not rows:
        return _clip("\n".join(filter(None, (label, caption))), BYTE_LIMIT)

    header_count = _header_count(rows)
    headers = "\n".join(map(_line, rows[:header_count]))
    if len(headers.encode()) > BYTE_LIMIT // 2:
        caption = ""
        label = ""
    else:
        caption = _clip(caption, 210)
        label = _clip(label, 120)

    prefix = "\n".join(filter(None, (label, caption, headers)))
    if len(prefix.encode()) >= BYTE_LIMIT:
        return _clip(prefix, BYTE_LIMIT)

    body = rows[header_count:]
    question_tokens = _tokens(question)
    cells = [[_tokens(value) & question_tokens for value in row] for row in body]
    frequency = Counter(token for row in cells for token in set().union(*row))
    weights = {token: math.log1p(len(body) / count) for token, count in frequency.items()}

    def score(index):
        tokens = set().union(*cells[index])
        row_labels = set().union(*cells[index][:2])
        return sum(weights[token] * (1.45 if token in row_labels else 1) for token in sorted(tokens))

    remaining = BYTE_LIMIT - len(prefix.encode())
    lines = [prefix]
    ranked = sorted(range(len(body)), key=score, reverse=True)
    for index in ranked:
        line = _line(body[index])
        size = len(line.encode()) + 1
        if size <= remaining:
            lines.append(line)
            remaining -= size
    if ranked and len(lines) == 1:
        lines.append(_clip(_line(body[ranked[0]]), remaining - 1))
    return "\n".join(lines)

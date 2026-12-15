"""Local training-only comparison of table representations."""
import re

import packing
from corpus import load_docs, questions
from retrieval import parse_table


def compact(doc, question):
    rows = parse_table(doc["table"])
    if not rows:
        return packing.compact(doc, question)

    count = packing._header_count(rows)
    if rows[0][0].casefold() in {"low load", "high load"} and len(rows) > 3:
        if rows[1][0].casefold() == "aerial ue ratio case":
            count = 3
    question_tokens = packing._tokens(question)
    question_tokens |= {
        token for phrase, token in {
            "standard deviation": "sigma", "zenith spread of arrival": "zsa",
            "azimuth spread of departure": "asd", "azimuth spread of arrival": "asa",
            "zenith spread of departure": "zsd",
        }.items() if phrase in question.casefold()
    }

    def render(row):
        cleaned = tuple(map(packing._clean, row))
        if len(set(cleaned)) == 1:
            return cleaned[0]
        return "|".join(cleaned)

    headers = "\n".join(map(render, rows[:count]))
    caption = packing._clip(packing._clean(doc["text"]), 210)
    prefix = "\n".join(filter(None, (caption, headers)))
    if len(prefix.encode()) >= packing.BYTE_LIMIT:
        return packing.compact(doc, question)

    candidates = []
    for row in rows[count:]:
        line = render(row)
        parts = re.split(r"(?=\bNOTE\s*\d*\s*:)", line, flags=re.I) if "|" not in line else [line]
        for part in parts:
            part = part.strip()
            if not part:
                continue
            tokens = packing._tokens(part) & question_tokens
            label = packing._tokens(" ".join(row[:2])) & tokens if len(parts) == 1 else tokens
            score = len(tokens) + .45 * len(label)
            if re.match(r"NOTE\s*\d*\s*:", part, re.I):
                score += 2 if "note" in question_tokens else 0
            candidates.append((score, part))
    lines = [prefix]
    remaining = packing.BYTE_LIMIT - len(prefix.encode())
    for _, line in sorted(candidates, key=lambda item: item[0], reverse=True):
        size = len(line.encode()) + 1
        if size <= remaining:
            lines.append(line)
            remaining -= size
        elif len(lines) == 1 and remaining > 1:
            lines.append(packing._clip(line, remaining - 1))
            break
    return "\n".join(lines)


if __name__ == "__main__":
    docs = {doc["id"]: doc for doc in load_docs()}
    totals = [0, 0]
    gains = losses = 0
    for _, question, answer, doc_id in questions("train"):
        if not answer.strip():
            continue
        answer = answer.strip().casefold()
        hits = []
        for pack in (packing.compact, compact):
            context = pack(docs[doc_id], question)
            assert len(context.encode()) <= packing.BYTE_LIMIT
            hits.append(answer in context.casefold())
        totals = [count + hit for count, hit in zip(totals, hits)]
        gains += hits == [False, True]
        losses += hits == [True, False]
    print(f"Train literal hits baseline={totals[0]} candidate={totals[1]} gains={gains} losses={losses}")

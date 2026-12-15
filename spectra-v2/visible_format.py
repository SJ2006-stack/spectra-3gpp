"""Restore missing decimal places from one complete visible table row."""
import re
from decimal import Decimal, InvalidOperation

from extract import SCALAR, parse_table
from packing import _line


def restore(question, doc, excerpt, answer):
    proposed = SCALAR.fullmatch(answer.strip())
    if not proposed or re.search(r"\b(round\w*|decimal places?|significant figures?)\b", question, re.I):
        return answer
    visible = {" ".join(line.strip(" |").split()) for line in excerpt.splitlines()}
    found = None
    number = proposed[1].replace("−", "-")
    for row in parse_table(doc.get("table") or ""):
        if _line(row).strip(" |") not in visible:
            continue
        for cell in row:
            scalar = SCALAR.fullmatch(cell)
            if not scalar:
                continue
            source = scalar[1].replace("−", "-")
            try:
                if Decimal(source) != Decimal(number):
                    continue
            except InvalidOperation:
                return answer
            if found is not None or scalar[2] != proposed[2]:
                return answer
            found = source
    if found is None:
        return answer
    suffix = r"0*" if "." in number else r"(?:\.0+)?"
    if not re.fullmatch(re.escape(number) + suffix, found):
        return answer
    return answer.replace(proposed[1], found, 1)

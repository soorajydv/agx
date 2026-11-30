"""Deterministic parsing of Nepali money amounts in free text.

Handles lakh/crore units and Rs/NPR-prefixed numbers (including Indian digit
grouping like 25,00,000). Bare numbers without a unit or currency are ignored
on purpose, so mileage ("65000 km") and years ("2019") aren't read as prices.
"""

from __future__ import annotations

import re

_UNIT_VALUE = {"lakh": 1e5, "lac": 1e5, "crore": 1e7, "cr": 1e7}

_AMOUNT_RE = re.compile(
    r"(?P<cur>\b(?:rs|npr)\.?\s*|रु\.?\s*)?"
    r"(?P<num>\d+(?:[.,]\d+)*)"
    r"\s*(?P<unit>lakhs?|lacs?|crores?|cr)?\b",
    re.IGNORECASE,
)

_MIN_WORDS = re.compile(r"(above|over|more than|min(imum)?|at least|starting|from)\s*$", re.IGNORECASE)


def find_amounts(text: str) -> list[tuple[float, int, int]]:
    """All explicit money amounts in `text` as (value_in_npr, start, end)."""
    found = []
    for m in _AMOUNT_RE.finditer(text):
        unit, cur = m.group("unit"), m.group("cur")
        if not unit and not cur:
            continue
        num = m.group("num")
        try:
            # With a unit, a comma is a decimal/grouping slip ("2,5 lakh" is rare);
            # treat "." as decimal and drop commas.
            value = float(num.replace(",", ""))
        except ValueError:
            continue
        if unit:
            key = unit.lower().rstrip("s")
            value *= _UNIT_VALUE.get(key, 1)
        found.append((value, m.start(), m.end()))
    return found


def parse_price(text: str) -> float | None:
    """The first explicit amount in `text` (e.g. a seller's asking price)."""
    amounts = find_amounts(text)
    return amounts[0][0] if amounts else None


def parse_budget(text: str) -> tuple[float | None, float | None] | None:
    """(budget_min, budget_max) from phrases like 'under 30 lakh',
    'between 20 and 30 lakh', 'above 1 crore'. None if no explicit amount."""
    amounts = find_amounts(text)
    if not amounts:
        return None

    between = re.search(
        r"between\s+(\d+(?:\.\d+)?)\s*(?:lakhs?|lacs?|crores?|cr)?\s*(?:and|to|-)\s*"
        r"(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr)",
        text,
        re.IGNORECASE,
    )
    if between:
        mult = _UNIT_VALUE.get(between.group(3).lower().rstrip("s"), 1)
        lo, hi = float(between.group(1)) * mult, float(between.group(2)) * mult
        return (min(lo, hi), max(lo, hi))

    value, start, _ = amounts[0]
    if _MIN_WORDS.search(text[max(0, start - 20):start]):
        return (value, None)
    return (None, value)

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple


_DATE_RE = re.compile(
    r"^\s*(?:(?P<year>\d{4})年)?\s*(?P<month>\d{1,2})月\s*(?P<day>\d{1,2})[号日]\s*[：:]*\s*(?P<weekday>(?:星期|周)[一二三四五六日天])?\s*[：:]*\s*$"
)

_DATE_RE_NO_MONTH = re.compile(
    r"^\s*(?P<day>\d{1,2})[号日]\s*[：:]*\s*(?P<weekday>(?:星期|周)[一二三四五六日天])?\s*[：:]*\s*$"
)

_ITEM_PREFIX_RE = re.compile(r"^\s*(?:[（(]?\s*\d+\s*[)）]\s*|[-—•]\s*|\(\s*\d+\s*\)\s*)")

# Keywords that often indicate "type"/"工艺" in your logs.
_TYPE_KEYWORDS = [
    "叠图",
    "插页",
    "换页",
    "装袋",
    "折页",
    "骑缝订",
    "台签",
    "整理",
    "汇编",
]

_COUNT_RE = re.compile(r"(?P<num>\d+)\s*(?P<unit>本|套|张|页|个)")


@dataclass(frozen=True)
class ParsedRow:
    date: str
    unit: str
    content: str
    count: str


def _normalize_line(s: str) -> str:
    s = s.replace("\u3000", " ").strip()
    # Normalize punctuation variants
    s = s.replace("：", ":")
    s = s.replace("（", "(").replace("）", ")")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _format_date(year: Optional[str], month: str, day: str, weekday: Optional[str]) -> str:
    m = int(month)
    d = int(day)
    w = weekday or ""
    if w:
        w = w.replace("周", "星期")
        return f"{m}.{d} {w}" if not year else f"{int(year)}.{m}.{d} {w}"
    return f"{m}.{d}" if not year else f"{int(year)}.{m}.{d}"


def _extract_types(text: str) -> str:
    found: List[str] = []
    for kw in _TYPE_KEYWORDS:
        if kw in text and kw not in found:
            found.append(kw)
    return "、".join(found)


def _extract_count(text: str) -> Tuple[str, Optional[re.Match[str]]]:
    # Pick the last occurrence, e.g. "...总共：32套" -> 32套
    last: Optional[re.Match[str]] = None
    for m in _COUNT_RE.finditer(text):
        last = m
    if not last:
        return "", None
    return f"{last.group('num')}{last.group('unit')}", last


def parse_daily_text(raw: str) -> List[ParsedRow]:
    """
    Parse a "whole string" daily report log into rows that can be edited in the table.

    Heuristics:
    - Date headers like "12月16号：星期二" or "2026年1月5号：星期一："
    - Numbered items like "(1)..."
    - Multi-line items are concatenated
    - Extracts:
      - unit: keywords like 叠图/插页/换页...
      - count: last occurrence of N本/N套/N张/N页/N个
    """
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_normalize_line(x) for x in raw.split("\n")]
    lines = [x for x in lines if x]

    rows: List[ParsedRow] = []

    current_year: Optional[str] = None
    current_month: Optional[str] = None
    current_date_label: Optional[str] = None
    current_item: Optional[str] = None
    first_item_for_date: bool = True

    def flush_item() -> None:
        nonlocal current_item, first_item_for_date
        if not current_item:
            return
        text = current_item.strip()
        unit = _extract_types(text)
        count, count_match = _extract_count(text)

        # Keep original content intact (including count), user may want full text display.
        content = text
        content = content.strip(" .。;；,，:：")

        date_cell = current_date_label if first_item_for_date else ""
        first_item_for_date = False
        rows.append(ParsedRow(date=date_cell or "", unit=unit, content=content, count=count))
        current_item = None

    for line in lines:
        # Date line with explicit month
        m = _DATE_RE.match(line)
        if m:
            flush_item()
            current_year = m.group("year") or current_year
            current_month = m.group("month")
            current_date_label = _format_date(current_year if m.group("year") else None, m.group("month"), m.group("day"), m.group("weekday"))
            first_item_for_date = True
            continue

        # Date line without month (rare, but possible inside same month context)
        m2 = _DATE_RE_NO_MONTH.match(line)
        if m2 and current_month:
            flush_item()
            current_date_label = _format_date(None, current_month, m2.group("day"), m2.group("weekday"))
            first_item_for_date = True
            continue

        # If we haven't seen any date yet, just treat as item content
        is_new_item = bool(_ITEM_PREFIX_RE.match(line))
        cleaned = _ITEM_PREFIX_RE.sub("", line).strip() if is_new_item else line

        if current_item is None:
            current_item = cleaned
        else:
            # Start a new item if it's explicitly numbered
            if is_new_item:
                flush_item()
                current_item = cleaned
            else:
                current_item = f"{current_item} {cleaned}".strip()

    flush_item()
    return rows



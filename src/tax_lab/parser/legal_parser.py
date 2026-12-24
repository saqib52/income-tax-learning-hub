"""Rule-based parser for Chapters, Parts, Divisions, Sections, Rules, and Schedules.

Supports:
- Income Tax Ordinance, 2001 (Chapters, Parts, Divisions, Sections, Schedules)
- Income Tax Rules, 2002 (Chapters, Rules, Schedules)
- Finance Acts (Sections, Amendments)
- KPMG / Withholding Tax Cards (non-statutory headings / page blocks)
"""

from __future__ import annotations

import re
from typing import Optional

from tax_lab.models.legal import (
    DocumentSource,
    DocumentType,
    ExtractedPage,
    LegalUnit,
    LegalUnitType,
)

# Statutory structural heading patterns
_RE_CHAPTER = re.compile(
    r"^\s*CHAPTER\s+([IVXLCDM]+|\d+[A-Z]?)\s*(?:[-–—:.]\s*(.*))?$",
    re.IGNORECASE,
)
_RE_PART = re.compile(
    r"^\s*PART\s+([IVXLCDM]+|\d+[A-Z]?)\s*(?:[-–—:.]\s*(.*))?$",
    re.IGNORECASE,
)
_RE_DIVISION = re.compile(
    r"^\s*Division\s+([IVXLCDM]+|\d+[A-Z]?)\s*(?:[-–—:.]\s*(.*))?$",
    re.IGNORECASE,
)
_RE_SCHEDULE = re.compile(
    r"^\s*(?:THE\s+)?(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH|THIRTEENTH|FOURTEENTH|\d+(?:ST|ND|RD|TH))\s+SCHEDULE\b\s*(?:[-–—:.]\s*(.*))?$",
    re.IGNORECASE,
)
# Section heading like: "153. Payments for goods, services and contracts.-" or "4B. Super tax..."
_RE_SECTION = re.compile(
    r"^\s*(?:Section\s+)?(\d{1,3}[A-Z]{0,2})\.\s+([A-Z][^\n]{2,140}?)(?:\.\-|\.|\s*$)"
)
# Rule heading like: "Rule 10." or "10. Application.-" (inside Rules)
_RE_RULE = re.compile(
    r"^\s*(?:Rule\s+)?(\d{1,3}[A-Z]{0,2})\.\s+([A-Z][^\n]{2,140}?)(?:\.\-|\.|\s*$)"
)
# KPMG / WHT section-like heading (all caps short line or "Section 153")
_RE_KPMG_HEADING = re.compile(
    r"^\s*(?:(?:Section|Sec\.?)\s+(\d{1,3}[A-Z]{0,2}(?:\(\d+[A-Z]?\))?)\s*[-–—:.]?\s*(.*)|([A-Z][A-Z0-9 &/\-(),]{5,80}))$"
)
_RE_SUBSECTION = re.compile(r"(?m)^\s*\((\d+[A-Z]?)\)\s+")


def _short_doc_prefix(source: DocumentSource) -> str:
    return source.source_id.upper()


def _build_citation(
    prefix: str,
    chapter: Optional[str] = None,
    part: Optional[str] = None,
    division: Optional[str] = None,
    schedule: Optional[str] = None,
    section_or_rule: Optional[tuple[str, str]] = None,
) -> str:
    parts = [prefix]
    if schedule:
        parts.append(f"Sch. {schedule}")
    if chapter:
        parts.append(f"Ch. {chapter}")
    if part:
        parts.append(f"Pt. {part}")
    if division:
        parts.append(f"Div. {division}")
    if section_or_rule:
        label, num = section_or_rule
        parts.append(f"{label} {num}")
    return " > ".join(parts)


def parse_document_structure(
    source: DocumentSource,
    pages: list[ExtractedPage],
) -> tuple[list[LegalUnit], int]:
    """Parse extracted pages into structured LegalUnits.

    Returns:
        (units, orphan_text_chars)
    """
    if source.document_type == DocumentType.KPMG_CARD:
        return _parse_kpmg_card(source, pages)
    return _parse_statutory_document(source, pages)


def _parse_statutory_document(
    source: DocumentSource,
    pages: list[ExtractedPage],
) -> tuple[list[LegalUnit], int]:
    prefix = _short_doc_prefix(source)
    is_rules = source.document_type == DocumentType.RULES
    units: list[LegalUnit] = []
    orphan_chars = 0

    current_chapter: Optional[LegalUnit] = None
    current_part: Optional[LegalUnit] = None
    current_division: Optional[LegalUnit] = None
    current_schedule: Optional[LegalUnit] = None
    current_leaf: Optional[LegalUnit] = None
    current_leaf_lines: list[str] = []

    def _flush_leaf() -> None:
        nonlocal current_leaf, current_leaf_lines
        if current_leaf is not None:
            current_leaf.text = "\n".join(current_leaf_lines).strip()
            current_leaf_lines = []

    def _next_unit_id(kind: str, num: Optional[str]) -> str:
        safe_num = re.sub(r"[^A-Za-z0-9]+", "", (num or "x"))
        return f"{source.source_id}:{kind}:{safe_num}:{len(units) + 1}"

    sec_or_rule_type = LegalUnitType.RULE if is_rules else LegalUnitType.SECTION
    sec_or_rule_label = "Rule" if is_rules else "Sec."
    sec_or_rule_re = _RE_RULE if is_rules else _RE_SECTION

    for page in pages:
        if not page.text.strip():
            continue
        lines = page.text.splitlines()
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                if current_leaf is not None:
                    current_leaf_lines.append("")
                continue

            # 1. Schedule
            if m := _RE_SCHEDULE.match(line):
                num = m.group(1).upper()
                if current_schedule and current_schedule.number == num:
                    current_schedule.page_end = max(current_schedule.page_end, page.page_number)
                    continue
                _flush_leaf()
                title = (m.group(2) or "").strip() or None
                unit = LegalUnit(
                    unit_id=_next_unit_id("sch", num),
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=source.is_statutory_law,
                    unit_type=LegalUnitType.SCHEDULE,
                    number=num,
                    title=title,
                    parent_id=None,
                    citation_path=_build_citation(prefix, schedule=num),
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(unit)
                current_schedule = unit
                current_chapter = None
                current_part = None
                current_division = None
                current_leaf = unit
                current_leaf_lines = [line]
                continue

            # 2. Chapter
            if m := _RE_CHAPTER.match(line):
                num = m.group(1).upper()
                if current_chapter and current_chapter.number == num:
                    current_chapter.page_end = max(current_chapter.page_end, page.page_number)
                    continue
                _flush_leaf()
                title = (m.group(2) or "").strip() or None
                parent_id = current_schedule.unit_id if current_schedule else None
                unit = LegalUnit(
                    unit_id=_next_unit_id("ch", num),
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=source.is_statutory_law,
                    unit_type=LegalUnitType.CHAPTER,
                    number=num,
                    title=title,
                    parent_id=parent_id,
                    citation_path=_build_citation(
                        prefix,
                        schedule=current_schedule.number if current_schedule else None,
                        chapter=num,
                    ),
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(unit)
                current_chapter = unit
                current_part = None
                current_division = None
                current_leaf = unit
                current_leaf_lines = [line]
                continue

            # 3. Part
            if m := _RE_PART.match(line):
                num = m.group(1).upper()
                if current_part and current_part.number == num:
                    current_part.page_end = max(current_part.page_end, page.page_number)
                    continue
                _flush_leaf()
                title = (m.group(2) or "").strip() or None
                parent = current_chapter or current_schedule
                unit = LegalUnit(
                    unit_id=_next_unit_id("pt", num),
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=source.is_statutory_law,
                    unit_type=LegalUnitType.PART,
                    number=num,
                    title=title,
                    parent_id=parent.unit_id if parent else None,
                    citation_path=_build_citation(
                        prefix,
                        schedule=current_schedule.number if current_schedule else None,
                        chapter=current_chapter.number if current_chapter else None,
                        part=num,
                    ),
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(unit)
                current_part = unit
                current_division = None
                current_leaf = unit
                current_leaf_lines = [line]
                continue

            # 4. Division
            if m := _RE_DIVISION.match(line):
                num = m.group(1).upper()
                if current_division and current_division.number == num:
                    current_division.page_end = max(current_division.page_end, page.page_number)
                    continue
                _flush_leaf()
                title = (m.group(2) or "").strip() or None
                parent = current_part or current_chapter or current_schedule
                unit = LegalUnit(
                    unit_id=_next_unit_id("div", num),
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=source.is_statutory_law,
                    unit_type=LegalUnitType.DIVISION,
                    number=num,
                    title=title,
                    parent_id=parent.unit_id if parent else None,
                    citation_path=_build_citation(
                        prefix,
                        schedule=current_schedule.number if current_schedule else None,
                        chapter=current_chapter.number if current_chapter else None,
                        part=current_part.number if current_part else None,
                        division=num,
                    ),
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(unit)
                current_division = unit
                current_leaf = unit
                current_leaf_lines = [line]
                continue

            # 5. Section or Rule
            if m := sec_or_rule_re.match(line):
                _flush_leaf()
                num = m.group(1)
                title = m.group(2).strip(" .-–—")
                parent = (
                    current_division
                    or current_part
                    or current_chapter
                    or current_schedule
                )
                unit = LegalUnit(
                    unit_id=_next_unit_id("rule" if is_rules else "sec", num),
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=source.is_statutory_law,
                    unit_type=sec_or_rule_type,
                    number=num,
                    title=title or None,
                    parent_id=parent.unit_id if parent else None,
                    citation_path=_build_citation(
                        prefix,
                        schedule=current_schedule.number if current_schedule else None,
                        chapter=current_chapter.number if current_chapter else None,
                        part=current_part.number if current_part else None,
                        division=current_division.number if current_division else None,
                        section_or_rule=(sec_or_rule_label, num),
                    ),
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(unit)
                current_leaf = unit
                current_leaf_lines = [line]
                continue

            # Body text
            if current_leaf is not None:
                current_leaf.page_end = max(current_leaf.page_end, page.page_number)
                current_leaf.ocr_used = current_leaf.ocr_used or page.ocr_used
                current_leaf_lines.append(line)
            else:
                orphan_chars += len(line)

    _flush_leaf()

    # Count detected subsections inside section/rule units as metadata
    for u in units:
        if u.unit_type in (LegalUnitType.SECTION, LegalUnitType.RULE) and u.text:
            subs = _RE_SUBSECTION.findall(u.text)
            if subs:
                u.metadata["subsection_numbers"] = subs

    return units, orphan_chars


def _parse_kpmg_card(
    source: DocumentSource,
    pages: list[ExtractedPage],
) -> tuple[list[LegalUnit], int]:
    """Parse a non-statutory KPMG / WHT reference card without forcing statutory hierarchy."""
    prefix = _short_doc_prefix(source)
    units: list[LegalUnit] = []
    orphan_chars = 0

    for page in pages:
        if not page.text.strip():
            continue
        lines = page.text.splitlines()
        current_unit: Optional[LegalUnit] = None
        buffer: list[str] = []

        def _flush() -> None:
            nonlocal current_unit, buffer
            if current_unit is not None:
                current_unit.text = "\n".join(buffer).strip()
                buffer = []

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                if current_unit is not None:
                    buffer.append("")
                continue

            if m := _RE_KPMG_HEADING.match(line):
                sec_num = m.group(1)
                sec_title = (m.group(2) or m.group(3) or "").strip()
                if sec_num or len(sec_title) <= 65:
                    _flush()
                    label = f"Sec. {sec_num}" if sec_num else f"p.{page.page_number}"
                    current_unit = LegalUnit(
                        unit_id=f"{source.source_id}:kpmg:p{page.page_number}:{len(units) + 1}",
                        source_id=source.source_id,
                        document_type=source.document_type,
                        tax_year=source.tax_year,
                        is_statutory_law=False,
                        unit_type=LegalUnitType.KPMG_SECTION,
                        number=sec_num,
                        title=sec_title or None,
                        parent_id=None,
                        citation_path=f"{prefix} > {label} (p. {page.page_number})",
                        page_start=page.page_number,
                        page_end=page.page_number,
                        ocr_used=page.ocr_used,
                    )
                    units.append(current_unit)
                    buffer = [line]
                    continue

            if current_unit is None:
                current_unit = LegalUnit(
                    unit_id=f"{source.source_id}:page:{page.page_number}",
                    source_id=source.source_id,
                    document_type=source.document_type,
                    tax_year=source.tax_year,
                    is_statutory_law=False,
                    unit_type=LegalUnitType.PAGE_BLOCK,
                    number=str(page.page_number),
                    title=f"Page {page.page_number}",
                    parent_id=None,
                    citation_path=f"{prefix} > p. {page.page_number}",
                    page_start=page.page_number,
                    page_end=page.page_number,
                    ocr_used=page.ocr_used,
                )
                units.append(current_unit)
                buffer = [line]
            else:
                buffer.append(line)

        _flush()

    return units, orphan_chars

"""Mermaid diagram syntax validator for Phase 3 visual learning."""

from __future__ import annotations

import re

from tax_lab.learning.models import MermaidDiagram

_ALLOWED_HEADERS = (
    "flowchart TD",
    "flowchart LR",
    "flowchart RL",
    "flowchart TB",
    "graph TD",
    "graph LR",
    "graph RL",
    "graph TB",
    "sequenceDiagram",
    "stateDiagram-v2",
    "stateDiagram",
    "classDiagram",
    "erDiagram",
    "xychart-beta",
)

_UNQUOTED_PAREN_RE = re.compile(r"\[[^\]\"]*\([^)]*\)[^\]\"]*\]")


def validate_mermaid_code(code: str) -> list[str]:
    """Return a list of validation errors (empty list means valid)."""
    errors: list[str] = []
    stripped = code.strip()
    if not stripped:
        return ["Mermaid code is empty."]

    first_line = stripped.splitlines()[0].strip()
    if not any(first_line.startswith(hdr) for hdr in _ALLOWED_HEADERS):
        errors.append(
            f"Unsupported or missing Mermaid header on line 1: '{first_line}'."
        )

    if _UNQUOTED_PAREN_RE.search(stripped):
        errors.append(
            "Node label contains unquoted parentheses inside [...]; wrap label in double quotes."
        )

    return errors


def validate_diagrams(diagrams: list[MermaidDiagram]) -> tuple[bool, list[str]]:
    """Validate all MermaidDiagrams in a StudyPack."""
    all_errors: list[str] = []
    for diag in diagrams:
        errs = validate_mermaid_code(diag.mermaid_code)
        for e in errs:
            all_errors.append(f"{diag.diagram_id}: {e}")
    return len(all_errors) == 0, all_errors

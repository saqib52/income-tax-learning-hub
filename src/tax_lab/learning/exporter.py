"""Export a verified StudyPack to structured JSON and readable Markdown files."""

from __future__ import annotations

import json
from pathlib import Path

from tax_lab.learning.models import StudyPack


def _fmt_sources(sources) -> str:
    if not sources:
        return "_No sources attached_"
    parts = []
    for s in sources:
        pg = (
            f"p. {s.page_start}"
            if s.page_start == s.page_end
            else f"pp. {s.page_start}-{s.page_end}"
        )
        parts.append(f"`{s.citation_path}` ({pg}, {s.authority_label})")
    return "; ".join(parts)


def render_notes_markdown(pack: StudyPack) -> str:
    n = pack.notes
    lines = [
        f"# {n.topic_title}",
        "",
        f"> **Verification passed:** `{pack.verification.passed}` | "
        f"Valid citations: `{pack.verification.valid_references}/{pack.verification.total_references_checked}` | "
        f"Generated: `{pack.generated_at.isoformat()}`",
        "",
        "## Detailed Legal Notes",
        n.detailed_notes,
        "",
        "## Simple English Explanation",
        n.simple_english_overview,
        "",
        "## اردو وضاحت (Urdu Explanation)",
        n.urdu_overview,
        "",
    ]

    if n.section_analyses:
        lines.append("## Section-by-Section Analysis")
        for sec in n.section_analyses:
            lines.extend(
                [
                    f"### Section {sec.section_number} — {sec.title}",
                    f"**Summary:** {sec.summary}",
                    "",
                    f"**Simple English:** {sec.simple_english}",
                    "",
                    f"**اردو وضاحت:** {sec.urdu_explanation}",
                    "",
                ]
            )
            if sec.key_conditions:
                lines.append("**Key Conditions:**")
                lines.extend(f"- {c}" for c in sec.key_conditions)
                lines.append("")
            if sec.exceptions:
                lines.append("**Exceptions:**")
                lines.extend(f"- {e}" for e in sec.exceptions)
                lines.append("")
            if sec.example:
                lines.append(f"**Example:** {sec.example}\n")
            lines.append(f"**Sources:** {_fmt_sources(sec.sources)}\n")

    if n.legal_terminology:
        lines.extend(
            [
                "## Legal Terminology",
                "| Term | English Definition | Urdu Definition | Sources |",
                "| --- | --- | --- | --- |",
            ]
        )
        for t in n.legal_terminology:
            lines.append(
                f"| **{t.term}** | {t.definition_english} | {t.definition_urdu} | {_fmt_sources(t.sources)} |"
            )
        lines.append("")

    if n.comparison_tables:
        lines.append("## Comparison Tables")
        for tbl in n.comparison_tables:
            lines.append(f"### {tbl.title}")
            lines.append("| " + " | ".join(tbl.headers) + " |")
            lines.append("| " + " | ".join("---" for _ in tbl.headers) + " |")
            for row in tbl.rows:
                lines.append("| " + " | ".join(row) + " |")
            lines.append(f"\n**Sources:** {_fmt_sources(tbl.sources)}\n")

    if n.revision_summary:
        lines.append("## Revision Summary")
        lines.extend(f"- {b}" for b in n.revision_summary)
        lines.append("")

    lines.append(f"---\n**Pack Sources:** {_fmt_sources(n.sources)}\n")
    return "\n".join(lines)


def render_diagrams_markdown(pack: StudyPack) -> str:
    lines = [f"# Visual Learning Diagrams — {pack.topic}", ""]
    for d in pack.diagrams:
        lines.extend(
            [
                f"## {d.title} ({d.diagram_type})",
                "",
                "```mermaid",
                d.mermaid_code.strip(),
                "```",
                "",
                f"*{d.caption}*" if d.caption else "",
                f"**Sources:** {_fmt_sources(d.sources)}",
                "",
            ]
        )
    return "\n".join(lines)


def export_study_pack(pack: StudyPack, output_root: Path) -> Path:
    """Save study pack as JSON + Markdown files under output_root/<slug>/."""
    out_dir = output_root / pack.slug
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "study_pack.json").write_text(
        pack.model_dump_json(indent=2), encoding="utf-8"
    )
    (out_dir / "notes.md").write_text(
        render_notes_markdown(pack), encoding="utf-8"
    )
    (out_dir / "diagrams.md").write_text(
        render_diagrams_markdown(pack), encoding="utf-8"
    )
    (out_dir / "cases.json").write_text(
        json.dumps([c.model_dump(mode="json") for c in pack.case_studies], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (out_dir / "flashcards.json").write_text(
        json.dumps([f.model_dump(mode="json") for f in pack.flashcards], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (out_dir / "quiz.json").write_text(
        json.dumps([q.model_dump(mode="json") for q in pack.quiz_questions], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return out_dir

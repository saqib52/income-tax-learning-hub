"""Pakistan Income Tax Learning Lab — Phase 4 Streamlit Dashboard.

Strictly educational learning platform grounded in:
- Income Tax Ordinance, 2001
- Income Tax Rules, 2002
- Withholding Tax Collection & Deduction Card (TY-2027)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tax_lab.config import DATA_DIR, PROCESSED_DIR  # noqa: E402
from tax_lab.dashboard.data_loader import (  # noqa: E402
    load_quality_reports,
    load_rag_chunks,
    load_study_packs,
)
from tax_lab.dashboard.progress_store import (  # noqa: E402
    LearningProgress,
    load_progress,
    save_progress,
)
from tax_lab.learning.exporter import export_study_pack  # noqa: E402
from tax_lab.learning.models import QuestionType, StudyPack  # noqa: E402
from tax_lab.learning.study_pack_builder import generate_study_pack  # noqa: E402
from tax_lab.rag.keyword_index import KeywordBM25Index  # noqa: E402
from tax_lab.rag.qa_engine import answer_question  # noqa: E402
from tax_lab.rag.retriever import HybridRetriever  # noqa: E402
from tax_lab.rag.vector_store import NeonPgVectorStore, NeonVectorConfig  # noqa: E402

LEARNING_DIR = DATA_DIR / "learning"
CHUNKS_PATH = PROCESSED_DIR / "rag_index" / "chunks.jsonl"
PROGRESS_PATH = DATA_DIR / "progress.json"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(env_file)


_load_env()

st.set_page_config(
    page_title="Pakistan Income Tax Learning Lab",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_bm25_index() -> KeywordBM25Index:
    chunks = load_rag_chunks(CHUNKS_PATH)
    return KeywordBM25Index(chunks)


@st.cache_data
def get_quality_reports() -> list[dict]:
    return load_quality_reports(PROCESSED_DIR)


@st.cache_data
def get_study_packs() -> list[StudyPack]:
    return load_study_packs(LEARNING_DIR)


def render_mermaid(code: str, height: int = 380) -> None:
    html = f"""
    <!DOCTYPE html>
    <html>
      <head>
        <meta charset="utf-8" />
        <script type="module">
          import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
          mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
        </script>
      </head>
      <body style="margin:0; padding:12px; background:#ffffff; border-radius:8px;">
        <div class="mermaid">
{code}
        </div>
      </body>
    </html>
    """
    components.html(html, height=height, scrolling=True)


def fmt_source_badges(sources) -> None:
    if not sources:
        st.caption("_No source references attached._")
        return
    parts = []
    for s in sources:
        pg = f"p. {s.page_start}" if s.page_start == s.page_end else f"pp. {s.page_start}-{s.page_end}"
        ty = f" | {s.tax_year}" if s.tax_year else ""
        parts.append(f"`[{s.authority_label}] {s.citation_path} ({pg}{ty})`")
    st.caption(" **Sources:** " + " · ".join(parts))


def get_progress() -> LearningProgress:
    if "progress" not in st.session_state:
        st.session_state["progress"] = load_progress(PROGRESS_PATH)
    return st.session_state["progress"]


def persist_progress(progress: LearningProgress) -> None:
    st.session_state["progress"] = progress
    save_progress(progress, PROGRESS_PATH)


def page_overview(packs: list[StudyPack], progress: LearningProgress) -> None:
    st.title("Pakistan Income Tax Learning Lab")
    st.caption(
        "Personal AI-powered educational platform grounded strictly in your supplied PDFs "
        "(Income Tax Ordinance 2001, Income Tax Rules 2002, and WHT Card TY-2027). "
        "No tax calculators, IRIS integration, or advisory."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Study Packs", len(packs))
    c2.metric("Cases Completed", len(progress.completed_cases))
    c3.metric("Flashcards Mastered", len(progress.mastered_flashcards))
    c4.metric("Quiz Attempts", len(progress.quiz_attempts))

    st.divider()
    st.subheader("Indexed Source Documents (Phase 1 & 2)")
    reports = get_quality_reports()
    if reports:
        rows = [
            {
                "Source ID": r.get("source_id"),
                "Type": r.get("document_type"),
                "Tax Year": r.get("tax_year") or "—",
                "Pages": r.get("total_pages"),
                "Text Pages": r.get("pages_with_text"),
                "Tables": r.get("table_count"),
                "Units": sum((r.get("unit_counts") or {}).values()),
            }
            for r in reports
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info("No Phase 1 quality report found yet.")

    st.subheader("Study Pack Library")
    if packs:
        pack_rows = []
        for p in packs:
            best = progress.best_quiz_score(p.slug)
            pack_rows.append(
                {
                    "Topic": p.topic,
                    "Verified": "Yes" if p.verification.passed else "Needs Review",
                    "Citations": f"{p.verification.valid_references}/{p.verification.total_references_checked}",
                    "Cases": len(p.case_studies),
                    "Flashcards": len(p.flashcards),
                    "Diagrams": len(p.diagrams),
                    "Quiz Qs": len(p.quiz_questions),
                    "Best Quiz": f"{best:.1f}%" if best is not None else "—",
                }
            )
        st.dataframe(pack_rows, use_container_width=True, hide_index=True)
    else:
        st.warning("No study packs found in `data/learning/`. Use 'Generate Study Pack' in the sidebar.")


def page_notes(pack: StudyPack) -> None:
    n = pack.notes
    st.header(n.topic_title)
    st.info(
        f"Verification: **{'Passed' if pack.verification.passed else 'Check Warnings'}** · "
        f"Valid citations: **{pack.verification.valid_references}/{pack.verification.total_references_checked}** · "
        f"Mermaid valid: **{'Yes' if pack.verification.mermaid_valid else 'No'}**"
    )

    tab_en, tab_ur, tab_detail, tab_terms, tab_tables = st.tabs(
        ["Simple English", "اردو وضاحت (Urdu)", "Detailed Legal Notes", "Legal Terminology", "Comparison Tables"]
    )
    with tab_en:
        st.write(n.simple_english_overview)
    with tab_ur:
        st.markdown(f"<div dir='rtl' style='font-size:1.05rem; line-height:1.9;'>{n.urdu_overview}</div>", unsafe_allow_html=True)
    with tab_detail:
        st.write(n.detailed_notes)
        fmt_source_badges(n.sources)
    with tab_terms:
        if n.legal_terminology:
            for t in n.legal_terminology:
                with st.expander(f"**{t.term}**"):
                    st.write(f"**English:** {t.definition_english}")
                    st.markdown(f"<div dir='rtl'><strong>اردو:</strong> {t.definition_urdu}</div>", unsafe_allow_html=True)
                    fmt_source_badges(t.sources)
        else:
            st.caption("No legal terminology entries in this pack.")
    with tab_tables:
        if n.comparison_tables:
            for tbl in n.comparison_tables:
                st.subheader(tbl.title)
                data = [dict(zip(tbl.headers, row)) for row in tbl.rows]
                st.dataframe(data, use_container_width=True, hide_index=True)
                fmt_source_badges(tbl.sources)
        else:
            st.caption("No comparison tables in this pack.")

    st.divider()
    st.subheader("Section-by-Section Analysis")
    for sec in n.section_analyses:
        with st.expander(f"Section {sec.section_number} — {sec.title}", expanded=True):
            st.markdown(f"**Summary:** {sec.summary}")
            st.markdown(f"**Simple English:** {sec.simple_english}")
            st.markdown(f"<div dir='rtl'><strong>اردو وضاحت:</strong> {sec.urdu_explanation}</div>", unsafe_allow_html=True)
            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**Key Conditions**")
                for c in sec.key_conditions:
                    st.markdown(f"- {c}")
            with col_b:
                st.markdown("**Exceptions**")
                for e in sec.exceptions:
                    st.markdown(f"- {e}")
            if sec.example:
                st.success(f"**Example:** {sec.example}")
            fmt_source_badges(sec.sources)

    if n.revision_summary:
        st.subheader("Quick Revision Summary")
        for bullet in n.revision_summary:
            st.markdown(f"- {bullet}")


def page_visuals(pack: StudyPack) -> None:
    st.header(f"Visual Learning — {pack.topic}")
    if not pack.diagrams:
        st.info("No diagrams generated in this study pack.")
        return
    for d in pack.diagrams:
        st.subheader(f"{d.title} ({d.diagram_type})")
        render_mermaid(d.mermaid_code, height=400)
        if d.caption:
            st.caption(d.caption)
        fmt_source_badges(d.sources)
        with st.expander("View Mermaid source"):
            st.code(d.mermaid_code, language="mermaid")
        st.divider()


def page_qa() -> None:
    st.header("AI Q&A Assistant (Hybrid RAG)")
    st.caption("Searches your indexed PDFs and separates `[STATUTORY LAW]` from `[NON-STATUTORY SUMMARY]`.")

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        query = st.text_input(
            "Ask a question",
            placeholder="e.g., Section 153 withholding tax rate  or  Section 11 heads of income",
        )
    with col2:
        top_k = st.slider("Top results", min_value=2, max_value=12, value=6)
    with col3:
        statutory_only = st.checkbox("Statutory law only", value=False)

    col4, col5 = st.columns([2, 1])
    with col4:
        source_filter = st.multiselect(
            "Filter sources (optional)",
            options=["ito-2001", "itr-2002", "wht-card-ty-2027"],
            default=[],
        )
    with col5:
        neon_available = bool(os.getenv("DATABASE_URL", "").strip())
        use_neon = st.checkbox(
            "Use Neon PgVector",
            value=False,
            disabled=not neon_available,
            help="Combines BM25 keyword search with Neon PgVector semantic search (requires DATABASE_URL).",
        )

    if st.button("Search Sources", type="primary") and query.strip():
        kw_index = get_bm25_index()
        vector_store = None
        if use_neon:
            cfg = NeonVectorConfig.from_env()
            if cfg is not None:
                vector_store = NeonPgVectorStore(cfg)

        retriever = HybridRetriever(kw_index, vector_store=vector_store)
        with st.spinner("Retrieving and verifying citations..."):
            ans = answer_question(
                query.strip(),
                retriever,
                top_k=top_k,
                source_ids=set(source_filter) if source_filter else None,
                statutory_only=True if statutory_only else None,
                use_vector=use_neon,
            )

        if ans.verification_passed:
            st.success("Citation verification passed — every cited source matches retrieved chunks.")
        else:
            st.error("Citation verification flagged an issue.")

        st.markdown(ans.answer_text)


def page_cases(pack: StudyPack, progress: LearningProgress) -> None:
    st.header(f"Interactive Case Studies — {pack.topic}")
    if not pack.case_studies:
        st.info("No case studies in this study pack.")
        return

    diff_filter = st.selectbox(
        "Filter by difficulty", options=["all", "beginner", "intermediate", "advanced"]
    )
    cases = [
        c for c in pack.case_studies if diff_filter == "all" or c.difficulty.value == diff_filter
    ]
    for c in cases:
        case_key = f"{pack.slug}:{c.case_id}"
        done = case_key in progress.completed_cases
        badge = "Completed" if done else "In Progress"
        with st.expander(f"[{c.difficulty.value.upper()}] {c.title} — {badge}", expanded=True):
            st.markdown(f"**Scenario:** {c.scenario}")
            st.markdown("**Questions:**")
            for idx, q in enumerate(c.questions, start=1):
                st.markdown(f"{idx}. {q}")

            st.text_area(
                "Your reasoning / attempt (practice before revealing solution):",
                key=f"attempt_{case_key}",
                height=100,
            )

            with st.expander("Reveal Hints"):
                for h in c.hints:
                    st.markdown(f"- {h}")
            with st.expander("Reveal Relevant Legal Provisions"):
                for prov in c.relevant_provisions:
                    st.markdown(f"- `{prov}`")
            with st.expander("Reveal Detailed Solution & Common Mistakes"):
                st.markdown(c.detailed_solution)
                if c.incorrect_approaches:
                    st.warning("**Common Incorrect Approaches:**")
                    for m in c.incorrect_approaches:
                        st.markdown(f"- {m}")
                fmt_source_badges(c.sources)

            if not done:
                if st.button("Mark Case Completed", key=f"done_{case_key}"):
                    progress.mark_case_completed(case_key)
                    persist_progress(progress)
                    st.rerun()


def page_flashcards(pack: StudyPack, progress: LearningProgress) -> None:
    st.header(f"Flashcards & Memorization — {pack.topic}")
    if not pack.flashcards:
        st.info("No flashcards in this study pack.")
        return

    kinds = sorted({fc.kind.value for fc in pack.flashcards})
    kind_filter = st.selectbox("Filter by card type", options=["all"] + kinds)
    cards = [fc for fc in pack.flashcards if kind_filter == "all" or fc.kind.value == kind_filter]
    if not cards:
        st.info("No flashcards match that filter.")
        return

    idx_key = f"fc_idx_{pack.slug}_{kind_filter}"
    flip_key = f"fc_flip_{pack.slug}_{kind_filter}"
    idx = st.session_state.get(idx_key, 0) % len(cards)
    flipped = st.session_state.get(flip_key, False)
    card = cards[idx]
    card_key = f"{pack.slug}:{card.card_id}"

    status = (
        "Mastered"
        if card_key in progress.mastered_flashcards
        else "Needs Review"
        if card_key in progress.review_flashcards
        else "New"
    )
    st.caption(f"Card {idx + 1} of {len(cards)} · Type: `{card.kind.value}` · Status: **{status}**")

    with st.container(border=True):
        if not flipped:
            st.subheader("Question / Prompt")
            st.markdown(f"### {card.front}")
        else:
            st.subheader("Answer")
            st.markdown(card.back)
            if card.mnemonic_or_tip:
                st.info(f"**Memory Tip:** {card.mnemonic_or_tip}")
            fmt_source_badges(card.sources)

    b1, b2, b3, b4, b5 = st.columns(5)
    if b1.button("Previous"):
        st.session_state[idx_key] = (idx - 1) % len(cards)
        st.session_state[flip_key] = False
        st.rerun()
    if b2.button("Flip Card", type="primary"):
        st.session_state[flip_key] = not flipped
        st.rerun()
    if b3.button("Next"):
        st.session_state[idx_key] = (idx + 1) % len(cards)
        st.session_state[flip_key] = False
        st.rerun()
    if b4.button("Mastered"):
        progress.set_flashcard_status(card_key, mastered=True)
        persist_progress(progress)
        st.rerun()
    if b5.button("Needs Review"):
        progress.set_flashcard_status(card_key, mastered=False)
        persist_progress(progress)
        st.rerun()


def page_quiz(pack: StudyPack, progress: LearningProgress) -> None:
    st.header(f"Quiz & Assessment — {pack.topic}")
    if not pack.quiz_questions:
        st.info("No quiz questions in this study pack.")
        return

    mcqs = [q for q in pack.quiz_questions if q.question_type == QuestionType.MCQ and q.options]
    others = [q for q in pack.quiz_questions if q not in mcqs]

    if mcqs:
        st.subheader("Multiple-Choice Questions")
        with st.form(f"quiz_form_{pack.slug}"):
            selections: dict[str, str] = {}
            for i, q in enumerate(mcqs, start=1):
                st.markdown(f"**{i}. ({q.difficulty.value.title()})** {q.prompt}")
                selections[q.question_id] = st.radio(
                    f"Select answer for Q{i}",
                    options=q.options,
                    index=None,
                    key=f"q_{pack.slug}_{q.question_id}",
                    label_visibility="collapsed",
                )
            submitted = st.form_submit_button("Submit Quiz", type="primary")

        if submitted:
            score = 0
            for q in mcqs:
                picked = selections.get(q.question_id)
                is_correct = picked == q.correct_answer
                if is_correct:
                    score += 1
                    st.success(f"Correct: {q.prompt}")
                else:
                    st.error(f"Incorrect: {q.prompt} — Correct answer: **{q.correct_answer}**")
                st.caption(f"Explanation: {q.explanation}")
                fmt_source_badges(q.sources)
            attempt = progress.record_quiz_attempt(pack.slug, score, len(mcqs))
            persist_progress(progress)
            st.metric("Score", f"{attempt.score}/{attempt.total} ({attempt.percentage}%)")

    if others:
        st.subheader("Scenario & Short-Answer Questions")
        for q in others:
            with st.expander(f"[{q.question_type.value.upper()} · {q.difficulty.value}] {q.prompt}"):
                st.text_area("Your answer:", key=f"open_{pack.slug}_{q.question_id}", height=80)
                with st.expander("Reveal Answer & Explanation"):
                    st.markdown(f"**Model Answer:** {q.correct_answer}")
                    st.markdown(f"**Explanation:** {q.explanation}")
                    fmt_source_badges(q.sources)


def page_generate() -> None:
    st.header("Generate New Study Pack")
    st.caption(
        "Creates a verified Phase 3 StudyPack grounded in your indexed PDFs using Gemini (`GOOGLE_API_KEY`)."
    )
    topic = st.text_input("Topic / Chapter title", placeholder="e.g., Withholding Tax - Section 153")
    raw_queries = st.text_area(
        "Targeted retrieval queries (one per line, optional)",
        placeholder="Section 153 payments for goods and services\nWithholding tax rates",
        height=90,
    )
    top_k = st.slider("Chunks per query", min_value=3, max_value=8, value=5)

    if st.button("Generate & Verify Study Pack", type="primary"):
        if not topic.strip():
            st.warning("Please enter a topic title.")
            return
        if not os.getenv("GOOGLE_API_KEY", "").strip():
            st.error("GOOGLE_API_KEY is not set in `.env`.")
            return

        queries = [q.strip() for q in raw_queries.splitlines() if q.strip()] or [topic.strip()]
        retriever = HybridRetriever(get_bm25_index())
        seen: set[str] = set()
        hits = []
        for q in queries:
            for h in retriever.retrieve(q, top_k=top_k, statutory_only=True, use_vector=False):
                if h.chunk.chunk_id not in seen:
                    seen.add(h.chunk.chunk_id)
                    hits.append(h)

        with st.spinner(f"Generating study pack from {len(hits)} retrieved statutory chunks..."):
            try:
                pack = generate_study_pack(topic.strip(), hits)
                out_dir = export_study_pack(pack, LEARNING_DIR)
                get_study_packs.clear()
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not generate study pack right now: {exc}")
                return

        st.success(
            f"Saved to `{out_dir}` · Verification: `passed={pack.verification.passed}` "
            f"({pack.verification.valid_references}/{pack.verification.total_references_checked} citations)."
        )
        st.rerun()


def main() -> None:
    packs = get_study_packs()
    progress = get_progress()

    with st.sidebar:
        st.title("Tax Learning Lab")
        st.caption("Educational Use Only")
        view = st.radio(
            "Navigate",
            options=[
                "Overview & Progress",
                "Chapter & Topic Notes",
                "Visual Learning",
                "AI Q&A Assistant",
                "Case Study Practice",
                "Flashcards",
                "Quiz & Assessment",
                "Generate Study Pack",
            ],
        )

        selected_pack: StudyPack | None = None
        if packs:
            st.divider()
            labels = [p.topic for p in packs]
            chosen = st.selectbox("Active Study Pack", options=labels, index=0)
            selected_pack = next(p for p in packs if p.topic == chosen)
            best = progress.best_quiz_score(selected_pack.slug)
            st.caption(
                f"Best quiz: **{f'{best:.1f}%' if best is not None else '—'}** · "
                f"Mastered cards: **{len(progress.mastered_flashcards)}**"
            )

    if view == "Overview & Progress":
        page_overview(packs, progress)
    elif view == "AI Q&A Assistant":
        page_qa()
    elif view == "Generate Study Pack":
        page_generate()
    elif selected_pack is None:
        st.warning("No study packs available yet. Open **Generate Study Pack** first.")
    elif view == "Chapter & Topic Notes":
        page_notes(selected_pack)
    elif view == "Visual Learning":
        page_visuals(selected_pack)
    elif view == "Case Study Practice":
        page_cases(selected_pack, progress)
    elif view == "Flashcards":
        page_flashcards(selected_pack, progress)
    elif view == "Quiz & Assessment":
        page_quiz(selected_pack, progress)


if __name__ == "__main__":
    main()

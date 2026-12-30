"use client";

import { useEffect, useState } from "react";
import { usePackContext } from "@/components/PackContext";
import { SourceBadgeList } from "@/components/SourceBadge";
import { api } from "@/lib/api";
import type { StudyPack } from "@/lib/types";
import { ChevronLeft, ChevronRight, RotateCw } from "lucide-react";

export default function FlashcardsPage() {
  const { activeSlug } = usePackContext();
  const [pack, setPack] = useState<StudyPack | null>(null);
  const [mastered, setMastered] = useState<string[]>([]);
  const [review, setReview] = useState<string[]>([]);
  const [kindFilter, setKindFilter] = useState("all");
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);

  useEffect(() => {
    if (!activeSlug) return;
    api.getPack(activeSlug).then((p) => {
      setPack(p);
      setIndex(0);
      setFlipped(false);
    }).catch(() => setPack(null));
    api.getProgress().then((pr) => {
      setMastered(pr.mastered_flashcards);
      setReview(pr.review_flashcards);
    }).catch(() => {});
  }, [activeSlug]);

  if (!pack) {
    return <p className="text-sm text-slate-500">Select a study pack to review flashcards.</p>;
  }

  const kinds = Array.from(new Set(pack.flashcards.map((f) => f.kind)));
  const cards = pack.flashcards.filter((f) => kindFilter === "all" || f.kind === kindFilter);
  const safeIdx = cards.length > 0 ? index % cards.length : 0;
  const card = cards[safeIdx];
  const cardKey = card ? `${pack.slug}:${card.card_id}` : "";
  const status = mastered.includes(cardKey)
    ? "Mastered"
    : review.includes(cardKey)
    ? "Needs Review"
    : "New";

  async function setStatus(isMastered: boolean) {
    if (!cardKey) return;
    const pr = await api.setFlashcardStatus(cardKey, isMastered);
    setMastered(pr.mastered_flashcards);
    setReview(pr.review_flashcards);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Flashcards & Memorization</h1>
        <select
          value={kindFilter}
          onChange={(e) => {
            setKindFilter(e.target.value);
            setIndex(0);
            setFlipped(false);
          }}
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm sm:w-auto sm:py-1.5"
        >
          <option value="all">All types</option>
          {kinds.map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
      </div>

      {card ? (
        <>
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Card {safeIdx + 1} of {cards.length} · Type: <code className="rounded bg-slate-100 px-1.5 py-0.5">{card.kind}</code></span>
            <span className={`rounded-full px-2.5 py-0.5 font-medium ${
              status === "Mastered"
                ? "bg-emerald-100 text-emerald-800"
                : status === "Needs Review"
                ? "bg-amber-100 text-amber-800"
                : "bg-slate-100 text-slate-600"
            }`}>
              {status}
            </span>
          </div>

          <div
            onClick={() => setFlipped((f) => !f)}
            className="min-h-[210px] cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-brand-600 sm:min-h-[260px] sm:p-8"
          >
            {!flipped ? (
              <div className="flex h-full flex-col justify-center">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-brand-600">Front · Tap to flip</p>
                <p className="text-lg font-semibold text-slate-900 sm:text-2xl">{card.front}</p>
              </div>
            ) : (
              <div className="space-y-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Answer</p>
                <p className="text-base leading-relaxed text-slate-800 sm:text-lg">{card.back}</p>
                {card.mnemonic_or_tip && (
                  <div className="rounded-lg border border-brand-100 bg-brand-50 p-3 text-sm text-brand-900">
                    <strong>Memory Tip:</strong> {card.mnemonic_or_tip}
                  </div>
                )}
                <SourceBadgeList sources={card.sources} />
              </div>
            )}
          </div>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="grid grid-cols-3 gap-2 sm:flex">
              <button
                onClick={() => { setIndex((i) => (i - 1 + cards.length) % cards.length); setFlipped(false); }}
                className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm hover:bg-slate-50 sm:py-2"
              >
                <ChevronLeft className="h-4 w-4" /> Prev
              </button>
              <button
                onClick={() => setFlipped((f) => !f)}
                className="inline-flex items-center justify-center gap-1 rounded-lg bg-brand-600 px-3 py-2.5 text-sm font-medium text-white hover:bg-brand-700 sm:px-4 sm:py-2"
              >
                <RotateCw className="h-4 w-4" /> Flip
              </button>
              <button
                onClick={() => { setIndex((i) => (i + 1) % cards.length); setFlipped(false); }}
                className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm hover:bg-slate-50 sm:py-2"
              >
                Next <ChevronRight className="h-4 w-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2 sm:flex">
              <button
                onClick={() => void setStatus(true)}
                className="rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2.5 text-sm font-medium text-emerald-800 hover:bg-emerald-100 sm:py-2"
              >
                Mastered
              </button>
              <button
                onClick={() => void setStatus(false)}
                className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2.5 text-sm font-medium text-amber-800 hover:bg-amber-100 sm:py-2"
              >
                Needs Review
              </button>
            </div>
          </div>
        </>
      ) : (
        <p className="text-sm text-slate-500">No flashcards match this filter.</p>
      )}
    </div>
  );
}

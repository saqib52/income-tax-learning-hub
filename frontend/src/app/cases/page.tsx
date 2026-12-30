"use client";

import { useEffect, useState } from "react";
import { usePackContext } from "@/components/PackContext";
import { SourceBadgeList } from "@/components/SourceBadge";
import { api } from "@/lib/api";
import type { StudyPack } from "@/lib/types";
import { CheckCircle2 } from "lucide-react";

export default function CasesPage() {
  const { activeSlug } = usePackContext();
  const [pack, setPack] = useState<StudyPack | null>(null);
  const [completed, setCompleted] = useState<string[]>([]);
  const [filter, setFilter] = useState<string>("all");

  useEffect(() => {
    if (!activeSlug) return;
    api.getPack(activeSlug).then(setPack).catch(() => setPack(null));
    api.getProgress().then((p) => setCompleted(p.completed_cases)).catch(() => {});
  }, [activeSlug]);

  async function markDone(caseKey: string) {
    const updated = await api.completeCase(caseKey);
    setCompleted(updated.completed_cases);
  }

  if (!pack) {
    return <p className="text-sm text-slate-500">Select a study pack to practice case studies.</p>;
  }

  const cases = pack.case_studies.filter(
    (c) => filter === "all" || c.difficulty === filter
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Case Study Practice</h1>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm sm:w-auto sm:py-1.5"
        >
          <option value="all">All difficulties</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
      </div>

      {cases.map((c) => {
        const key = `${pack.slug}:${c.case_id}`;
        const isDone = completed.includes(key);
        return (
          <div key={c.case_id} className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-brand-100 px-2.5 py-0.5 text-xs font-semibold uppercase text-brand-700">
                  {c.difficulty}
                </span>
                <h2 className="text-base font-semibold text-slate-900 sm:text-lg">{c.title}</h2>
              </div>
              {isDone && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Completed
                </span>
              )}
            </div>

            <p className="text-sm leading-relaxed text-slate-700"><strong>Scenario:</strong> {c.scenario}</p>
            <div>
              <p className="text-sm font-semibold text-slate-900">Questions:</p>
              <ol className="mt-1 list-decimal space-y-1 pl-5 text-sm text-slate-700">
                {c.questions.map((q, i) => <li key={i}>{q}</li>)}
              </ol>
            </div>

            <textarea
              placeholder="Write your own reasoning before revealing hints or the solution…"
              className="w-full rounded-lg border border-slate-300 p-3 text-sm focus:border-brand-600 focus:outline-none"
              rows={3}
            />

            <details className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <summary className="cursor-pointer text-sm font-medium text-slate-700">Reveal Hints</summary>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
                {c.hints.map((h, i) => <li key={i}>{h}</li>)}
              </ul>
            </details>

            <details className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <summary className="cursor-pointer text-sm font-medium text-slate-700">Reveal Relevant Provisions</summary>
              <div className="mt-2 flex flex-wrap gap-2">
                {c.relevant_provisions.map((p, i) => (
                  <span key={i} className="rounded bg-white px-2 py-0.5 font-mono text-xs border border-slate-200">
                    {p}
                  </span>
                ))}
              </div>
            </details>

            <details className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
              <summary className="cursor-pointer text-sm font-medium text-emerald-900">
                Reveal Detailed Solution & Common Mistakes
              </summary>
              <p className="mt-2 whitespace-pre-line text-sm text-slate-800">{c.detailed_solution}</p>
              {c.incorrect_approaches.length > 0 && (
                <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3">
                  <p className="text-xs font-semibold uppercase text-amber-800">Common Incorrect Approaches</p>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-amber-900">
                    {c.incorrect_approaches.map((m, i) => <li key={i}>{m}</li>)}
                  </ul>
                </div>
              )}
              <SourceBadgeList sources={c.sources} />
            </details>

            {!isDone && (
              <button
                onClick={() => void markDone(key)}
                className="w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700 sm:w-auto sm:py-2"
              >
                Mark Case Completed
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}

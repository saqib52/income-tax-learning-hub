"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { OverviewResponse } from "@/lib/types";
import { BookOpen, CheckCircle2, Database, Layers, Sparkles } from "lucide-react";

export default function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getOverview()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load overview"));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-amber-900">
        <h2 className="text-lg font-semibold">FastAPI Backend Not Reachable</h2>
        <p className="mt-1 text-sm">{error}</p>
        <pre className="mt-3 rounded bg-amber-100 px-3 py-2 text-xs">
          uvicorn tax_lab.api.main:app --app-dir src --reload --port 8000
        </pre>
      </div>
    );
  }

  if (!data) {
    return <p className="text-sm text-slate-500">Loading dashboard overview…</p>;
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Pakistan Income Tax Learning Lab
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Grounded strictly in Income Tax Ordinance 2001, Income Tax Rules 2002, and WHT Card TY-2027. Educational use only.
          </p>
        </div>
        <Link
          href="/generate"
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-brand-700 sm:w-auto sm:py-2"
        >
          <Sparkles className="h-4 w-4" />
          New Study Pack
        </Link>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label="Study Packs" value={data.stats.total_packs} icon={BookOpen} />
        <StatCard label="Cases Completed" value={data.stats.completed_cases} icon={CheckCircle2} />
        <StatCard label="Cards Mastered" value={data.stats.mastered_flashcards} icon={Layers} />
        <StatCard label="Indexed Chunks" value={data.stats.total_chunks} icon={Database} />
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-slate-900">Study Pack Library</h2>
        {data.packs.length === 0 ? (
          <p className="text-sm text-slate-500">
            No study packs yet. Create one in <Link className="text-brand-600 underline" href="/generate">Generate Pack</Link>.
          </p>
        ) : (
          <div className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
            <table className="w-full min-w-[560px] text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Topic</th>
                  <th className="py-2 pr-4">Verified</th>
                  <th className="py-2 pr-4">Citations</th>
                  <th className="py-2 pr-4">Cases</th>
                  <th className="py-2 pr-4">Cards</th>
                  <th className="py-2 pr-4">Quiz Qs</th>
                  <th className="py-2">Best Quiz</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.packs.map((p) => (
                  <tr key={p.slug}>
                    <td className="py-3 pr-4 font-medium text-slate-900">{p.topic}</td>
                    <td className="py-3 pr-4">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                          p.verification_passed
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {p.verification_passed ? "Passed" : "Review"}
                      </span>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">
                      {p.valid_references}/{p.total_references_checked}
                    </td>
                    <td className="py-3 pr-4">{p.case_count}</td>
                    <td className="py-3 pr-4">{p.flashcard_count}</td>
                    <td className="py-3 pr-4">{p.quiz_count}</td>
                    <td className="py-3 font-medium">
                      {p.best_quiz_score != null ? `${p.best_quiz_score.toFixed(1)}%` : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <h2 className="mb-4 text-lg font-semibold text-slate-900">Source Documents</h2>
        <div className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
          <table className="w-full min-w-[480px] text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Source ID</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Tax Year</th>
                <th className="py-2 pr-4">Pages</th>
                <th className="py-2 pr-4">Tables</th>
                <th className="py-2">Units</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.sources.map((s) => (
                <tr key={s.source_id}>
                  <td className="py-3 pr-4 font-mono text-xs font-semibold text-brand-700">{s.source_id}</td>
                  <td className="py-3 pr-4">{s.document_type}</td>
                  <td className="py-3 pr-4">{s.tax_year || "—"}</td>
                  <td className="py-3 pr-4">{s.total_pages}</td>
                  <td className="py-3 pr-4">{s.table_count}</td>
                  <td className="py-3">{s.unit_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-4 flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-600">
          <span>
            Neon PgVector:{" "}
            <strong className={data.neon_configured ? "text-emerald-700" : "text-slate-500"}>
              {data.neon_configured ? "Configured" : "Not configured"}
            </strong>
          </span>
          <span>·</span>
          <span>
            Gemini LLM:{" "}
            <strong className={data.gemini_configured ? "text-emerald-700" : "text-slate-500"}>
              {data.gemini_configured ? "Configured" : "Not configured"}
            </strong>
          </span>
        </div>
      </section>
    </div>
  );
}

function StatCard({
  label,
  value,
  icon: Icon,
}: {
  label: string;
  value: number;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
      <div className="flex items-center justify-between gap-2 text-slate-500">
        <span className="text-[11px] font-medium uppercase tracking-wide sm:text-xs">{label}</span>
        <Icon className="h-4 w-4 shrink-0 text-brand-600" />
      </div>
      <p className="mt-2 text-xl font-bold text-slate-900 sm:text-2xl">{value.toLocaleString()}</p>
    </div>
  );
}

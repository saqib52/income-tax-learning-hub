"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { GroundedAnswer } from "@/lib/types";
import { Search, ShieldCheck, Info } from "lucide-react";

export default function QAPage() {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(6);
  const [statutoryOnly, setStatutoryOnly] = useState(false);
  const [useNeon, setUseNeon] = useState(false);
  const [result, setResult] = useState<GroundedAnswer | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.askQuestion({
        query: query.trim(),
        top_k: topK,
        source_ids: [],
        statutory_only: statutoryOnly,
        use_neon: useNeon,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">AI Q&A Assistant (Hybrid RAG)</h1>
        <p className="mt-1 text-sm text-slate-600">
          Searches your indexed PDFs and strictly separates <strong>[STATUTORY LAW]</strong> from <strong>[NON-STATUTORY SUMMARY]</strong>.
        </p>
      </div>

      <form onSubmit={handleSearch} className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., Section 153 withholding tax rate"
            className="w-full flex-1 rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-600 focus:outline-none sm:py-2"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50 sm:w-auto sm:py-2"
          >
            <Search className="h-4 w-4" />
            {loading ? "Searching…" : "Search"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-x-5 gap-y-2.5 text-sm text-slate-700">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={statutoryOnly} onChange={(e) => setStatutoryOnly(e.target.checked)} />
            Statutory law only
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={useNeon} onChange={(e) => setUseNeon(e.target.checked)} />
            Use Neon PgVector (hybrid)
          </label>
          <label className="flex items-center gap-2">
            Top K:
            <select
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
              className="rounded border border-slate-300 px-2 py-0.5 text-xs"
            >
              {[3, 5, 6, 8, 10].map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>
        </div>
      </form>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</div>
      )}

      {result && (
        <div className="space-y-4">
          <div className={`rounded-lg border px-4 py-2 text-xs font-medium ${
            result.verification_passed
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-red-200 bg-red-50 text-red-800"
          }`}>
            Citation verification: {result.verification_passed ? "Passed" : "Flagged"}
          </div>

          {result.statutory_citations.length > 0 && (
            <section className="space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-semibold uppercase text-emerald-800">
                <ShieldCheck className="h-4 w-4" /> Statutory Law Citations
              </h2>
              {result.statutory_citations.map((c) => (
                <div key={c.chunk_id} className="rounded-xl border border-emerald-200 bg-white p-4 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-mono font-semibold text-emerald-800">{c.citation_path}</span>
                    <span className="text-slate-500">p. {c.page_start}{c.page_end !== c.page_start ? `-${c.page_end}` : ""}{c.tax_year ? ` · ${c.tax_year}` : ""}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{c.excerpt}</p>
                </div>
              ))}
            </section>
          )}

          {result.non_statutory_citations.length > 0 && (
            <section className="space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-semibold uppercase text-amber-800">
                <Info className="h-4 w-4" /> Non-Statutory Reference Summaries
              </h2>
              {result.non_statutory_citations.map((c) => (
                <div key={c.chunk_id} className="rounded-xl border border-amber-200 bg-white p-4 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-mono font-semibold text-amber-800">{c.citation_path}</span>
                    <span className="text-slate-500">p. {c.page_start}{c.page_end !== c.page_start ? `-${c.page_end}` : ""}{c.tax_year ? ` · ${c.tax_year}` : ""}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{c.excerpt}</p>
                </div>
              ))}
            </section>
          )}

          {result.warnings.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <ul className="list-disc space-y-1 pl-4">
                {result.warnings.map((w, i) => <li key={i}>{w}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

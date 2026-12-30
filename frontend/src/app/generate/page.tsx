"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { usePackContext } from "@/components/PackContext";
import { api } from "@/lib/api";
import { Sparkles } from "lucide-react";

export default function GeneratePage() {
  const router = useRouter();
  const { refreshPacks } = usePackContext();
  const [topic, setTopic] = useState("");
  const [rawQueries, setRawQueries] = useState("");
  const [topK, setTopK] = useState(3);
  const [statutoryOnly, setStatutoryOnly] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!topic.trim()) return;
    setLoading(true);
    setError(null);
    setSuccess(null);
    try {
      const queries = rawQueries
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      const pack = await api.generatePack({
        topic: topic.trim(),
        queries,
        top_k: topK,
        statutory_only: statutoryOnly,
      });
      await refreshPacks(pack.slug);
      setSuccess(
        `Generated "${pack.topic}" · Verified: ${pack.verification.passed ? "Yes" : "Review"} (${pack.verification.valid_references}/${pack.verification.total_references_checked} citations).`
      );
      setTimeout(() => router.push("/notes"), 1000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate study pack.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Generate New Study Pack</h1>
        <p className="mt-1 text-sm text-slate-600">
          Pulls balanced sources from <strong>ITO 2001</strong>, <strong>ITR 2002</strong>, and <strong>KPMG / WHT Card (TY-2027)</strong> — clearly tagging statutory law vs. summary rates.
        </p>
      </div>

      <form onSubmit={handleGenerate} className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">Topic / Chapter Title</label>
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g., Income from Property - Section 15"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">
            Targeted retrieval queries (optional, one per line)
          </label>
          <textarea
            value={rawQueries}
            onChange={(e) => setRawQueries(e.target.value)}
            placeholder={"Section 15 income from property\nSection 15A deductions"}
            rows={3}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
          />
        </div>

        <div className="flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-center sm:gap-8">
          <div className="w-full sm:w-auto">
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Chunks per source per query: <strong>{topK}</strong>
            </label>
            <input
              type="range"
              min={2}
              max={6}
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
              className="w-full sm:w-60"
            />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={statutoryOnly}
              onChange={(e) => setStatutoryOnly(e.target.checked)}
            />
            Statutory law only (exclude KPMG / WHT Card)
          </label>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50 sm:w-auto"
        >
          <Sparkles className="h-4 w-4" />
          {loading ? "Generating & Verifying…" : "Generate & Verify Study Pack"}
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</div>
      )}
      {success && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">{success}</div>
      )}
    </div>
  );
}

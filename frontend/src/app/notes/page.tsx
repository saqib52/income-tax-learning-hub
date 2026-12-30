"use client";

import { useEffect, useState } from "react";
import { usePackContext } from "@/components/PackContext";
import { SourceBadgeList } from "@/components/SourceBadge";
import { api } from "@/lib/api";
import type { StudyPack } from "@/lib/types";

type TabKey = "simple" | "urdu" | "detailed" | "terms" | "tables";

export default function NotesPage() {
  const { activeSlug } = usePackContext();
  const [pack, setPack] = useState<StudyPack | null>(null);
  const [tab, setTab] = useState<TabKey>("simple");

  useEffect(() => {
    if (!activeSlug) return;
    api.getPack(activeSlug).then(setPack).catch(() => setPack(null));
  }, [activeSlug]);

  if (!pack) {
    return <p className="text-sm text-slate-500">Select or generate a study pack to view notes.</p>;
  }

  const n = pack.notes;
  const tabs: { key: TabKey; label: string }[] = [
    { key: "simple", label: "Simple English" },
    { key: "urdu", label: "اردو وضاحت" },
    { key: "detailed", label: "Detailed Legal Notes" },
    { key: "terms", label: "Legal Terminology" },
    { key: "tables", label: "Comparison Tables" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">{n.topic_title}</h1>
        <p className="mt-1 text-xs text-slate-500">
          Verification:{" "}
          <strong className={pack.verification.passed ? "text-emerald-700" : "text-amber-700"}>
            {pack.verification.passed ? "Passed" : "Check Warnings"}
          </strong>{" "}
          · Citations: {pack.verification.valid_references}/{pack.verification.total_references_checked}
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex gap-1.5 overflow-x-auto border-b border-slate-200 p-2 sm:flex-wrap">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium transition sm:text-sm ${
                tab === t.key
                  ? "bg-brand-600 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="p-4 sm:p-6">
          {tab === "simple" && <p className="leading-relaxed text-slate-700">{n.simple_english_overview}</p>}
          {tab === "urdu" && <p className="font-urdu-rtl text-lg text-slate-800">{n.urdu_overview}</p>}
          {tab === "detailed" && (
            <div>
              <p className="whitespace-pre-line leading-relaxed text-slate-700">{n.detailed_notes}</p>
              <SourceBadgeList sources={n.sources} />
            </div>
          )}
          {tab === "terms" && (
            <div className="space-y-4">
              {n.legal_terminology.map((term, i) => (
                <div key={i} className="rounded-lg border border-slate-200 p-4">
                  <h3 className="font-semibold text-brand-700">{term.term}</h3>
                  <p className="mt-1 text-sm text-slate-700">{term.definition_english}</p>
                  <p className="font-urdu-rtl mt-2 text-base text-slate-800">{term.definition_urdu}</p>
                  <SourceBadgeList sources={term.sources} />
                </div>
              ))}
            </div>
          )}
          {tab === "tables" && (
            <div className="space-y-6">
              {n.comparison_tables.map((tbl, i) => (
                <div key={i}>
                  <h3 className="mb-2 font-semibold text-slate-900">{tbl.title}</h3>
                  <div className="overflow-x-auto rounded-lg border border-slate-200">
                    <table className="w-full text-left text-sm">
                      <thead className="bg-slate-50 text-xs uppercase text-slate-600">
                        <tr>
                          {tbl.headers.map((h, hi) => (
                            <th key={hi} className="px-4 py-2">{h}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {tbl.rows.map((row, ri) => (
                          <tr key={ri}>
                            {row.map((cell, ci) => (
                              <td key={ci} className="px-4 py-2 text-slate-700">{cell}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <SourceBadgeList sources={tbl.sources} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold text-slate-900">Section-by-Section Analysis</h2>
        {n.section_analyses.map((sec, idx) => (
          <div key={idx} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
            <h3 className="text-lg font-semibold text-brand-700">
              Section {sec.section_number} — {sec.title}
            </h3>
            <p className="mt-2 text-sm text-slate-700"><strong>Summary:</strong> {sec.summary}</p>
            <p className="mt-2 text-sm text-slate-700"><strong>Simple English:</strong> {sec.simple_english}</p>
            <p className="font-urdu-rtl mt-3 rounded-lg bg-slate-50 p-3 text-base text-slate-800">
              {sec.urdu_explanation}
            </p>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-4">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-500">Key Conditions</h4>
                <ul className="list-disc space-y-1 pl-4 text-sm text-slate-700">
                  {sec.key_conditions.map((c, ci) => <li key={ci}>{c}</li>)}
                </ul>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-4">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-500">Exceptions</h4>
                <ul className="list-disc space-y-1 pl-4 text-sm text-slate-700">
                  {sec.exceptions.map((e, ei) => <li key={ei}>{e}</li>)}
                </ul>
              </div>
            </div>
            {sec.example && (
              <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
                <strong>Example:</strong> {sec.example}
              </div>
            )}
            <SourceBadgeList sources={sec.sources} />
          </div>
        ))}
      </section>

      {n.revision_summary.length > 0 && (
        <section className="rounded-xl border border-brand-100 bg-brand-50 p-6">
          <h2 className="mb-2 font-semibold text-brand-900">Quick Revision Summary</h2>
          <ul className="list-disc space-y-1 pl-5 text-sm text-brand-900">
            {n.revision_summary.map((b, i) => <li key={i}>{b}</li>)}
          </ul>
        </section>
      )}
    </div>
  );
}

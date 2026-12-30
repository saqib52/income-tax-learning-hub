"use client";

import { useEffect, useState } from "react";
import { usePackContext } from "@/components/PackContext";
import { MermaidChart } from "@/components/MermaidChart";
import { SourceBadgeList } from "@/components/SourceBadge";
import { api } from "@/lib/api";
import type { StudyPack } from "@/lib/types";

export default function VisualsPage() {
  const { activeSlug } = usePackContext();
  const [pack, setPack] = useState<StudyPack | null>(null);

  useEffect(() => {
    if (!activeSlug) return;
    api.getPack(activeSlug).then(setPack).catch(() => setPack(null));
  }, [activeSlug]);

  if (!pack) {
    return <p className="text-sm text-slate-500">Select a study pack to view Mermaid diagrams.</p>;
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Visual Learning — {pack.topic}</h1>
      {pack.diagrams.length === 0 ? (
        <p className="text-sm text-slate-500">No diagrams in this study pack.</p>
      ) : (
        pack.diagrams.map((d) => (
          <div key={d.diagram_id} className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-900 sm:text-lg">{d.title}</h2>
              <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700">
                {d.diagram_type}
              </span>
            </div>
            <MermaidChart code={d.mermaid_code} />
            {d.caption && <p className="text-sm text-slate-600">{d.caption}</p>}
            <SourceBadgeList sources={d.sources} />
            <details className="pt-2">
              <summary className="cursor-pointer text-xs font-medium text-slate-500 hover:text-slate-800">
                View Mermaid source
              </summary>
              <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
                {d.mermaid_code}
              </pre>
            </details>
          </div>
        ))
      )}
    </div>
  );
}

"use client";

import type { SourceRef } from "@/lib/types";
import { ShieldCheck, Info } from "lucide-react";

export function SourceBadgeList({ sources }: { sources: SourceRef[] }) {
  if (!sources || sources.length === 0) {
    return <p className="text-xs italic text-slate-400">No source references attached.</p>;
  }

  return (
    <div className="flex flex-wrap gap-2 pt-2">
      {sources.map((s, idx) => {
        const isLaw = s.authority_label === "STATUTORY LAW";
        const pages =
          s.page_start === s.page_end
            ? `p. ${s.page_start}`
            : `pp. ${s.page_start}-${s.page_end}`;
        return (
          <span
            key={`${s.chunk_id}-${idx}`}
            className={`inline-flex max-w-full flex-wrap items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium sm:text-xs ${
              isLaw
                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                : "border-amber-200 bg-amber-50 text-amber-800"
            }`}
          >
            {isLaw ? <ShieldCheck className="h-3.5 w-3.5 shrink-0" /> : <Info className="h-3.5 w-3.5 shrink-0" />}
            <span>{s.authority_label}</span>
            <span className="opacity-60">·</span>
            <span className="break-all font-mono sm:break-normal">{s.citation_path}</span>
            <span className="opacity-60">({pages}{s.tax_year ? `, ${s.tax_year}` : ""})</span>
          </span>
        );
      })}
    </div>
  );
}

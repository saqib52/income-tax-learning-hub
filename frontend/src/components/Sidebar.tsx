"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  Briefcase,
  GitBranch,
  GraduationCap,
  HelpCircle,
  LayoutDashboard,
  Layers,
  Lock,
  Sparkles,
} from "lucide-react";
import { useAuth } from "./AuthGate";
import { usePackContext } from "./PackContext";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/notes", label: "Chapter Notes", icon: BookOpen },
  { href: "/visuals", label: "Visual Diagrams", icon: GitBranch },
  { href: "/cases", label: "Case Studies", icon: Briefcase },
  { href: "/flashcards", label: "Flashcards", icon: Layers },
  { href: "/quiz", label: "Quiz & Tests", icon: GraduationCap },
  { href: "/qa", label: "AI Q&A Search", icon: HelpCircle },
  { href: "/generate", label: "Generate Pack", icon: Sparkles },
];

export function Sidebar() {
  const pathname = usePathname();
  const { packs, activeSlug, setActiveSlug, error } = usePackContext();
  const { authRequired, lockApp } = useAuth();

  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-slate-200 bg-white">
      <div className="border-b border-slate-200 px-5 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white font-bold">
            IT
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-900">Tax Learning Lab</h1>
            <p className="text-xs text-slate-500">Pakistan Income Tax · Educational</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                active
                  ? "bg-brand-50 text-brand-700"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-slate-200 p-4">
        <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500">
          Active Study Pack
        </label>
        {packs.length > 0 ? (
          <select
            value={activeSlug}
            onChange={(e) => setActiveSlug(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs font-medium text-slate-800 focus:border-brand-600 focus:outline-none"
          >
            {packs.map((p) => (
              <option key={p.slug} value={p.slug}>
                {p.topic}
              </option>
            ))}
          </select>
        ) : (
          <p className="text-xs text-slate-400">
            {error ? "Backend offline" : "No study packs yet"}
          </p>
        )}

        {authRequired && (
          <button
            onClick={lockApp}
            className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
          >
            <Lock className="h-3.5 w-3.5" />
            Lock Hub
          </button>
        )}
      </div>
    </aside>
  );
}

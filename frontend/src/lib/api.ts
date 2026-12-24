import type {
  GroundedAnswer,
  LearningProgress,
  OverviewResponse,
  PackSummary,
  StudyPack,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => apiFetch<OverviewResponse>("/api/overview"),
  listPacks: () => apiFetch<PackSummary[]>("/api/packs"),
  getPack: (slug: string) => apiFetch<StudyPack>(`/api/packs/${encodeURIComponent(slug)}`),
  generatePack: (payload: {
    topic: string;
    queries: string[];
    top_k: number;
    statutory_only: boolean;
  }) =>
    apiFetch<StudyPack>("/api/packs/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  askQuestion: (payload: {
    query: string;
    top_k: number;
    source_ids: string[];
    statutory_only: boolean;
    use_neon: boolean;
  }) =>
    apiFetch<GroundedAnswer>("/api/qa", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getProgress: () => apiFetch<LearningProgress>("/api/progress"),
  completeCase: (case_key: string) =>
    apiFetch<LearningProgress>("/api/progress/case", {
      method: "POST",
      body: JSON.stringify({ case_key }),
    }),
  setFlashcardStatus: (card_key: string, mastered: boolean) =>
    apiFetch<LearningProgress>("/api/progress/flashcard", {
      method: "POST",
      body: JSON.stringify({ card_key, mastered }),
    }),
  submitQuiz: (slug: string, score: number, total: number) =>
    apiFetch<{ attempt: unknown; best_score: number; progress: LearningProgress }>(
      "/api/progress/quiz",
      {
        method: "POST",
        body: JSON.stringify({ slug, score, total }),
      }
    ),
};

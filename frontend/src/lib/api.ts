import type {
  GroundedAnswer,
  LearningProgress,
  OverviewResponse,
  PackSummary,
  StudyPack,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

const ACCESS_KEY_STORAGE = "tax_lab_access_key";

export function getStoredAccessKey(): string {
  if (typeof window === "undefined") return "";
  return window.localStorage.getItem(ACCESS_KEY_STORAGE) || "";
}

export function setStoredAccessKey(key: string): void {
  if (typeof window === "undefined") return;
  if (key.trim()) {
    window.localStorage.setItem(ACCESS_KEY_STORAGE, key.trim());
  } else {
    window.localStorage.removeItem(ACCESS_KEY_STORAGE);
  }
}

export interface HealthResponse {
  status: string;
  chunk_count: number;
  neon_configured: boolean;
  gemini_configured: boolean;
  auth_required: boolean;
  persistent_storage: string;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const accessKey = getStoredAccessKey();
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(accessKey ? { "X-Access-Key": accessKey } : {}),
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
  getHealth: () => apiFetch<HealthResponse>("/api/health"),
  verifyAccessKey: (access_key: string) =>
    apiFetch<{ valid: boolean; auth_required: boolean }>("/api/auth/verify", {
      method: "POST",
      body: JSON.stringify({ access_key }),
    }),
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

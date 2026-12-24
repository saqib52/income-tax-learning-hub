"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { PackSummary } from "@/lib/types";

interface PackContextValue {
  packs: PackSummary[];
  activeSlug: string;
  setActiveSlug: (slug: string) => void;
  refreshPacks: (selectSlug?: string) => Promise<void>;
  loading: boolean;
  error: string | null;
}

const PackContext = createContext<PackContextValue | null>(null);

export function PackProvider({ children }: { children: React.ReactNode }) {
  const [packs, setPacks] = useState<PackSummary[]>([]);
  const [activeSlug, setActiveSlug] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refreshPacks = useCallback(async (selectSlug?: string) => {
    try {
      setError(null);
      const list = await api.listPacks();
      setPacks(list);
      if (selectSlug && list.some((p) => p.slug === selectSlug)) {
        setActiveSlug(selectSlug);
      } else if (list.length > 0) {
        setActiveSlug((prev) =>
          prev && list.some((p) => p.slug === prev) ? prev : list[0].slug
        );
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Cannot reach FastAPI backend at http://127.0.0.1:8000"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshPacks();
  }, [refreshPacks]);

  return (
    <PackContext.Provider
      value={{ packs, activeSlug, setActiveSlug, refreshPacks, loading, error }}
    >
      {children}
    </PackContext.Provider>
  );
}

export function usePackContext() {
  const ctx = useContext(PackContext);
  if (!ctx) throw new Error("usePackContext must be used within PackProvider");
  return ctx;
}

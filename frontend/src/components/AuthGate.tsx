"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getStoredAccessKey, setStoredAccessKey } from "@/lib/api";
import { Lock } from "lucide-react";

interface AuthContextValue {
  authRequired: boolean;
  lockApp: () => void;
}

const AuthContext = createContext<AuthContextValue>({
  authRequired: false,
  lockApp: () => {},
});

export function useAuth() {
  return useContext(AuthContext);
}

export function AuthGate({ children }: { children: React.ReactNode }) {
  const [checking, setChecking] = useState(true);
  const [authRequired, setAuthRequired] = useState(false);
  const [unlocked, setUnlocked] = useState(false);
  const [codeInput, setCodeInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const health = await api.getHealth();
        if (!active) return;
        setAuthRequired(Boolean(health.auth_required));
        if (!health.auth_required) {
          setUnlocked(true);
          return;
        }
        const saved = getStoredAccessKey();
        if (saved) {
          try {
            await api.verifyAccessKey(saved);
            if (active) setUnlocked(true);
          } catch {
            setStoredAccessKey("");
            if (active) setUnlocked(false);
          }
        }
      } catch {
        // If backend is temporarily unreachable, let main view render its friendly banner
        if (active) setUnlocked(true);
      } finally {
        if (active) setChecking(false);
      }
    }
    void init();
    return () => {
      active = false;
    };
  }, []);

  const lockApp = useCallback(() => {
    setStoredAccessKey("");
    setCodeInput("");
    setUnlocked(false);
  }, []);

  async function handleUnlock(e: React.FormEvent) {
    e.preventDefault();
    if (!codeInput.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.verifyAccessKey(codeInput.trim());
      setStoredAccessKey(codeInput.trim());
      setUnlocked(true);
    } catch {
      setError("Invalid access code. Please check with your instructor.");
    } finally {
      setSubmitting(false);
    }
  }

  if (checking) {
    return (
      <div className="flex min-h-screen w-full items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-500">Checking access…</p>
      </div>
    );
  }

  if (authRequired && !unlocked) {
    return (
      <div className="flex min-h-screen w-full items-center justify-center bg-slate-50 px-4">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-600 text-white">
              <Lock className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">Tax Learning Lab</h1>
              <p className="text-xs text-slate-500">Protected Educational Hub</p>
            </div>
          </div>

          <form onSubmit={handleUnlock} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                Access Code
              </label>
              <input
                type="password"
                value={codeInput}
                onChange={(e) => setCodeInput(e.target.value)}
                placeholder="Enter instructor access code"
                autoFocus
                className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-600 focus:outline-none"
              />
            </div>

            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {submitting ? "Verifying…" : "Unlock Learning Hub"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <AuthContext.Provider value={{ authRequired, lockApp }}>
      {children}
    </AuthContext.Provider>
  );
}

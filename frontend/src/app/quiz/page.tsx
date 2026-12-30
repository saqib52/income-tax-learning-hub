"use client";

import { useEffect, useState } from "react";
import { usePackContext } from "@/components/PackContext";
import { SourceBadgeList } from "@/components/SourceBadge";
import { api } from "@/lib/api";
import type { StudyPack } from "@/lib/types";

export default function QuizPage() {
  const { activeSlug, refreshPacks } = usePackContext();
  const [pack, setPack] = useState<StudyPack | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState(false);
  const [scoreMsg, setScoreMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!activeSlug) return;
    api.getPack(activeSlug).then((p) => {
      setPack(p);
      setAnswers({});
      setSubmitted(false);
      setScoreMsg(null);
    }).catch(() => setPack(null));
  }, [activeSlug]);

  if (!pack) {
    return <p className="text-sm text-slate-500">Select a study pack to take a quiz.</p>;
  }

  const mcqs = pack.quiz_questions.filter((q) => q.question_type === "mcq" && q.options.length > 0);
  const others = pack.quiz_questions.filter((q) => !mcqs.includes(q));

  async function handleSubmit() {
    if (!pack || mcqs.length === 0) return;
    const score = mcqs.filter((q) => answers[q.question_id] === q.correct_answer).length;
    setSubmitted(true);
    const res = await api.submitQuiz(pack.slug, score, mcqs.length);
    setScoreMsg(`Score: ${score}/${mcqs.length} (${((score / mcqs.length) * 100).toFixed(1)}%) · Best: ${res.best_score.toFixed(1)}%`);
    void refreshPacks();
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Quiz & Assessment — {pack.topic}</h1>

      {scoreMsg && (
        <div className="rounded-xl border border-brand-100 bg-brand-50 p-4 text-sm font-semibold text-brand-900">
          {scoreMsg}
        </div>
      )}

      {mcqs.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-900">Multiple-Choice Questions</h2>
          {mcqs.map((q, idx) => {
            const picked = answers[q.question_id];
            const isCorrect = picked === q.correct_answer;
            return (
              <div key={q.question_id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
                <p className="font-medium text-slate-900">
                  {idx + 1}. <span className="text-xs uppercase text-slate-500">({q.difficulty})</span> {q.prompt}
                </p>
                <div className="mt-3 space-y-2">
                  {q.options.map((opt) => (
                    <label
                      key={opt}
                      className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
                        submitted
                          ? opt === q.correct_answer
                            ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                            : picked === opt
                            ? "border-red-300 bg-red-50 text-red-900"
                            : "border-slate-200 text-slate-600"
                          : picked === opt
                          ? "border-brand-600 bg-brand-50 text-brand-900"
                          : "border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      <input
                        type="radio"
                        name={q.question_id}
                        checked={picked === opt}
                        onChange={() => setAnswers((prev) => ({ ...prev, [q.question_id]: opt }))}
                        disabled={submitted}
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
                {submitted && (
                  <div className="mt-3 space-y-1 text-sm">
                    <p className={isCorrect ? "font-medium text-emerald-700" : "font-medium text-red-700"}>
                      {isCorrect ? "Correct!" : `Correct answer: ${q.correct_answer}`}
                    </p>
                    <p className="text-slate-600">{q.explanation}</p>
                    <SourceBadgeList sources={q.sources} />
                  </div>
                )}
              </div>
            );
          })}
          {!submitted && (
            <button
              onClick={() => void handleSubmit()}
              className="w-full rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700 sm:w-auto"
            >
              Submit Quiz
            </button>
          )}
        </section>
      )}

      {others.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-900">Scenario & Short-Answer Practice</h2>
          {others.map((q) => (
            <div key={q.question_id} className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="font-medium text-slate-900">
                <span className="mr-2 rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-600">
                  {q.question_type}
                </span>
                {q.prompt}
              </p>
              <textarea
                rows={2}
                placeholder="Draft your answer before revealing…"
                className="w-full rounded-lg border border-slate-300 p-2.5 text-sm"
              />
              <details className="rounded-lg bg-slate-50 p-3">
                <summary className="cursor-pointer text-sm font-medium text-slate-700">Reveal Model Answer</summary>
                <p className="mt-2 text-sm text-slate-800"><strong>Answer:</strong> {q.correct_answer}</p>
                <p className="mt-1 text-sm text-slate-600">{q.explanation}</p>
                <SourceBadgeList sources={q.sources} />
              </details>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

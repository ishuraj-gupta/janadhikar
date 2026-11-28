"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, FileText, Info } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { DetailPageSkeleton } from "@/components/SkeletonCards";

const CLASS_BADGES: Record<string, { label: string; color: string }> = {
  citizen_fixable: { label: "1. Citizen-Fixable Action", color: "bg-emerald-100 text-primary" },
  bank_or_dept: { label: "2. Bank / Departmental Assistance", color: "bg-blue-100 text-blue-800" },
  govt_delay: { label: "3. Government Processing Delay", color: "bg-amber-100 text-amber-800" },
  official_intervention: { label: "4. Formal Grievance / Official Intervention", color: "bg-purple-100 text-purple-800" },
};

export default function ProblemDetailClient() {
  const params = useParams<{ slug: string }>();
  const { lang } = useApp();
  const [problem, setProblem] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params?.slug) return;
    apiFetch(`/problems/${params.slug}`)
      .then((res) => setProblem(res))
      .catch(() => setProblem(null))
      .finally(() => setLoading(false));
  }, [params?.slug]);

  const runDiagnosis = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!problem) return;
    const res = await apiFetch("/ai/diagnose", {
      method: "POST",
      body: JSON.stringify({
        problem_slug: problem.slug,
        answers,
        language: lang,
      }),
    });
    setResult(res);
  };

  if (loading) return <DetailPageSkeleton />;
  if (!problem) return <div className="max-w-4xl mx-auto p-8">Problem workflow not found.</div>;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Link href="/problems" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
        <ArrowLeft className="w-4 h-4" /> Back to Problem Categories
      </Link>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm">
        <h1 className="text-2xl sm:text-3xl font-bold text-secondary">
          {lang === "hi" ? problem.title_hi : problem.title_en}
        </h1>
        <p className="text-muted mt-2">
          {lang === "hi" ? problem.description_hi : problem.description_en}
        </p>

        <form onSubmit={runDiagnosis} className="mt-6 space-y-6">
          {problem.steps?.map((step: any) => (
            <div key={step.question_key} className="border border-slate-200 rounded-xl p-5 bg-slate-50/50 space-y-3">
              <p className="font-semibold text-secondary">
                Step {step.step_order}: {lang === "hi" ? step.question_hi : step.question_en}
              </p>
              <div className="space-y-2">
                {step.options?.map((opt: any) => (
                  <label
                    key={opt.value}
                    className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition ${
                      answers[step.question_key] === opt.value
                        ? "border-primary bg-emerald-50/60"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name={step.question_key}
                      value={opt.value}
                      checked={answers[step.question_key] === opt.value}
                      onChange={(e) => setAnswers({ ...answers, [step.question_key]: e.target.value })}
                      className="mt-1"
                    />
                    <span className="text-sm text-ink">{lang === "hi" ? opt.label_hi : opt.label_en}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}

          <button
            type="submit"
            disabled={Object.keys(answers).length === 0}
            className="px-6 py-3 rounded-xl bg-primary text-white font-semibold hover:bg-emerald-800 disabled:opacity-50 min-h-[44px]"
          >
            {lang === "hi" ? "निदान परिणाम देखें" : "Get Diagnosis & Next Steps"}
          </button>
        </form>
      </div>

      {result && (
        <div className="bg-white border-2 border-primary/30 rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xl font-bold text-secondary">Diagnosis Report</h2>
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold ${
                CLASS_BADGES[result.primary_classification]?.color || "bg-slate-100 text-secondary"
              }`}
            >
              {CLASS_BADGES[result.primary_classification]?.label || result.primary_classification}
            </span>
          </div>

          <div
            className={`p-4 rounded-xl border flex items-start gap-3 text-sm ${
              result.requires_office_visit
                ? "bg-blue-50 border-blue-200 text-blue-900"
                : "bg-emerald-50 border-emerald-200 text-emerald-900"
            }`}
          >
            <Info className="w-5 h-5 shrink-0 mt-0.5" />
            <div>
              <strong>Office Visit Guidance: </strong>
              {result.office_visit_advisory}
            </div>
          </div>

          <div className="space-y-3">
            {result.findings?.map((f: any, idx: number) => (
              <div key={idx} className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-accent shrink-0 mt-0.5" />
                <div className="text-sm text-ink leading-relaxed">{f.guidance}</div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              href="/documents"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800"
            >
              <FileText className="w-4 h-4" /> Open Document Generator
            </Link>
            <Link
              href={`/assistant?q=${encodeURIComponent(problem.title_en)}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 text-secondary text-sm font-semibold hover:bg-slate-50"
            >
              Continue in AI Assistant
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

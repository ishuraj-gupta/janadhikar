"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, ShieldAlert } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function ProblemsPage() {
  const { lang } = useApp();
  const [problems, setProblems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch("/problems")
      .then((res) => setProblems(res.items || []))
      .catch(() => setProblems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="max-w-3xl">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-primary bg-emerald-50 px-3 py-1 rounded-full">
          <ShieldAlert className="w-3.5 h-3.5" /> Problem Diagnosis Engine
        </span>
        <h1 className="text-3xl font-bold text-secondary mt-3">
          {lang === "hi" ? "नागरिक समस्या श्रेणियां और चरणबद्ध निदान" : "Citizen Problem Categories & Guided Diagnosis"}
        </h1>
        <p className="text-muted mt-2">
          {lang === "hi"
            ? "जानें कि समस्या आपके स्तर पर ठीक हो सकती है, बैंक/विभाग की मदद चाहिए, या यह केवल सरकारी प्रतीक्षा अवधि है—ताकि अनावश्यक कार्यालय जाने से बचा जा सके।"
            : "Identify whether your issue is citizen-fixable, needs bank/departmental assistance, is a government processing delay, or requires formal escalation."}
        </p>
      </div>

      {loading ? (
        <div className="text-sm text-muted">Loading problem workflows...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {problems.map((p) => (
            <Link
              key={p.id}
              href={`/problems/${p.slug}`}
              className="group bg-white border border-slate-200 rounded-2xl p-6 shadow-sm hover:border-primary hover:shadow-md transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="uppercase font-semibold text-primary bg-emerald-50 px-2.5 py-0.5 rounded">
                    {p.category_slug}
                  </span>
                  <span className="text-muted">{p.step_count} guided step(s)</span>
                </div>
                <h2 className="mt-3 text-lg font-bold text-secondary group-hover:text-primary">
                  {lang === "hi" ? p.title_hi : p.title_en}
                </h2>
                <p className="mt-2 text-sm text-muted leading-relaxed">
                  {lang === "hi" ? p.description_hi : p.description_en}
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-primary">
                {lang === "hi" ? "निदान शुरू करें" : "Start Diagnosis"} <ArrowRight className="w-4 h-4" />
              </span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

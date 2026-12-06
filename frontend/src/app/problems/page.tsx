"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, ShieldAlert } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { SkeletonCards } from "@/components/SkeletonCards";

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
      <Breadcrumbs items={[{ labelEn: "Problem Diagnosis", labelHi: "समस्या निदान" }]} />
      <div className="max-w-3xl">
        <div className="inline-flex items-center gap-1.5 text-xs font-medium text-primary">
          <ShieldAlert className="w-3.5 h-3.5" strokeWidth={1.5} /> Problem Diagnosis Engine
        </div>
        <h1 className="text-3xl font-semibold text-secondary tracking-tight mt-2">
          {lang === "hi" ? "नागरिक समस्या श्रेणियां और चरणबद्ध निदान" : "Citizen Problem Categories & Guided Diagnosis"}
        </h1>
        <p className="text-muted mt-2">
          {lang === "hi"
            ? "जानें कि समस्या आपके स्तर पर ठीक हो सकती है, बैंक/विभाग की मदद चाहिए, या यह केवल सरकारी प्रतीक्षा अवधि है—ताकि अनावश्यक कार्यालय जाने से बचा जा सके।"
            : "Identify whether your issue is citizen-fixable, needs bank/departmental assistance, is a government processing delay, or requires formal escalation."}
        </p>
      </div>

      {loading ? (
        <SkeletonCards count={6} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {problems.map((p) => (
            <Link
              key={p.id}
              href={`/problems/${p.slug}`}
              className="group ja-card p-6 hover:border-primary transition-colors duration-150 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="ja-badge uppercase bg-emerald-50 text-primary">
                    {p.category_slug}
                  </span>
                  <span className="text-muted tabular-nums">{p.step_count} guided step(s)</span>
                </div>
                <h2 className="mt-3 text-lg font-semibold text-secondary group-hover:text-primary transition-colors duration-150">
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

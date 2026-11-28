"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, Filter, Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { SkeletonCards } from "@/components/SkeletonCards";

export default function SchemesPage() {
  const { lang } = useApp();
  const [schemes, setSchemes] = useState<any[]>([]);
  const [states, setStates] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [targetFilter, setTargetFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch("/states").then((r) => setStates(r.items || [])).catch(() => {});
    apiFetch("/categories").then((r) => setCategories(r.items || [])).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (stateFilter) params.set("state", stateFilter);
    if (catFilter) params.set("category", catFilter);
    if (typeFilter) params.set("scheme_type", typeFilter);
    if (targetFilter) params.set("target_group", targetFilter);
    params.set("limit", "50");

    apiFetch(`/schemes?${params.toString()}`)
      .then((res) => setSchemes(res.items || []))
      .catch(() => setSchemes([]))
      .finally(() => setLoading(false));
  }, [q, stateFilter, catFilter, typeFilter, targetFilter]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-secondary">
          {lang === "hi" ? "सरकारी योजना निर्देशिका" : "Explore Verified Government Schemes"}
        </h1>
        <p className="text-muted mt-2">
          {lang === "hi"
            ? "केंद्र व राज्य सरकार की सत्यापित योजनाएं, पात्रता शर्तें, आवश्यक दस्तावेज़ और आधिकारिक पोर्टल लिंक।"
            : "Search Central and State schemes by eligibility, state applicability, category, and verified official sources."}
        </p>
      </div>

      {/* Filters Bar */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-secondary">
          <Filter className="w-4 h-4 text-primary" />
          <span>{lang === "hi" ? "फ़िल्टर एवं खोज" : "Search & Filters"}</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 text-muted absolute left-3 top-3.5" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={lang === "hi" ? "योजना या विभाग खोजें..." : "Search scheme, keyword, ministry..."}
              className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            aria-label="Filter by state"
            className="rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All States & UTs</option>
            {states.map((st) => (
              <option key={st.code} value={st.code}>
                {st.name_en}
              </option>
            ))}
          </select>

          <select
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value)}
            aria-label="Filter by category"
            className="rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.slug} value={c.slug}>
                {lang === "hi" ? c.name_hi : c.name_en}
              </option>
            ))}
          </select>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            aria-label="Filter by scheme type"
            className="rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">Central & State</option>
            <option value="central">Central Schemes</option>
            <option value="state">State Schemes</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="text-xs font-medium text-muted">Beneficiary Group:</span>
          {[
            ["", "All"],
            ["farmers", "Farmers"],
            ["students", "Students"],
            ["senior_citizens", "Senior Citizens"],
            ["women", "Women"],
            ["workers", "Workers"],
            ["families", "Families"],
          ].map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => setTargetFilter(val)}
              className={`text-xs px-3 py-1 rounded-full border transition ${
                targetFilter === val
                  ? "bg-primary text-white border-primary"
                  : "bg-slate-50 text-secondary border-slate-200 hover:border-primary"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <SkeletonCards count={6} />
      ) : schemes.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-muted">
          No verified schemes matched your filters. Try clearing one of the filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {schemes.map((s) => (
            <article key={s.id} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-primary font-semibold uppercase">
                    {s.scheme_type} · {s.applicability}
                  </span>
                </div>
                <h2 className="mt-3 font-bold text-lg text-secondary">
                  {lang === "hi" ? s.title_hi : s.title_en}
                </h2>
                <p className="text-xs text-muted mt-1">{s.responsible_department}</p>
                <p className="mt-2.5 text-sm text-ink leading-relaxed">
                  {lang === "hi" ? s.summary_hi : s.summary_en}
                </p>
              </div>
              <div className="mt-5 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <Link href={`/schemes/${s.slug}`} className="text-sm font-semibold text-primary hover:underline">
                  {lang === "hi" ? "पात्रता व प्रक्रिया देखें →" : "Full Details & Eligibility →"}
                </Link>
                <a
                  href={s.official_application_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-secondary hover:text-primary"
                >
                  Apply Official <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

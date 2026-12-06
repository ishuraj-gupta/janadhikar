"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, Filter, RotateCcw, Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { SkeletonCards } from "@/components/SkeletonCards";
import { Breadcrumbs } from "@/components/Breadcrumbs";

export default function SchemesPage() {
  const { lang } = useApp();
  const [schemes, setSchemes] = useState<any[]>([]);
  const [states, setStates] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [targetFilter, setTargetFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQ(q.trim()), 250);
    return () => clearTimeout(timer);
  }, [q]);

  useEffect(() => {
    apiFetch("/states").then((r) => setStates(r.items || [])).catch(() => {});
    apiFetch("/categories").then((r) => setCategories(r.items || [])).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (debouncedQ) params.set("q", debouncedQ);
    if (stateFilter) params.set("state", stateFilter);
    if (catFilter) params.set("category", catFilter);
    if (typeFilter) params.set("scheme_type", typeFilter);
    if (targetFilter) params.set("target_group", targetFilter);
    params.set("limit", "50");

    apiFetch(`/schemes?${params.toString()}`)
      .then((res) => setSchemes(res.items || []))
      .catch((err: any) => {
        setSchemes([]);
        setError(err?.message || (lang === "hi" ? "योजनाएं लोड नहीं हो सकीं।" : "Unable to load schemes right now."));
      })
      .finally(() => setLoading(false));
  }, [debouncedQ, stateFilter, catFilter, typeFilter, targetFilter, lang]);

  const hasActiveFilters = Boolean(q.trim() || stateFilter || catFilter || typeFilter || targetFilter);
  const resetFilters = () => {
    setQ("");
    setDebouncedQ("");
    setStateFilter("");
    setCatFilter("");
    setTypeFilter("");
    setTargetFilter("");
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Breadcrumbs items={[{ labelEn: "Government Schemes", labelHi: "सरकारी योजनाएं" }]} />
      <div>
        <h1 className="text-3xl font-semibold text-secondary tracking-tight">
          {lang === "hi" ? "सरकारी योजना निर्देशिका" : "Explore Verified Government Schemes"}
        </h1>
        <p className="text-muted mt-2 max-w-3xl">
          {lang === "hi"
            ? "केंद्र व राज्य सरकार की सत्यापित योजनाएं, पात्रता शर्तें, आवश्यक दस्तावेज़ और आधिकारिक पोर्टल लिंक।"
            : "Search Central and State schemes by eligibility, state applicability, category, and verified official sources."}
        </p>
      </div>

      {/* Filters Bar */}
      <div className="ja-card p-5 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-secondary">
            <Filter className="w-4 h-4 text-primary" strokeWidth={1.5} />
            <span>{lang === "hi" ? "फ़िल्टर एवं खोज" : "Search & Filters"}</span>
          </div>
          <div className="flex items-center gap-3 text-xs">
            {!loading && (
              <span className="text-muted tabular-nums">
                {lang === "hi" ? `${schemes.length} योजनाएं मिलीं` : `${schemes.length} schemes found`}
              </span>
            )}
            {hasActiveFilters && (
              <button
                type="button"
                onClick={resetFilters}
                className="inline-flex items-center gap-1 text-primary font-medium hover:underline"
              >
                <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
                <span>{lang === "hi" ? "फ़िल्टर हटाएं" : "Reset filters"}</span>
              </button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 text-muted absolute left-3 top-3" strokeWidth={1.5} />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={lang === "hi" ? "योजना या विभाग खोजें" : "Search scheme, keyword, ministry"}
              className="ja-input pl-9"
            />
          </div>

          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            aria-label={lang === "hi" ? "राज्य चुनें" : "Filter by state"}
            className="ja-input"
          >
            <option value="">{lang === "hi" ? "सभी राज्य व UT" : "All States & UTs"}</option>
            {states.map((st) => (
              <option key={st.code} value={st.code}>
                {lang === "hi" ? st.name_hi : st.name_en}
              </option>
            ))}
          </select>

          <select
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value)}
            aria-label={lang === "hi" ? "श्रेणी चुनें" : "Filter by category"}
            className="ja-input"
          >
            <option value="">{lang === "hi" ? "सभी श्रेणियां" : "All Categories"}</option>
            {categories.map((c) => (
              <option key={c.slug} value={c.slug}>
                {lang === "hi" ? c.name_hi : c.name_en}
              </option>
            ))}
          </select>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            aria-label={lang === "hi" ? "योजना प्रकार" : "Filter by scheme type"}
            className="ja-input"
          >
            <option value="">{lang === "hi" ? "केंद्र व राज्य" : "Central & State"}</option>
            <option value="central">{lang === "hi" ? "केंद्रीय योजनाएं" : "Central Schemes"}</option>
            <option value="state">{lang === "hi" ? "राज्य योजनाएं" : "State Schemes"}</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="text-xs font-medium text-muted">
            {lang === "hi" ? "लाभार्थी समूह:" : "Beneficiary group:"}
          </span>
          {[
            ["", lang === "hi" ? "सभी" : "All"],
            ["farmers", lang === "hi" ? "किसान" : "Farmers"],
            ["students", lang === "hi" ? "छात्र" : "Students"],
            ["senior_citizens", lang === "hi" ? "वरिष्ठ नागरिक" : "Senior Citizens"],
            ["women", lang === "hi" ? "महिलाएं" : "Women"],
            ["workers", lang === "hi" ? "श्रमिक" : "Workers"],
            ["families", lang === "hi" ? "परिवार" : "Families"],
          ].map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => setTargetFilter(val)}
              className={`text-xs px-3 py-1.5 rounded-lg border transition-colors duration-150 ${
                targetFilter === val
                  ? "bg-primary text-white border-primary font-medium"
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
      ) : error ? (
        <div className="ja-card p-8 text-center space-y-2">
          <p className="text-sm font-medium text-danger">{error}</p>
          <p className="text-xs text-muted">
            {lang === "hi" ? "कृपया कुछ समय बाद पुनः प्रयास करें।" : "Please check your connection and try again."}
          </p>
        </div>
      ) : schemes.length === 0 ? (
        <div className="ja-card p-8 text-center text-sm text-muted">
          {lang === "hi"
            ? "आपके फ़िल्टर से कोई सत्यापित योजना नहीं मिली। कृपया कोई फ़िल्टर हटाकर देखें।"
            : "No verified schemes matched your filters. Try clearing one of the filters."}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {schemes.map((s) => (
            <article key={s.id} className="ja-card p-5 flex flex-col justify-between">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="ja-badge bg-emerald-50 text-primary capitalize">
                    {s.scheme_type} · {s.applicability}
                  </span>
                  {s.last_verified_at && (
                    <span className="text-muted tabular-nums">
                      {lang === "hi" ? "सत्यापित" : "Verified"} · {s.last_verified_at.slice(0, 10)}
                    </span>
                  )}
                </div>
                <h2 className="mt-3 font-semibold text-lg text-secondary leading-snug">
                  {lang === "hi" ? s.title_hi : s.title_en}
                </h2>
                <p className="text-xs text-muted mt-1">{s.responsible_department}</p>
                <p className="mt-2.5 text-sm text-ink leading-relaxed">
                  {lang === "hi" ? s.summary_hi : s.summary_en}
                </p>
                {(lang === "hi" ? s.benefits_hi : s.benefits_en) && (
                  <p className="mt-2 text-xs text-ink-secondary bg-slate-50 border border-slate-100 rounded-lg px-2.5 py-2">
                    <span className="font-semibold text-secondary">
                      {lang === "hi" ? "लाभ: " : "Benefit: "}
                    </span>
                    {lang === "hi" ? s.benefits_hi : s.benefits_en}
                  </p>
                )}
              </div>
              <div className="mt-5 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <Link href={`/schemes/${s.slug}`} className="text-sm font-semibold text-primary hover:underline">
                  {lang === "hi" ? "पात्रता व प्रक्रिया देखें" : "Full details & eligibility"}
                </Link>
                <a
                  href={s.official_application_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-secondary hover:text-primary transition-colors duration-150"
                >
                  {lang === "hi" ? "आधिकारिक पोर्टल" : "Official portal"}{" "}
                  <ExternalLink className="w-3.5 h-3.5" strokeWidth={1.5} />
                </a>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

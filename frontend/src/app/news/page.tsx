"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Calendar, ExternalLink, Newspaper, RotateCcw, Search, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { SkeletonCards } from "@/components/SkeletonCards";

export default function GovernmentNewsPage() {
  const { lang } = useApp();
  const [items, setItems] = useState<any[]>([]);
  const [states, setStates] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQ(q.trim()), 250);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    apiFetch("/states").then((r) => setStates(r.items || [])).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (debouncedQ) params.set("q", debouncedQ);
    if (stateFilter) params.set("state", stateFilter);
    if (categoryFilter) params.set("category", categoryFilter);
    params.set("limit", "50");

    apiFetch(`/news?${params.toString()}`)
      .then((res) => setItems(res.items || []))
      .catch((err: any) => {
        setItems([]);
        setError(err?.message || "Unable to load verified government notices right now.");
      })
      .finally(() => setLoading(false));
  }, [debouncedQ, stateFilter, categoryFilter]);

  const hasFilters = Boolean(q.trim() || stateFilter || categoryFilter);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Breadcrumbs items={[{ labelEn: "Government News & Notices", labelHi: "सरकारी समाचार एवं सूचनाएं" }]} />

      <div className="max-w-3xl space-y-2">
        <span className="ja-eyebrow">
          <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
          <span>
            {lang === "hi"
              ? "सत्यापित आधिकारिक सूचना रजिस्ट्री"
              : "Level-1 Verified Official Notices"}
          </span>
        </span>
        <h1 className="ja-page-title">
          {lang === "hi"
            ? "सरकारी योजना समाचार एवं आधिकारिक सूचनाएं"
            : "Government News & Official Portal Notices"}
        </h1>
        <p className="text-muted">
          {lang === "hi"
            ? "केवल आधिकारिक .gov.in / .nic.in स्रोतों से सत्यापित घोषणाएं, दिशानिर्देश और पोर्टल सूचनाएं।"
            : "Verified welfare announcements, portal advisories, and public notices sourced strictly from official .gov.in and .nic.in portals."}
        </p>
      </div>

      {/* Filters */}
      <div className="ja-card p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-muted absolute left-3 top-3" strokeWidth={1.5} aria-hidden="true" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={lang === "hi" ? "सूचना या विभाग खोजें" : "Search notices or departments"}
              aria-label={lang === "hi" ? "सूचना खोजें" : "Search notices"}
              className="ja-input pl-9"
            />
          </div>

          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            aria-label={lang === "hi" ? "क्षेत्र चुनें" : "Filter by jurisdiction"}
            className="ja-input"
          >
            <option value="">{lang === "hi" ? "सभी (राष्ट्रीय व राज्य)" : "All (National & States)"}</option>
            <option value="NATIONAL">{lang === "hi" ? "राष्ट्रीय (All India)" : "National (All India)"}</option>
            {states.map((st) => (
              <option key={st.code} value={st.code}>
                {lang === "hi" ? st.name_hi : st.name_en}
              </option>
            ))}
          </select>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            aria-label={lang === "hi" ? "श्रेणी चुनें" : "Filter by category"}
            className="ja-input"
          >
            <option value="">{lang === "hi" ? "सभी श्रेणियां" : "All Categories"}</option>
            <option value="agriculture">Agriculture</option>
            <option value="education">Education & Scholarships</option>
            <option value="pension">Pensions</option>
            <option value="healthcare">Healthcare</option>
            <option value="employment">Employment</option>
            <option value="welfare">Public Welfare & Grievances</option>
          </select>
        </div>

        <div className="flex items-center justify-between text-xs text-muted">
          <span className="tabular-nums">
            {loading
              ? lang === "hi"
                ? "लोड हो रहा है..."
                : "Loading verified notices..."
              : `${items.length} ${lang === "hi" ? "सत्यापित सूचनाएं" : "verified notice(s)"}`}
          </span>
          {hasFilters && (
            <button
              type="button"
              onClick={() => {
                setQ("");
                setDebouncedQ("");
                setStateFilter("");
                setCategoryFilter("");
              }}
              className="inline-flex items-center gap-1 text-primary font-medium hover:underline"
            >
              <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
              <span>{lang === "hi" ? "फ़िल्टर हटाएं" : "Reset filters"}</span>
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <SkeletonCards count={4} />
      ) : error ? (
        <div className="ja-alert-error">{error}</div>
      ) : items.length === 0 ? (
        <div className="ja-card p-8 text-center text-sm text-muted">
          {lang === "hi"
            ? "इस फ़िल्टर के लिए कोई सत्यापित सूचना उपलब्ध नहीं है।"
            : "No verified official notices matched your filters."}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {items.map((n) => (
            <article key={n.id} className="ja-card p-6 flex flex-col justify-between space-y-4">
              <div className="space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="ja-badge bg-emerald-50 text-primary uppercase font-semibold">
                    {n.category}
                  </span>
                  <span className="text-muted capitalize">
                    {n.state_code ? n.state_code : "National"}
                  </span>
                </div>
                <h2 className="text-lg font-semibold text-secondary leading-snug flex items-start gap-2">
                  <Newspaper className="w-4 h-4 text-primary shrink-0 mt-1" strokeWidth={1.5} aria-hidden="true" />
                  <span>{n.headline}</span>
                </h2>
                <p className="text-xs font-medium text-muted">{n.department}</p>
                <p className="text-sm text-ink leading-relaxed">{n.summary}</p>
              </div>

              <div className="pt-3 border-t border-slate-100 space-y-2 text-xs">
                <div className="flex flex-wrap items-center gap-4 text-muted tabular-nums">
                  {n.published_date && (
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5" strokeWidth={1.5} />
                      Published: {n.published_date.slice(0, 10)}
                    </span>
                  )}
                  {n.effective_date && (
                    <span>Effective: {n.effective_date.slice(0, 10)}</span>
                  )}
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <a
                    href={n.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-semibold text-primary hover:underline inline-flex items-center gap-1"
                  >
                    <span>{n.source_name}</span>
                    <ExternalLink className="w-3.5 h-3.5" strokeWidth={1.5} />
                  </a>
                  {n.related_scheme_slug && (
                    <Link
                      href={`/schemes/${n.related_scheme_slug}`}
                      className="font-medium text-secondary hover:text-primary hover:underline"
                    >
                      View Related Scheme →
                    </Link>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

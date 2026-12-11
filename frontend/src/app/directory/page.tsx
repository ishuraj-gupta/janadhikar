"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, MapPin, RotateCcw, Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { SkeletonCards } from "@/components/SkeletonCards";

export default function DirectoryPage() {
  const { lang } = useApp();
  const [states, setStates] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState("all");

  useEffect(() => {
    setLoading(true);
    apiFetch("/states")
      .then((res) => setStates(res.items || []))
      .catch(() => setStates([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = states.filter((s) => {
    const matchesType = filterType === "all" || s.region_type === filterType;
    const matchesSearch =
      !search.trim() ||
      s.name_en.toLowerCase().includes(search.toLowerCase()) ||
      s.name_hi.includes(search) ||
      s.code.toLowerCase().includes(search.toLowerCase());
    return matchesType && matchesSearch;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Breadcrumbs items={[{ labelEn: "States & UTs", labelHi: "राज्य व केंद्र शासित प्रदेश" }]} />
      <div>
        <h1 className="ja-page-title">
          {lang === "hi"
            ? "राज्य एवं जिला निर्देशिका (28 राज्य व 8 UT)"
            : "State & District Directory (28 States & 8 UTs)"}
        </h1>
        <p className="text-muted mt-2 max-w-3xl">
          {lang === "hi"
            ? "राष्ट्रीय योजनाएं पूरे भारत में लागू होती हैं। नीचे सत्यापित राज्य-स्तरीय पोर्टल और शिकायत चैनल स्पष्ट स्थिति के साथ दिए गए हैं।"
            : "Central schemes apply across all 28 States and 8 Union Territories. Each jurisdiction transparently shows whether state-specific portals or national baseline coverage apply."}
        </p>
      </div>

      <div className="ja-card p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-muted absolute left-3 top-3" strokeWidth={1.5} aria-hidden="true" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={lang === "hi" ? "राज्य, UT या कोड खोजें" : "Filter by state or code"}
            aria-label={lang === "hi" ? "राज्य या UT खोजें" : "Filter by state or code"}
            className="ja-input pl-9"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            ["all", "All (36)"],
            ["state", "States (28)"],
            ["union_territory", "UTs (8)"],
          ].map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setFilterType(k)}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold border whitespace-nowrap transition-colors duration-150 h-9 inline-flex items-center ${
                filterType === k
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-secondary border-slate-300 hover:bg-slate-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <SkeletonCards count={6} />
      ) : filtered.length === 0 ? (
        <div className="ja-card p-8 text-center space-y-3">
          <p className="text-sm text-muted">
            {lang === "hi"
              ? "कोई राज्य या केंद्र शासित प्रदेश नहीं मिला।"
              : "No State or Union Territory matched your filter."}
          </p>
          <button
            type="button"
            onClick={() => {
              setSearch("");
              setFilterType("all");
            }}
            className="ja-btn-secondary h-9 px-3 text-xs"
          >
            <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
            <span>{lang === "hi" ? "फ़िल्टर हटाएं" : "Reset filters"}</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {filtered.map((st) => (
            <div key={st.code} className="ja-card p-5 flex flex-col justify-between hover:border-primary transition-colors duration-150">
              <div>
                <div className="flex items-center justify-between text-xs gap-2">
                  <span className="ja-badge bg-emerald-50 text-primary font-semibold">
                    {st.code} · {st.region_type === "union_territory" ? "Union Territory" : "State"}
                  </span>
                  <span className="text-muted tabular-nums">{st.district_count} districts</span>
                </div>
                <h2 className="mt-3 text-lg font-semibold text-secondary">
                  {lang === "hi" ? st.name_hi : st.name_en}
                </h2>
                <p className="text-xs text-muted mt-0.5">Capital: {st.capital}</p>
                <p className="mt-2.5 text-xs text-ink leading-relaxed">{st.coverage_notes}</p>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                <Link
                  href={`/directory/${st.code}`}
                  className="text-sm font-semibold text-primary hover:underline inline-flex items-center gap-1"
                >
                  <MapPin className="w-3.5 h-3.5" strokeWidth={1.5} /> Districts & Schemes
                </Link>
                <a
                  href={st.official_portal_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs font-medium text-secondary hover:text-primary inline-flex items-center gap-1"
                >
                  Portal <ExternalLink className="w-3.5 h-3.5" strokeWidth={1.5} />
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

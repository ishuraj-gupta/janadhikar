"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, MapPin, Search } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function DirectoryPage() {
  const { lang } = useApp();
  const [states, setStates] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState("all");

  useEffect(() => {
    apiFetch("/states")
      .then((res) => setStates(res.items || []))
      .catch(() => setStates([]));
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
      <div>
        <h1 className="text-3xl font-bold text-secondary">
          {lang === "hi" ? "राज्य एवं जिला निर्देशिका (28 राज्य व 8 UT)" : "State & District Directory (28 States & 8 UTs)"}
        </h1>
        <p className="text-muted mt-2 max-w-3xl">
          {lang === "hi"
            ? "राष्ट्रीय योजनाएं पूरे भारत में लागू होती हैं। नीचे सत्यापित राज्य-स्तरीय पोर्टल और शिकायत चैनल स्पष्ट स्थिति के साथ दिए गए हैं।"
            : "Central schemes apply across all 28 States and 8 Union Territories. Each jurisdiction transparently shows whether state-specific portals or national baseline coverage apply."}
        </p>
      </div>

      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between bg-white border border-slate-200 rounded-2xl p-4">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-muted absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by state, UT, or code..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
          />
        </div>
        <div className="flex gap-2">
          {[
            ["all", "All (36)"],
            ["state", "States (28)"],
            ["union_territory", "Union Territories (8)"],
          ].map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setFilterType(k)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
                filterType === k ? "bg-primary text-white border-primary" : "bg-white text-secondary border-slate-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {filtered.map((st) => (
          <div key={st.code} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-primary bg-emerald-50 px-2.5 py-0.5 rounded">
                  {st.code} · {st.region_type === "union_territory" ? "Union Territory" : "State"}
                </span>
                <span className="text-muted">{st.district_count} districts indexed</span>
              </div>
              <h2 className="mt-3 text-lg font-bold text-secondary">
                {lang === "hi" ? st.name_hi : st.name_en}
              </h2>
              <p className="text-xs text-muted mt-0.5">Capital: {st.capital}</p>
              <p className="mt-2.5 text-xs text-ink leading-relaxed">{st.coverage_notes}</p>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
              <Link href={`/directory/${st.code}`} className="text-sm font-semibold text-primary hover:underline inline-flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5" /> Districts & Schemes
              </Link>
              <a
                href={st.official_portal_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs font-medium text-secondary hover:text-primary inline-flex items-center gap-1"
              >
                Portal <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

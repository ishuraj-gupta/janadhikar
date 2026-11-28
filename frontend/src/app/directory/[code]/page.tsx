"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ExternalLink, MapPin } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function StateDetailPage() {
  const params = useParams<{ code: string }>();
  const { lang } = useApp();
  const [stateInfo, setStateInfo] = useState<any>(null);
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params?.code) return;
    Promise.all([
      apiFetch(`/states/${params.code}`),
      apiFetch(`/schemes?state=${encodeURIComponent(params.code)}&limit=30`),
    ])
      .then(([st, sc]) => {
        setStateInfo(st);
        setSchemes(sc.items || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [params?.code]);

  if (loading) return <div className="max-w-6xl mx-auto p-8 text-muted">Loading state directory...</div>;
  if (!stateInfo) return <div className="max-w-6xl mx-auto p-8">State or Union Territory not found.</div>;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Link href="/directory" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
        <ArrowLeft className="w-4 h-4" /> All 28 States & 8 UTs
      </Link>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-primary font-bold">
            {stateInfo.code} · {stateInfo.region_type === "union_territory" ? "Union Territory" : "State"}
          </span>
          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-secondary font-medium">
            Coverage: {stateInfo.verification_status.replace(/_/g, " ")}
          </span>
        </div>
        <h1 className="text-3xl font-bold text-secondary">
          {lang === "hi" ? stateInfo.name_hi : stateInfo.name_en}
        </h1>
        <p className="text-sm text-muted">
          Capital: {stateInfo.capital} · Verified: {stateInfo.last_verified_at?.slice(0, 10)}
        </p>
        <p className="text-sm text-ink">{stateInfo.coverage_notes}</p>

        <div className="flex flex-wrap gap-3 pt-2">
          <a
            href={stateInfo.official_portal_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800"
          >
            Official State Portal <ExternalLink className="w-4 h-4" />
          </a>
          {stateInfo.grievance_portal_url && (
            <a
              href={stateInfo.grievance_portal_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-300 text-secondary text-sm font-semibold hover:bg-slate-50"
            >
              Grievance Redressal Portal <ExternalLink className="w-4 h-4" />
            </a>
          )}
        </div>
      </div>

      {/* Districts */}
      <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
        <h2 className="text-xl font-bold text-secondary flex items-center gap-2">
          <MapPin className="w-5 h-5 text-primary" /> Indexed Districts & Facilitation Desks
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {stateInfo.districts?.map((d: any) => (
            <div key={d.id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/50">
              <div className="font-semibold text-secondary text-sm">{d.name_en}</div>
              <div className="text-xs text-muted mt-1">{d.helpline_info}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Applicable Schemes */}
      <section className="space-y-4">
        <h2 className="text-xl font-bold text-secondary">
          Applicable Schemes in {stateInfo.name_en} ({schemes.length})
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {schemes.map((s) => (
            <Link
              key={s.id}
              href={`/schemes/${s.slug}`}
              className="bg-white border border-slate-200 rounded-xl p-5 hover:border-primary transition"
            >
              <span className="text-xs font-semibold uppercase text-primary">{s.scheme_type}</span>
              <h3 className="font-bold text-secondary mt-1">{lang === "hi" ? s.title_hi : s.title_en}</h3>
              <p className="text-sm text-muted mt-1.5 line-clamp-2">{lang === "hi" ? s.summary_hi : s.summary_en}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

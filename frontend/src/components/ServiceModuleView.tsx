"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, ExternalLink, FileText, MessageSquare, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

interface ModuleProps {
  titleEn: string;
  titleHi: string;
  subtitleEn: string;
  subtitleHi: string;
  categorySlug: string;
  keyTopics: { titleEn: string; titleHi: string; descEn: string; descHi: string }[];
  officialPortals: { name: string; url: string }[];
  samplePrompt: string;
  recommendedTemplate: string;
}

export function ServiceModuleView(props: ModuleProps) {
  const { lang } = useApp();
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch(`/schemes?category=${encodeURIComponent(props.categorySlug)}&limit=10`)
      .then((res) => setSchemes(res.items || []))
      .catch(() => setSchemes([]))
      .finally(() => setLoading(false));
  }, [props.categorySlug]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <div className="ja-card p-6 sm:p-10">
        <span className="ja-badge bg-emerald-50 text-primary">
          <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
          {lang === "hi" ? "सत्यापित सहायता मॉड्यूल" : "Verified Citizen Assistance Module"}
        </span>
        <h1 className="text-3xl sm:text-4xl font-semibold text-secondary mt-3 tracking-tight">
          {lang === "hi" ? props.titleHi : props.titleEn}
        </h1>
        <p className="text-muted text-base sm:text-lg mt-3 max-w-3xl leading-relaxed">
          {lang === "hi" ? props.subtitleHi : props.subtitleEn}
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            href={`/assistant?q=${encodeURIComponent(props.samplePrompt)}`}
            className="ja-btn-primary h-11 px-5"
          >
            <MessageSquare className="w-4 h-4" strokeWidth={1.5} aria-hidden="true" />
            {lang === "hi" ? "AI सहायक से पूछें" : "Ask AI Assistant"}
          </Link>
          <Link
            href={`/documents?template=${encodeURIComponent(props.recommendedTemplate)}`}
            className="ja-btn-secondary h-11 px-5"
          >
            <FileText className="w-4 h-4" strokeWidth={1.5} aria-hidden="true" />
            {lang === "hi" ? "आवेदन / शिकायत पत्र बनाएं" : "Generate Application Draft"}
          </Link>
        </div>
      </div>

      {/* Common Pathways */}
      <section>
        <h2 className="text-xl font-semibold text-secondary mb-4">
          {lang === "hi" ? "मुख्य समस्याएं व समाधान मार्ग" : "Key Resolution Pathways"}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {props.keyTopics.map((topic, idx) => (
            <div key={idx} className="ja-card p-5">
              <h3 className="font-semibold text-secondary text-base">
                {lang === "hi" ? topic.titleHi : topic.titleEn}
              </h3>
              <p className="text-sm text-muted mt-2 leading-relaxed">
                {lang === "hi" ? topic.descHi : topic.descEn}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Verified Schemes in this Category */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-secondary">
            {lang === "hi" ? "सत्यापित संबंधित योजनाएं" : "Verified Related Schemes"}
          </h2>
          <Link href="/schemes" className="text-sm font-semibold text-primary hover:underline inline-flex items-center gap-1">
            {lang === "hi" ? "सभी योजनाएं देखें" : "View All Schemes"}
            <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
          </Link>
        </div>

        {loading ? (
          <div className="ja-card p-6 text-sm text-muted">
            {lang === "hi" ? "सत्यापित योजनाएं लोड हो रही हैं..." : "Loading verified schemes..."}
          </div>
        ) : schemes.length === 0 ? (
          <div className="ja-card p-6 text-sm text-muted">
            {lang === "hi"
              ? "इस क्षेत्र में विस्तृत मार्गदर्शन के लिए AI सहायक या समस्या निदान इंजन का उपयोग करें।"
              : "Use the AI Assistant or Problem Diagnosis Engine for detailed guidance in this area."}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {schemes.map((s) => (
              <div key={s.id} className="ja-card p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between gap-2 text-xs text-muted">
                    <span className="ja-badge bg-emerald-50 text-primary capitalize">
                      {s.scheme_type}
                    </span>
                    {s.last_verified_at && (
                      <span className="tabular-nums">
                        {lang === "hi" ? "सत्यापित" : "Verified"} · {s.last_verified_at.slice(0, 10)}
                      </span>
                    )}
                  </div>
                  <h3 className="text-lg font-semibold text-secondary mt-2">
                    {lang === "hi" ? s.title_hi : s.title_en}
                  </h3>
                  <p className="text-sm text-muted mt-2">
                    {lang === "hi" ? s.summary_hi : s.summary_en}
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                  <Link href={`/schemes/${s.slug}`} className="text-sm font-semibold text-primary hover:underline">
                    {lang === "hi" ? "विवरण और पात्रता देखें" : "View eligibility & docs"}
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
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Official Portals */}
      <section className="ja-card p-6">
        <h2 className="text-lg font-semibold text-secondary mb-3">
          {lang === "hi" ? "सत्यापित आधिकारिक सरकारी पोर्टल" : "Verified Official Government Portals"}
        </h2>
        <div className="flex flex-wrap gap-3">
          {props.officialPortals.map((p) => (
            <a
              key={p.url}
              href={p.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-slate-200 hover:border-primary hover:bg-emerald-50/40 text-sm font-medium text-secondary transition-colors duration-150"
            >
              <span>{p.name}</span>
              <ExternalLink className="w-3.5 h-3.5 text-primary" strokeWidth={1.5} />
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}

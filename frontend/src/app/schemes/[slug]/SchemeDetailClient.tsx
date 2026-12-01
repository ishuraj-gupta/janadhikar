"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, ExternalLink, FileCheck2, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { DetailPageSkeleton } from "@/components/SkeletonCards";

export default function SchemeDetailClient() {
  const params = useParams<{ slug: string }>();
  const { lang } = useApp();
  const [scheme, setScheme] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<Record<string, any>>({});
  const [eligResult, setEligResult] = useState<any>(null);

  useEffect(() => {
    if (!params?.slug) return;
    apiFetch(`/schemes/${params.slug}`)
      .then((res) => setScheme(res))
      .catch(() => setScheme(null))
      .finally(() => setLoading(false));
  }, [params?.slug]);

  const checkEligibility = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!scheme) return;
    const res = await apiFetch("/ai/eligibility-check", {
      method: "POST",
      body: JSON.stringify({
        scheme_id: scheme.slug,
        applicant_profile: profile,
        language: lang,
      }),
    });
    setEligResult(res);
  };

  if (loading) {
    return <DetailPageSkeleton />;
  }

  if (!scheme) {
    return (
      <div className="max-w-5xl mx-auto px-4 py-12 space-y-4">
        <p className="text-lg font-semibold text-secondary">
          {lang === "hi" ? "योजना नहीं मिली।" : "Scheme not found."}
        </p>
        <Link href="/schemes" className="text-primary font-semibold hover:underline inline-flex items-center gap-1.5">
          <ArrowLeft className="w-4 h-4" strokeWidth={1.5} />
          <span>{lang === "hi" ? "योजना निर्देशिका पर लौटें" : "Back to Schemes Directory"}</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Link href="/schemes" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
        <ArrowLeft className="w-4 h-4" strokeWidth={1.5} />
        <span>{lang === "hi" ? "योजना निर्देशिका पर लौटें" : "Back to Schemes Directory"}</span>
      </Link>

      <div className="ja-card p-6 sm:p-8 space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="ja-badge bg-emerald-50 text-primary capitalize">
            {scheme.scheme_type} · {scheme.applicability}
          </span>
          <span className="ja-badge bg-slate-100 text-secondary capitalize">
            {lang === "hi" ? "स्थिति:" : "Status:"} {scheme.information_status}
          </span>
          {scheme.last_verified_at && (
            <span className="text-muted tabular-nums">
              {lang === "hi" ? "सत्यापित:" : "Last verified:"} {scheme.last_verified_at.slice(0, 10)}
            </span>
          )}
        </div>

        <h1 className="text-2xl sm:text-3xl font-semibold text-secondary tracking-tight">
          {lang === "hi" ? scheme.title_hi : scheme.title_en}
        </h1>
        <p className="text-sm text-muted">
          {lang === "hi" ? "उत्तरदायी विभाग:" : "Responsible department:"} {scheme.responsible_department}
        </p>
        <p className="text-base text-ink leading-relaxed">
          {lang === "hi" ? scheme.summary_hi : scheme.summary_en}
        </p>

        <div className="pt-2 flex flex-wrap gap-3">
          <a
            href={scheme.official_application_url}
            target="_blank"
            rel="noopener noreferrer"
            className="ja-btn-primary h-11 px-5"
          >
            <span>{lang === "hi" ? "आधिकारिक आवेदन पोर्टल" : "Official Application Portal"}</span>
            <ExternalLink className="w-4 h-4" strokeWidth={1.5} />
          </a>
          <Link
            href={`/assistant?q=${encodeURIComponent(`Help me with ${scheme.title_en}`)}`}
            className="ja-btn-secondary h-11 px-5"
          >
            {lang === "hi" ? "इस योजना के बारे में पूछें" : "Ask AI About This Scheme"}
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="ja-card p-6 space-y-3">
          <h2 className="font-semibold text-lg text-secondary">
            {lang === "hi" ? "लाभ" : "Benefits"}
          </h2>
          <p className="text-sm text-ink leading-relaxed">
            {lang === "hi" ? scheme.benefits_hi : scheme.benefits_en}
          </p>
          <h2 className="font-semibold text-lg text-secondary pt-3">
            {lang === "hi" ? "आधिकारिक पात्रता मानदंड" : "Official Eligibility Criteria"}
          </h2>
          <p className="text-sm text-ink leading-relaxed">
            {lang === "hi" ? scheme.eligibility_summary_hi : scheme.eligibility_summary_en}
          </p>
        </div>

        <div className="ja-card p-6 space-y-3">
          <h2 className="font-semibold text-lg text-secondary flex items-center gap-2">
            <FileCheck2 className="w-5 h-5 text-primary" strokeWidth={1.5} />
            <span>{lang === "hi" ? "आवश्यक दस्तावेज़" : "Required Documents"}</span>
          </h2>
          <ul className="space-y-2.5">
            {scheme.required_documents?.map((doc: any) => (
              <li key={doc.id} className="text-sm border-b border-slate-100 pb-2 last:border-none">
                <div className="font-semibold text-secondary flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-primary shrink-0" strokeWidth={1.5} />
                  <span>{lang === "hi" ? doc.name_hi : doc.name_en}</span>
                </div>
                <span className="text-xs text-muted ml-5">
                  {lang === "hi" ? "जारीकर्ता:" : "Issuing authority:"} {doc.issuing_authority}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="ja-card p-6 space-y-2">
        <h2 className="font-semibold text-lg text-secondary">
          {lang === "hi" ? "चरण-दर-चरण आवेदन प्रक्रिया" : "Step-by-Step Application Procedure"}
        </h2>
        <p className="text-sm text-ink leading-relaxed">
          {lang === "hi" ? scheme.application_process_hi : scheme.application_process_en}
        </p>
      </div>

      {scheme.eligibility_rules?.length > 0 && (
        <div className="ja-card p-6 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-primary" strokeWidth={1.5} />
            <h2 className="font-semibold text-lg text-secondary">
              {lang === "hi" ? "प्रारंभिक पात्रता जांच" : "Preliminary Eligibility Checker"}
            </h2>
          </div>
          <form onSubmit={checkEligibility} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {scheme.eligibility_rules.map((rule: any) => (
                <div key={rule.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                  <label className="block text-sm font-medium text-secondary mb-2">
                    {lang === "hi" ? rule.label_hi : rule.label_en}
                  </label>
                  {rule.operator === "bool" ? (
                    <select
                      value={profile[rule.rule_key] === undefined ? "" : String(profile[rule.rule_key])}
                      onChange={(e) =>
                        setProfile({
                          ...profile,
                          [rule.rule_key]: e.target.value === "" ? undefined : e.target.value === "true",
                        })
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                    >
                      <option value="">Select Yes / No</option>
                      <option value="true">Yes</option>
                      <option value="false">No</option>
                    </select>
                  ) : (
                    <input
                      type={rule.operator === "eq" ? "text" : "number"}
                      placeholder={rule.operator === "eq" ? "e.g., UP or MH" : "Enter value"}
                      value={profile[rule.rule_key] ?? ""}
                      onChange={(e) => setProfile({ ...profile, [rule.rule_key]: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                    />
                  )}
                </div>
              ))}
            </div>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800"
            >
              Check Preliminary Eligibility
            </button>
          </form>

          {eligResult && (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 space-y-2">
              <p className="font-bold text-secondary">
                Result:{" "}
                <span className="text-primary uppercase">{eligResult.overall_assessment.replace("_", " ")}</span>
              </p>
              <ul className="text-sm space-y-1">
                {eligResult.rule_results.map((rr: any) => (
                  <li key={rr.rule_key}>
                    • {rr.label}: <strong>{rr.status}</strong>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-muted">{eligResult.disclaimer}</p>
            </div>
          )}
        </div>
      )}

      <div className="bg-slate-100 border border-slate-200 rounded-xl p-4 text-xs text-muted">
        Official Source: <strong>{scheme.official_source?.publisher_name}</strong> ({scheme.official_source?.base_url}) · Last Verified: {scheme.last_verified_at?.slice(0, 10)}
      </div>
    </div>
  );
}

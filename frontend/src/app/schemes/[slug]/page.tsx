"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, ExternalLink, FileCheck2, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function SchemeDetailPage() {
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
    return <div className="max-w-5xl mx-auto px-4 py-12 text-muted">Loading scheme details...</div>;
  }

  if (!scheme) {
    return (
      <div className="max-w-5xl mx-auto px-4 py-12 space-y-4">
        <p className="text-lg font-semibold text-secondary">Scheme not found.</p>
        <Link href="/schemes" className="text-primary font-semibold hover:underline">
          ← Back to Schemes Directory
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <Link href="/schemes" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
        <ArrowLeft className="w-4 h-4" /> Back to Schemes Directory
      </Link>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-primary font-semibold uppercase">
            {scheme.scheme_type} · {scheme.applicability}
          </span>
          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-secondary font-medium">
            Status: {scheme.information_status}
          </span>
          <span className="text-muted">Last Verified: {scheme.last_verified_at?.slice(0, 10)}</span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-bold text-secondary">
          {lang === "hi" ? scheme.title_hi : scheme.title_en}
        </h1>
        <p className="text-sm text-muted">Responsible Department: {scheme.responsible_department}</p>
        <p className="text-base text-ink leading-relaxed">
          {lang === "hi" ? scheme.summary_hi : scheme.summary_en}
        </p>

        <div className="pt-2 flex flex-wrap gap-3">
          <a
            href={scheme.official_application_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800"
          >
            Official Application Portal <ExternalLink className="w-4 h-4" />
          </a>
          <Link
            href={`/assistant?q=${encodeURIComponent(`Help me with ${scheme.title_en}`)}`}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-slate-300 text-secondary font-semibold text-sm hover:bg-slate-50"
          >
            Ask AI About This Scheme
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3">
          <h2 className="font-bold text-lg text-secondary">Benefits</h2>
          <p className="text-sm text-ink leading-relaxed">
            {lang === "hi" ? scheme.benefits_hi : scheme.benefits_en}
          </p>
          <h2 className="font-bold text-lg text-secondary pt-3">Official Eligibility Criteria</h2>
          <p className="text-sm text-ink leading-relaxed">
            {lang === "hi" ? scheme.eligibility_summary_hi : scheme.eligibility_summary_en}
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3">
          <h2 className="font-bold text-lg text-secondary flex items-center gap-2">
            <FileCheck2 className="w-5 h-5 text-primary" /> Required Documents
          </h2>
          <ul className="space-y-2.5">
            {scheme.required_documents?.map((doc: any) => (
              <li key={doc.id} className="text-sm border-b border-slate-100 pb-2 last:border-none">
                <div className="font-semibold text-secondary flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-accent shrink-0" />
                  <span>{lang === "hi" ? doc.name_hi : doc.name_en}</span>
                </div>
                <span className="text-xs text-muted ml-5">Issuing Authority: {doc.issuing_authority}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Application Procedure */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-2">
        <h2 className="font-bold text-lg text-secondary">Step-by-Step Application Procedure</h2>
        <p className="text-sm text-ink leading-relaxed">
          {lang === "hi" ? scheme.application_process_hi : scheme.application_process_en}
        </p>
      </div>

      {/* Interactive Eligibility Check */}
      {scheme.eligibility_rules?.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-primary" />
            <h2 className="font-bold text-lg text-secondary">Preliminary Eligibility Checker</h2>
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

      {/* Official Source Attribution */}
      <div className="bg-slate-100 border border-slate-200 rounded-xl p-4 text-xs text-muted">
        Official Source: <strong>{scheme.official_source?.publisher_name}</strong> ({scheme.official_source?.base_url}) · Last Verified: {scheme.last_verified_at?.slice(0, 10)}
      </div>
    </div>
  );
}

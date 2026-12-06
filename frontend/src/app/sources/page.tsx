"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, ExternalLink, Flag, PhoneCall, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Breadcrumbs } from "@/components/Breadcrumbs";

const NATIONAL_HELPLINES = [
  { name: "Cyber Crime Helpline", number: "1930", scope: "Financial fraud & cyber complaints (cybercrime.gov.in)" },
  { name: "PM-JAY Ayushman Bharat", number: "14555", scope: "Hospital empanelment & health card assistance" },
  { name: "PM-KISAN Farmer Helpline", number: "155261", scope: "Installment status, e-KYC & DBT verification" },
  { name: "National Consumer Helpline", number: "1915", scope: "Consumer disputes & e-commerce grievances" },
  { name: "Women Helpline (All India)", number: "181", scope: "24x7 emergency & support assistance" },
  { name: "Childline India", number: "1098", scope: "Emergency child protection & assistance" },
  { name: "NFSA / Ration Card", number: "1967", scope: "ONORC & PDS ration grievance support" },
  { name: "CPGRAMS Central Portal", number: "pgportal.gov.in", scope: "Official Central & State public grievance portal" },
];

export default function SourcesPage() {
  const [data, setData] = useState<{ sources: any[]; verified_articles: any[] }>({
    sources: [],
    verified_articles: [],
  });
  const [reportEntity, setReportEntity] = useState("general");
  const [reason, setReason] = useState("");
  const [details, setDetails] = useState("");
  const [email, setEmail] = useState("");
  const [reportMsg, setReportMsg] = useState("");

  useEffect(() => {
    apiFetch("/sources")
      .then((res) => setData(res))
      .catch(() => {});
  }, []);

  const submitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setReportMsg("");
    try {
      await apiFetch("/reports", {
        method: "POST",
        body: JSON.stringify({
          entity_type: "knowledge_article",
          entity_id: reportEntity,
          reporter_email: email || null,
          reason,
          details,
        }),
      });
      setReportMsg("Thank you! Your accuracy report has been logged for independent reviewer verification.");
      setReason("");
      setDetails("");
    } catch (err: any) {
      setReportMsg(err.message || "Could not submit report.");
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <Breadcrumbs items={[{ labelEn: "Sources & Helplines", labelHi: "स्रोत एवं हेल्पलाइन" }]} />
      <div className="ja-card p-6 sm:p-8">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-primary bg-emerald-50 px-3 py-1 rounded-full">
          <ShieldCheck className="w-3.5 h-3.5" /> Source Verification Architecture
        </span>
        <h1 className="text-3xl font-semibold text-secondary mt-3">Knowledge & Official Sources Registry</h1>
        <p className="text-muted mt-2 max-w-3xl">
          Every published article, scheme rule, and diagnostic step on JanAdhikar is backed by official government portals (.gov.in / .nic.in / statutory bodies) and undergoes independent author → reviewer → approver verification.
        </p>
      </div>

      {/* Verified National Citizen Helplines */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <PhoneCall className="w-5 h-5 text-primary" strokeWidth={1.5} aria-hidden="true" />
          <h2 className="text-xl font-semibold text-secondary">National Citizen Helplines</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {NATIONAL_HELPLINES.map((h) => (
            <div key={h.name} className="ja-card p-4 space-y-1">
              <div className="text-xs font-medium text-muted">{h.name}</div>
              <div className="text-lg font-semibold text-primary tabular-nums">{h.number}</div>
              <p className="text-xs text-muted leading-relaxed">{h.scope}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Official Publishers */}
      <section className="space-y-4">
        <h2 className="text-xl font-bold text-secondary">Approved Official Publishers ({data.sources.length})</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.sources.map((s) => (
            <div key={s.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
              <div className="text-xs font-semibold uppercase text-primary">{s.source_type.replace("_", " ")}</div>
              <h3 className="font-bold text-secondary mt-1">{s.publisher_name}</h3>
              <a
                href={s.base_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-primary hover:underline inline-flex items-center gap-1 mt-2"
              >
                {s.base_url} <ExternalLink className="w-3 h-3" />
              </a>
              <p className="text-[11px] text-muted mt-1">Last Checked: {s.last_checked_at?.slice(0, 10)}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Verified Knowledge Base Articles */}
      <section className="space-y-4">
        <h2 className="text-xl font-bold text-secondary">
          Verified Knowledge Base Records ({data.verified_articles.length})
        </h2>
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-muted">
                <tr>
                  <th className="px-4 py-3">Knowledge Record</th>
                  <th className="px-4 py-3">Publisher</th>
                  <th className="px-4 py-3">Jurisdiction</th>
                  <th className="px-4 py-3">Verified Date</th>
                  <th className="px-4 py-3">Official Link</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.verified_articles.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50/50">
                    <td className="px-4 py-3 font-medium text-secondary">
                      <span className="inline-flex items-center gap-1.5">
                        <CheckCircle2 className="w-4 h-4 text-accent shrink-0" />
                        {a.title_en}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-muted">{a.publisher}</td>
                    <td className="px-4 py-3 capitalize">{a.jurisdiction}</td>
                    <td className="px-4 py-3 text-muted">{a.verified_at?.slice(0, 10)}</td>
                    <td className="px-4 py-3">
                      <a
                        href={a.evidence_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-primary font-semibold hover:underline inline-flex items-center gap-1"
                      >
                        Source <ExternalLink className="w-3 h-3" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Public Report Incorrect Info Form */}
      <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm max-w-2xl">
        <div className="flex items-center gap-2 mb-3">
          <Flag className="w-5 h-5 text-primary" />
          <h2 className="text-lg font-bold text-secondary">Report Outdated or Incorrect Information</h2>
        </div>
        <form onSubmit={submitReport} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-secondary mb-1">Related Article / Topic</label>
            <select
              value={reportEntity}
              onChange={(e) => setReportEntity(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="general">General / Scheme Directory</option>
              {data.verified_articles.map((a) => (
                <option key={a.slug} value={a.slug}>
                  {a.title_en}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-secondary mb-1">Reason *</label>
            <input
              type="text"
              required
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g., Official portal URL changed / eligibility rule updated"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-secondary mb-1">Details & Official Reference *</label>
            <textarea
              required
              rows={3}
              value={details}
              onChange={(e) => setDetails(e.target.value)}
              placeholder="Describe what needs correction and share the official circular/URL if available."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-secondary mb-1">Email (optional)</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          {reportMsg && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-primary font-medium">
              {reportMsg}
            </div>
          )}
          <button type="submit" className="px-5 py-2.5 rounded-xl bg-secondary text-white text-sm font-semibold hover:bg-slate-800">
            Submit Verification Report
          </button>
        </form>
      </section>
    </div>
  );
}

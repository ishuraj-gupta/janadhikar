"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AlertTriangle, CheckCircle2, Download, Printer } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { Breadcrumbs } from "@/components/Breadcrumbs";

function DocumentGeneratorInner() {
  const { lang, accessToken, user } = useApp();
  const searchParams = useSearchParams();
  const initialTpl = searchParams.get("template") || "";

  const [templates, setTemplates] = useState<any[]>([]);
  const [selectedSlug, setSelectedSlug] = useState(initialTpl);
  const [docLang, setDocLang] = useState<"en" | "hi">(lang);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [previewText, setPreviewText] = useState("");
  const [previewTitle, setPreviewTitle] = useState("");
  const [requiredDocs, setRequiredDocs] = useState<string[]>([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [error, setError] = useState("");
  const [authRequired, setAuthRequired] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    apiFetch("/templates")
      .then((res) => {
        const list = res.items || [];
        setTemplates(list);
        if (!selectedSlug && list.length > 0) {
          setSelectedSlug(list[0].slug);
        }
      })
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const currentTpl = templates.find((t) => t.slug === selectedSlug);

  useEffect(() => {
    if (!currentTpl) return;
    const defaults: Record<string, string> = {};
    for (const f of currentTpl.fields_schema || []) {
      if (f.default) defaults[f.key] = f.default;
    }
    setFields(defaults);
    setRequiredDocs(currentTpl.required_documents || []);
    setPreviewText("");
  }, [selectedSlug, templates]); // eslint-disable-line react-hooks/exhaustive-deps

  const generateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentTpl) return;
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch("/ai/draft", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          template_slug: currentTpl.slug,
          language: docLang,
          fields,
        }),
      });
      setPreviewTitle(res.title);
      setPreviewText(res.rendered_content);
      setRequiredDocs(res.required_documents || []);
      setDisclaimer(res.disclaimer || "");
      setAuthRequired(false);
    } catch (err: any) {
      if (err?.status === 401) {
        setAuthRequired(true);
      }
      setError(err.message || "Unable to generate draft.");
    } finally {
      setLoading(false);
    }
  };

  const downloadTextFile = () => {
    if (!previewText) return;
    const blob = new Blob([`${previewTitle}\n${"=".repeat(40)}\n\n${previewText}\n\n---\n${disclaimer}`], {
      type: "text/plain;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${selectedSlug}-${docLang}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="no-print">
        <div className="mb-2">
          <span className="ja-badge bg-slate-100 text-secondary">
            {lang === "hi"
              ? "सूचनात्मक ड्राफ्ट टेम्पलेट · आधिकारिक सरकारी फॉर्म नहीं"
              : "Informational draft template · Not an official govt form"}
          </span>
        </div>
        <Breadcrumbs items={[{ labelEn: "Document Generator", labelHi: "दस्तावेज़ जनरेटर" }]} />
        <h1 className="text-3xl font-semibold text-secondary tracking-tight">
          {lang === "hi" ? "आवेदन एवं शिकायत पत्र जनरेटर" : "Application & Document Generator"}
        </h1>
        <p className="text-muted mt-2">
          {lang === "hi"
            ? "हिंदी या अंग्रेजी में पेशेवर सरकारी आवेदन, सुधार अनुरोध और शिकायत पत्र तैयार करें, संपादित करें और PDF के रूप में प्रिंट/डाउनलोड करें।"
            : "Prepare editable, print-ready Hindi & English applications, grievance letters, and correction requests with required document checklists."}
        </p>
        {!user && (
          <div className="mt-3 bg-emerald-50 border border-emerald-200 rounded-xl p-3 flex flex-wrap items-center justify-between gap-2 text-xs text-emerald-900">
            <span>
              {lang === "hi"
                ? "मुफ़्त पूर्वावलोकन: बिना साइन इन के 1 नमूना पत्र बनाएं — असीमित पत्रों के लिए मुफ़्त साइन इन करें।"
                : "Free Preview: Generate 1 sample letter without an account — sign in free for unlimited drafts."}
            </span>
            <Link href="/login" className="font-semibold text-primary hover:underline">
              {lang === "hi" ? "मुफ़्त साइन इन करें →" : "Sign in free →"}
            </Link>
          </div>
        )}
        {authRequired && error && (
          <div className="mt-3 p-4 rounded-xl bg-amber-50 border border-amber-200 space-y-2.5">
            <p className="text-sm font-semibold text-secondary">{error}</p>
            <div className="flex flex-wrap gap-2">
              <Link
                href="/login"
                className="px-4 py-2 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
              >
                {lang === "hi" ? "साइन इन करें" : "Sign In (Google / Email)"}
              </Link>
              <Link
                href="/register"
                className="px-4 py-2 rounded-lg bg-white border border-slate-300 text-secondary text-xs font-semibold hover:bg-slate-50"
              >
                {lang === "hi" ? "मुफ़्त खाता बनाएं" : "Create Free Account"}
              </Link>
            </div>
          </div>
        )}

        <div className="mt-4 bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2.5 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" strokeWidth={1.5} />
          <span>
            {lang === "hi"
              ? "कभी भी आधार नंबर, OTP, बैंकिंग पिन या पासवर्ड दर्ज न करें। सख्त सुरक्षा जांच के साथ स्थानीय-प्रथम ड्राफ्ट निर्माण।"
              : "Never enter Aadhaar numbers, OTPs, banking PINs, or account passwords. Local-first generation with strict safety validation."}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Form Panel */}
        <div className="lg:col-span-5 ja-card p-6 space-y-5 no-print">
          <div>
            <label htmlFor="tpl-select" className="block text-sm font-semibold text-secondary mb-1.5">
              {lang === "hi" ? "दस्तावेज़ टेम्पलेट चुनें" : "Select Document Template"}
            </label>
            <select
              id="tpl-select"
              value={selectedSlug}
              onChange={(e) => setSelectedSlug(e.target.value)}
              className="ja-input"
            >
              {templates.map((t) => (
                <option key={t.slug} value={t.slug}>
                  {docLang === "hi" ? t.title_hi : t.title_en}
                </option>
              ))}
            </select>
          </div>

          <div>
            <span className="block text-sm font-semibold text-secondary mb-1.5">
              {lang === "hi" ? "पत्र की भाषा" : "Template Language"}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setDocLang("en")}
                className={`flex-1 py-2 rounded-lg text-sm font-semibold border transition-colors duration-150 ${
                  docLang === "en" ? "bg-primary text-white border-primary" : "bg-white text-secondary border-slate-300 hover:bg-slate-50"
                }`}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => setDocLang("hi")}
                className={`flex-1 py-2 rounded-lg text-sm font-semibold border transition-colors duration-150 ${
                  docLang === "hi" ? "bg-primary text-white border-primary" : "bg-white text-secondary border-slate-300 hover:bg-slate-50"
                }`}
              >
                हिन्दी (Hindi)
              </button>
            </div>
          </div>

          {currentTpl && (
            <form onSubmit={generateDraft} className="space-y-3.5">
              {currentTpl.fields_schema?.map((f: any) => (
                <div key={f.key}>
                  <label className="block text-xs font-semibold text-secondary mb-1">
                    {docLang === "hi" ? f.label_hi : f.label_en}
                    {f.required && <span className="text-danger"> *</span>}
                  </label>
                  <input
                    type="text"
                    required={!!f.required}
                    value={fields[f.key] || ""}
                    onChange={(e) => setFields({ ...fields, [f.key]: e.target.value })}
                    className="ja-input"
                  />
                </div>
              ))}

              {error && (
                <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-danger">{error}</div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="ja-btn-primary w-full h-11"
              >
                {loading
                  ? lang === "hi"
                    ? "तैयार हो रहा है..."
                    : "Generating..."
                  : lang === "hi"
                    ? "संपादन योग्य पूर्वावलोकन बनाएं"
                    : "Generate Editable Preview"}
              </button>
            </form>
          )}
        </div>

        {/* Editable Print-Ready Preview */}
        <div className="lg:col-span-7 space-y-5">
          <div className="ja-card p-6 print-document-sheet space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3 no-print">
              <h2 className="font-semibold text-lg text-secondary">
                {previewTitle || (lang === "hi" ? "दस्तावेज़ पूर्वावलोकन" : "Document Preview")}
              </h2>
              {previewText && (
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => window.print()}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-secondary text-white text-xs font-semibold hover:bg-slate-800 transition-colors duration-150"
                  >
                    <Printer className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "प्रिंट / PDF सहेजें" : "Print / Save PDF"}
                  </button>
                  <button
                    type="button"
                    onClick={downloadTextFile}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 text-secondary text-xs font-semibold hover:bg-slate-50"
                  >
                    <Download className="w-3.5 h-3.5" /> Download .TXT
                  </button>
                </div>
              )}
            </div>

            {previewText ? (
              <>
                <textarea
                  value={previewText}
                  onChange={(e) => setPreviewText(e.target.value)}
                  rows={18}
                  aria-label="Editable document preview"
                  className="w-full font-sans text-sm text-ink leading-relaxed border border-slate-200 rounded-xl p-4 focus:outline-none focus:ring-2 focus:ring-primary"
                />
                {disclaimer && (
                  <p className="text-xs text-muted border-t border-slate-100 pt-3">{disclaimer}</p>
                )}
              </>
            ) : (
              <div className="py-16 text-center text-sm text-muted">
                Fill the guided form on the left and click <strong>Generate Editable Preview</strong> to create your print-ready application or grievance letter.
              </div>
            )}
          </div>

          {requiredDocs.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm no-print">
              <h3 className="font-bold text-sm text-secondary mb-2.5">Required Enclosures Checklist</h3>
              <ul className="space-y-1.5 text-sm text-ink">
                {requiredDocs.map((d, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 text-accent shrink-0 mt-0.5" />
                    <span>{d}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function DocumentsPage() {
  return (
    <Suspense fallback={<div className="max-w-6xl mx-auto p-8 text-muted">Loading Document Generator...</div>}>
      <DocumentGeneratorInner />
    </Suspense>
  );
}

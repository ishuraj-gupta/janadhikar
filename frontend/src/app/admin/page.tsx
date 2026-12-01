"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function AdminDashboardPage() {
  const { user, accessToken, authReady, lang } = useApp();
  const [analytics, setAnalytics] = useState<any>(null);
  const [reviews, setReviews] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [schemes, setSchemes] = useState<any[]>([]);
  const [schemeQuery, setSchemeQuery] = useState("");
  const [schemeStatusFilter, setSchemeStatusFilter] = useState("all");
  const [userQuery, setUserQuery] = useState("");
  const [syncQueue, setSyncQueue] = useState<any[]>([]);
  const [syncRunning, setSyncRunning] = useState(false);
  const [categories, setCategories] = useState<any[]>([]);
  const [statesList, setStatesList] = useState<any[]>([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [errMsg, setErrMsg] = useState("");

  // New Scheme Form
  const [schTitle, setSchTitle] = useState("");
  const [schType, setSchType] = useState<"central" | "state" | "joint">("central");
  const [schStateCode, setSchStateCode] = useState("");
  const [schCategory, setSchCategory] = useState("pensions");
  const [schDept, setSchDept] = useState("");
  const [schUrl, setSchUrl] = useState("https://");
  const [schSummary, setSchSummary] = useState("");
  const [schBenefits, setSchBenefits] = useState("");
  const [schEligibility, setSchEligibility] = useState("");
  const [schProcess, setSchProcess] = useState("");

  // New Knowledge Draft Form
  const [slug, setSlug] = useState("");
  const [titleEn, setTitleEn] = useState("");
  const [titleHi, setTitleHi] = useState("");
  const [bodyEn, setBodyEn] = useState("");
  const [bodyHi, setBodyHi] = useState("");
  const [evidenceUrl, setEvidenceUrl] = useState("https://www.india.gov.in");

  const loadAll = async () => {
    if (!user || user.role === "citizen") return;
    try {
      const [an, rv] = await Promise.all([
        apiFetch("/admin/analytics", { token: accessToken }),
        apiFetch("/admin/reviews", { token: accessToken }),
      ]);
      setAnalytics(an);
      setReviews(rv.items || []);

      apiFetch("/admin/reports", { token: accessToken }).then((r) => setReports(r.items || [])).catch(() => {});
      apiFetch("/admin/audit-logs", { token: accessToken }).then((r) => setAuditLogs(r.items || [])).catch(() => {});
      apiFetch("/admin/users", { token: accessToken }).then((r) => setUsers(r.items || [])).catch(() => {});
      apiFetch("/admin/schemes", { token: accessToken }).then((r) => setSchemes(r.items || [])).catch(() => {});
      apiFetch("/admin/scheme-sync/queue", { token: accessToken }).then((r) => setSyncQueue(r.items || [])).catch(() => {});
      apiFetch("/categories").then((r) => setCategories(r.items || [])).catch(() => {});
      apiFetch("/states").then((r) => setStatesList(r.items || [])).catch(() => {});
    } catch (e: any) {
      setErrMsg(e.message || "Failed to load admin console.");
    }
  };

  useEffect(() => {
    if (authReady) {
      loadAll();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authReady, accessToken, user?.role]);

  if (!authReady) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-14 text-center text-sm text-muted">
        {lang === "hi" ? "प्रशासनिक पहुंच सत्यापित की जा रही है..." : "Verifying administrative access..."}
      </div>
    );
  }

  if (!user || user.role === "citizen") {
    return (
      <div className="max-w-3xl mx-auto px-4 py-14">
        <div className="ja-card p-8 text-center space-y-4">
          <div className="w-11 h-11 rounded-lg bg-slate-100 text-secondary mx-auto flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" strokeWidth={1.5} />
          </div>
          <h1 className="text-2xl font-semibold text-secondary tracking-tight">
            {lang === "hi" ? "प्रतिबंधित प्रशासनिक कंसोल" : "Restricted Administrative Console"}
          </h1>
          <p className="text-sm text-muted max-w-xl mx-auto leading-relaxed">
            {lang === "hi"
              ? "भूमिका-आधारित पहुंच नियंत्रण (RBAC) के लिए अधिकृत संपादक, समीक्षक, अनुमोदक या एडमिन भूमिका आवश्यक है।"
              : "Role-based access control requires an authorized editorial, reviewer, approver, or admin role."}
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <Link href="/login" className="ja-btn-primary bg-secondary hover:bg-slate-800">
              {lang === "hi" ? "एडमिन साइन इन" : "Sign In with Admin Credentials"}
            </Link>
            <Link href="/" className="ja-btn-secondary">
              {lang === "hi" ? "मुख्य पृष्ठ" : "Return Home"}
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const createDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setStatusMsg("");
    try {
      await apiFetch("/admin/knowledge", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          slug,
          title_en: titleEn,
          title_hi: titleHi,
          body_en: bodyEn,
          body_hi: bodyHi,
          category_slug: "pensions",
          source_domain: "india.gov.in",
          evidence_url: evidenceUrl,
          jurisdiction_level: "national",
        }),
      });
      setStatusMsg("Knowledge article draft created.");
      setSlug("");
      setTitleEn("");
      setTitleHi("");
      setBodyEn("");
      setBodyHi("");
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message);
    }
  };

  const workflowAction = async (id: string, action: "submit-review" | "approve" | "publish") => {
    setErrMsg("");
    setStatusMsg("");
    try {
      await apiFetch(`/admin/knowledge/${id}/${action}`, {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ notes: `Action ${action} via Admin Console` }),
      });
      setStatusMsg(`Knowledge article action '${action}' completed.`);
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message);
    }
  };

  const updateReport = async (id: string, status: string) => {
    await apiFetch(`/admin/reports/${id}`, {
      method: "PATCH",
      token: accessToken,
      body: JSON.stringify({ status }),
    });
    loadAll();
  };

  const createScheme = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setStatusMsg("");
    try {
      await apiFetch("/admin/schemes", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          title_en: schTitle,
          scheme_type: schType,
          state_code: schType === "state" ? schStateCode : schStateCode || null,
          category_slug: schCategory,
          responsible_department: schDept,
          official_application_url: schUrl,
          summary_en: schSummary,
          benefits_en: schBenefits,
          eligibility_summary_en: schEligibility,
          application_process_en: schProcess,
          publish_immediately: true,
        }),
      });
      setStatusMsg("Verified scheme added and published.");
      setSchTitle("");
      setSchDept("");
      setSchUrl("https://");
      setSchSummary("");
      setSchBenefits("");
      setSchEligibility("");
      setSchProcess("");
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to create scheme.");
    }
  };

  const schemeAction = async (id: string, action: "archive" | "publish" | "delete") => {
    setErrMsg("");
    setStatusMsg("");
    try {
      if (action === "delete") {
        await apiFetch(`/admin/schemes/${id}`, { method: "DELETE", token: accessToken });
        setStatusMsg("Scheme permanently deleted.");
      } else {
        await apiFetch(`/admin/schemes/${id}/${action}`, { method: "POST", token: accessToken });
        setStatusMsg(`Scheme ${action === "archive" ? "archived (hidden from public)" : "published"}.`);
      }
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to update scheme.");
    }
  };

  const runOfficialSync = async () => {
    setSyncRunning(true);
    setErrMsg("");
    setStatusMsg("");
    try {
      const res = await apiFetch("/admin/scheme-sync/run", { method: "POST", token: accessToken });
      setStatusMsg(
        `Official source check finished: ${res.new_notices || 0} new notice(s), ${res.broken_url_alerts || 0} broken/closed URL alert(s) queued for review.`
      );
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message || "Official source check failed.");
    } finally {
      setSyncRunning(false);
    }
  };

  const handleSyncAction = async (id: string, action: "dismiss" | "archive-scheme") => {
    setErrMsg("");
    setStatusMsg("");
    try {
      await apiFetch(`/admin/scheme-sync/${id}/${action}`, { method: "POST", token: accessToken });
      setStatusMsg(action === "archive-scheme" ? "Scheme archived from pending alert." : "Queue item dismissed.");
      loadAll();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to process queue item.");
    }
  };

  const prefillFromNotice = (item: any) => {
    setSchTitle(item.title || "");
    setSchUrl(item.source_url || "https://");
    setSchSummary(item.summary || item.title || "");
    setStatusMsg("Pre-filled Add Scheme form from official notice. Review details & click Add & Publish.");
  };

  const filteredSchemes = schemes.filter((sch) => {
    const matchesStatus = schemeStatusFilter === "all" || sch.version_status === schemeStatusFilter;
    const q = schemeQuery.trim().toLowerCase();
    const matchesQuery =
      !q ||
      (sch.title_en || "").toLowerCase().includes(q) ||
      (sch.official_application_url || "").toLowerCase().includes(q) ||
      (sch.state_codes || []).join(" ").toLowerCase().includes(q);
    return matchesStatus && matchesQuery;
  });

  const filteredUsers = users.filter((u) => {
    const q = userQuery.trim().toLowerCase();
    return !q || (u.email || "").toLowerCase().includes(q) || (u.role || "").toLowerCase().includes(q);
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
      <div className="ja-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="ja-badge bg-emerald-50 text-primary">
            {lang === "hi" ? "RBAC शासन कंसोल" : "RBAC Governance Console"}
          </span>
          <h1 className="text-2xl sm:text-3xl font-semibold text-secondary tracking-tight mt-2">
            {lang === "hi" ? "जनअधिकार एडमिन एवं सत्यापन कंसोल" : "JanAdhikar Admin & Verification"}
          </h1>
          <p className="text-xs text-muted mt-1">
            {lang === "hi" ? "साइन इन:" : "Signed in as"} <strong className="font-semibold text-secondary">{user.full_name}</strong> ·{" "}
            {lang === "hi" ? "भूमिका:" : "Role:"} <span className="font-semibold text-primary capitalize">{user.role.replace(/_/g, " ")}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <a href="#sync-queue" className="ja-btn-secondary h-9 px-3 text-xs">{lang === "hi" ? "समीक्षा कतार" : "Source Queue"}</a>
          <a href="#schemes-mgr" className="ja-btn-secondary h-9 px-3 text-xs">{lang === "hi" ? "योजना प्रबंधक" : "Schemes"}</a>
          <a href="#kb-workflow" className="ja-btn-secondary h-9 px-3 text-xs">{lang === "hi" ? "ज्ञान सत्यापन" : "Knowledge"}</a>
          <a href="#reports-audit" className="ja-btn-secondary h-9 px-3 text-xs">{lang === "hi" ? "रिपोर्ट व ऑडिट" : "Reports & Audit"}</a>
        </div>
      </div>

      {statusMsg && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-primary">{statusMsg}</div>}
      {errMsg && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-danger">{errMsg}</div>}

      {/* Analytics Cards */}
      {analytics && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {[
            [lang === "hi" ? "प्रकाशित ज्ञान लेख" : "Published KB", analytics.articles_published],
            [lang === "hi" ? "समीक्षा लंबित" : "Pending Review", analytics.articles_pending_review],
            [lang === "hi" ? "सत्यापित योजनाएं" : "Verified Schemes", analytics.schemes_count],
            [lang === "hi" ? "राज्य व UT" : "States & UTs", analytics.states_count],
            [lang === "hi" ? "खुली रिपोर्ट" : "Open Reports", analytics.open_reports],
          ].map(([label, val]) => (
            <div key={String(label)} className="ja-card p-4">
              <div className="text-xs text-muted">{label}</div>
              <div className="text-2xl font-semibold text-secondary tabular-nums mt-1">{val}</div>
            </div>
          ))}
        </div>
      )}

      {/* Official Source Check & Pending Review Queue */}
      <section id="sync-queue" className="ja-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-secondary">
              {lang === "hi" ? "आधिकारिक स्रोत जांच एवं समीक्षा कतार" : "Official Source Check & Pending Review Queue"}
            </h2>
            <p className="text-xs text-muted">
              Monitors official .gov.in feeds (PIB) and checks existing scheme portals. Nothing is auto-published — verify and act in one click.
            </p>
          </div>
          <button
            type="button"
            disabled={syncRunning}
            onClick={runOfficialSync}
            className="px-4 py-2 rounded-xl bg-secondary text-white text-xs sm:text-sm font-semibold hover:bg-slate-800 disabled:opacity-50"
          >
            {syncRunning ? "Checking Official Feeds..." : "Check Official Sources Now"}
          </button>
        </div>

        {syncQueue.filter((q) => q.status === "pending").length === 0 ? (
          <p className="text-xs text-muted bg-slate-50 border border-slate-200 rounded-xl p-4">
            No pending official notices or broken-URL alerts right now.
          </p>
        ) : (
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs sm:text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-muted">
                <tr>
                  <th className="px-3 py-2.5">Notice / Alert</th>
                  <th className="px-3 py-2.5">Source</th>
                  <th className="px-3 py-2.5">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {syncQueue
                  .filter((q) => q.status === "pending")
                  .map((q) => (
                    <tr key={q.id}>
                      <td className="px-3 py-2.5">
                        <div className="font-medium text-secondary">{q.title}</div>
                        {q.summary && <div className="text-xs text-muted line-clamp-2 mt-0.5">{q.summary}</div>}
                        <a
                          href={q.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs text-primary hover:underline break-all"
                        >
                          {q.source_url}
                        </a>
                      </td>
                      <td className="px-3 py-2.5 text-xs">
                        <span className="font-semibold text-secondary">{q.source_name}</span>
                        <div className="text-muted uppercase mt-0.5">{q.candidate_type.replace(/_/g, " ")}</div>
                      </td>
                      <td className="px-3 py-2.5 flex flex-wrap gap-1.5">
                        {q.candidate_type === "broken_url_alert" ? (
                          <button
                            type="button"
                            onClick={() => handleSyncAction(q.id, "archive-scheme")}
                            className="px-2.5 py-1 rounded bg-amber-50 text-amber-800 hover:bg-amber-100 text-xs font-semibold"
                          >
                            Archive Scheme
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => prefillFromNotice(q)}
                            className="px-2.5 py-1 rounded bg-emerald-100 text-primary hover:bg-emerald-200 text-xs font-semibold"
                          >
                            Review &amp; Pre-fill
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleSyncAction(q.id, "dismiss")}
                          className="px-2.5 py-1 rounded bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-semibold"
                        >
                          Dismiss
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Central & State Schemes Manager */}
      <section id="schemes-mgr" className="ja-card p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-secondary">
              {lang === "hi" ? "केंद्र एवं राज्य योजना प्रबंधक" : "Central & State Schemes Manager"}
            </h2>
            <p className="text-xs text-muted">
              {lang === "hi"
                ? "सत्यापित नई योजनाएं जोड़ें (आधिकारिक https:// लिंक आवश्यक) या बंद योजनाओं को संग्रह/हटाएं।"
                : "Add newly launched verified schemes (requires an official https:// link) or archive/delete discontinued schemes."}
            </p>
          </div>
          <span className="ja-badge bg-emerald-50 text-primary tabular-nums">
            {filteredSchemes.length} / {schemes.length} {lang === "hi" ? "योजनाएं" : "Schemes"}
          </span>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={schemeQuery}
            onChange={(e) => setSchemeQuery(e.target.value)}
            placeholder={lang === "hi" ? "योजना, राज्य कोड या URL खोजें" : "Filter schemes by name, state code, or URL"}
            className="ja-input sm:flex-1"
          />
          <select
            value={schemeStatusFilter}
            onChange={(e) => setSchemeStatusFilter(e.target.value)}
            aria-label="Filter schemes by status"
            className="ja-input sm:w-44"
          >
            <option value="all">{lang === "hi" ? "सभी स्थितियां" : "All statuses"}</option>
            <option value="published">{lang === "hi" ? "प्रकाशित" : "Published"}</option>
            <option value="archived">{lang === "hi" ? "संग्रहीत (Archived)" : "Archived"}</option>
            <option value="draft">{lang === "hi" ? "ड्राफ्ट" : "Draft"}</option>
          </select>
        </div>

        <form onSubmit={createScheme} className="grid grid-cols-1 md:grid-cols-2 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
          <input
            type="text"
            required
            value={schTitle}
            onChange={(e) => setSchTitle(e.target.value)}
            placeholder="Official Scheme Name (e.g., PM Surya Ghar Muft Bijli Yojana)"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <input
            type="text"
            required
            value={schDept}
            onChange={(e) => setSchDept(e.target.value)}
            placeholder="Responsible Ministry / State Department"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <div className="flex gap-2">
            <select
              value={schType}
              onChange={(e) => setSchType(e.target.value as "central" | "state" | "joint")}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm flex-1"
            >
              <option value="central">Central Scheme</option>
              <option value="state">State / UT Scheme</option>
              <option value="joint">Joint (Central + State)</option>
            </select>
            {schType !== "central" && (
              <select
                required={schType === "state"}
                value={schStateCode}
                onChange={(e) => setSchStateCode(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm flex-1"
              >
                <option value="">Select State / UT</option>
                {statesList.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.name_en} ({st.code})
                  </option>
                ))}
              </select>
            )}
          </div>
          <div className="flex gap-2">
            <select
              value={schCategory}
              onChange={(e) => setSchCategory(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm flex-1"
            >
              {categories.length > 0 ? (
                categories.map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.name_en}
                  </option>
                ))
              ) : (
                <option value="pensions">Social Security &amp; Pensions</option>
              )}
            </select>
            <input
              type="url"
              required
              value={schUrl}
              onChange={(e) => setSchUrl(e.target.value)}
              placeholder="Official https:// Portal URL"
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm flex-[2]"
            />
          </div>
          <textarea
            required
            rows={2}
            value={schSummary}
            onChange={(e) => setSchSummary(e.target.value)}
            placeholder="Official Summary (min 10 chars)"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <textarea
            required
            rows={2}
            value={schBenefits}
            onChange={(e) => setSchBenefits(e.target.value)}
            placeholder="Verified Benefits (e.g., ₹6,000/year DBT)"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <textarea
            required
            rows={2}
            value={schEligibility}
            onChange={(e) => setSchEligibility(e.target.value)}
            placeholder="Eligibility Rules Summary"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <textarea
            required
            rows={2}
            value={schProcess}
            onChange={(e) => setSchProcess(e.target.value)}
            placeholder="Official Application Steps"
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <div className="md:col-span-2 flex justify-end">
            <button type="submit" className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800">
              Add &amp; Publish Verified Scheme
            </button>
          </div>
        </form>

        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs text-muted font-medium">
              <tr>
                <th className="px-3 py-2.5">Scheme</th>
                <th className="px-3 py-2.5">Scope</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredSchemes.map((sch) => (
                <tr key={sch.id}>
                  <td className="px-3 py-2.5">
                    <div className="font-medium text-secondary">{sch.title_en}</div>
                    <a
                      href={sch.official_application_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-primary hover:underline break-all"
                    >
                      {sch.official_application_url}
                    </a>
                  </td>
                  <td className="px-3 py-2.5 capitalize text-xs">
                    {sch.scheme_type}
                    {sch.state_codes?.length > 0 ? ` (${sch.state_codes.join(", ")})` : ""}
                  </td>
                  <td className="px-3 py-2.5 capitalize text-xs font-semibold text-primary">
                    {sch.version_status}
                  </td>
                  <td className="px-3 py-2.5 flex flex-wrap gap-1.5">
                    {sch.version_status === "published" ? (
                      <button
                        type="button"
                        onClick={() => schemeAction(sch.id, "archive")}
                        className="px-2.5 py-1 rounded-md bg-amber-50 text-amber-800 hover:bg-amber-100 text-xs font-semibold transition-colors duration-150"
                      >
                        Archive
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => schemeAction(sch.id, "publish")}
                        className="px-2.5 py-1 rounded-md bg-emerald-100 text-primary hover:bg-emerald-200 text-xs font-semibold transition-colors duration-150"
                      >
                        Publish
                      </button>
                    )}
                    {user.role === "super_admin" && (
                      <button
                        type="button"
                        onClick={() => schemeAction(sch.id, "delete")}
                        className="px-2.5 py-1 rounded-md bg-red-50 text-danger hover:bg-red-100 text-xs font-semibold transition-colors duration-150"
                      >
                        Delete
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Editorial Workflow Table (Separation of Duties Enforced) */}
      <section id="kb-workflow" className="ja-card p-6 space-y-4">
        <h2 className="text-lg font-semibold text-secondary">
          {lang === "hi"
            ? "ज्ञान सत्यापन कार्यप्रवाह (लेखक ≠ अनुमोदक)"
            : "Knowledge Verification Workflow (Author ≠ Approver Enforced)"}
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs text-muted font-medium">
              <tr>
                <th className="px-3 py-2.5">Title</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Version</th>
                <th className="px-3 py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reviews.map((r) => (
                <tr key={r.id}>
                  <td className="px-3 py-2.5 font-medium text-secondary">{r.title_en}</td>
                  <td className="px-3 py-2.5 capitalize text-xs font-semibold text-primary">{r.status.replace(/_/g, " ")}</td>
                  <td className="px-3 py-2.5 tabular-nums">v{r.version}</td>
                  <td className="px-3 py-2.5 flex flex-wrap gap-1.5">
                    {r.status === "draft" && (
                      <button
                        type="button"
                        onClick={() => workflowAction(r.id, "submit-review")}
                        className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-xs font-semibold"
                      >
                        Submit Review
                      </button>
                    )}
                    {r.status === "in_review" && (
                      <button
                        type="button"
                        onClick={() => workflowAction(r.id, "approve")}
                        className="px-2.5 py-1 rounded bg-blue-50 text-blue-800 hover:bg-blue-100 text-xs font-semibold"
                      >
                        Approve
                      </button>
                    )}
                    {r.status === "approved" && (
                      <button
                        type="button"
                        onClick={() => workflowAction(r.id, "publish")}
                        className="px-2.5 py-1 rounded bg-emerald-100 text-primary hover:bg-emerald-200 text-xs font-semibold"
                      >
                        Publish
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Create Draft + Reports */}
      <div id="reports-audit" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="ja-card p-6 space-y-3">
          <h2 className="text-lg font-semibold text-secondary">
            {lang === "hi" ? "नया ज्ञान लेख ड्राफ्ट बनाएं" : "Author New Knowledge Article Draft"}
          </h2>
          <form onSubmit={createDraft} className="space-y-3">
            <input
              type="text"
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="Slug (e.g., kb-state-pension-update)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={titleEn}
              onChange={(e) => setTitleEn(e.target.value)}
              placeholder="English Title"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={titleHi}
              onChange={(e) => setTitleHi(e.target.value)}
              placeholder="Hindi Title"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              value={bodyEn}
              onChange={(e) => setBodyEn(e.target.value)}
              placeholder="Verified English guidance (min 20 chars)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              value={bodyHi}
              onChange={(e) => setBodyHi(e.target.value)}
              placeholder="Verified Hindi guidance"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="url"
              required
              value={evidenceUrl}
              onChange={(e) => setEvidenceUrl(e.target.value)}
              placeholder="Official Evidence URL"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <button type="submit" className="px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold">
              Save Draft
            </button>
          </form>
        </section>

        <section className="ja-card p-6 space-y-3">
          <h2 className="text-lg font-semibold text-secondary">
            {lang === "hi" ? "गलत जानकारी रिपोर्ट एवं ऑडिट लॉग" : "Incorrect Info Reports & Audit Trail"}
          </h2>
          <div className="space-y-2 max-h-56 overflow-y-auto">
            {reports.length === 0 ? (
              <p className="text-xs text-muted">{lang === "hi" ? "कोई खुली नागरिक रिपोर्ट नहीं।" : "No open citizen reports."}</p>
            ) : (
              reports.map((rep) => (
                <div key={rep.id} className="p-3 rounded-lg border border-slate-200 text-xs flex items-center justify-between gap-2">
                  <div>
                    <div className="font-semibold text-secondary">{rep.reason}</div>
                    <div className="text-muted">{rep.details}</div>
                  </div>
                  <select
                    value={rep.status}
                    onChange={(e) => updateReport(rep.id, e.target.value)}
                    aria-label="Report status"
                    className="rounded-lg border border-slate-300 px-2 py-1 bg-white"
                  >
                    <option value="open">Open</option>
                    <option value="investigating">Investigating</option>
                    <option value="resolved">Resolved</option>
                    <option value="dismissed">Dismissed</option>
                  </select>
                </div>
              ))
            )}
          </div>

          <h3 className="font-semibold text-sm text-secondary pt-3 border-t border-slate-100">
            {lang === "hi" ? "हाल के सुरक्षा ऑडिट लॉग" : "Recent Security Audit Logs"}
          </h3>
          <div className="space-y-1.5 max-h-48 overflow-y-auto text-xs">
            {auditLogs.slice(0, 10).map((l) => (
              <div key={l.id} className="p-2 rounded-lg bg-slate-50 border border-slate-100 flex justify-between gap-2">
                <span><strong className="font-semibold text-secondary">{l.action}</strong> ({l.resource_type})</span>
                <span className="text-muted tabular-nums shrink-0">{l.created_at?.slice(0, 19).replace("T", " ")}</span>
              </div>
            ))}
          </div>

          {users.length > 0 && (
            <div className="pt-3 border-t border-slate-100 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold text-sm text-secondary tabular-nums">
                  {lang === "hi" ? `RBAC उपयोगकर्ता (${filteredUsers.length})` : `RBAC Users (${filteredUsers.length})`}
                </h3>
                <input
                  type="text"
                  value={userQuery}
                  onChange={(e) => setUserQuery(e.target.value)}
                  placeholder={lang === "hi" ? "ईमेल या भूमिका खोजें" : "Filter by email or role"}
                  className="ja-input py-1.5 text-xs w-48"
                />
              </div>
              <div className="space-y-1 text-xs max-h-36 overflow-y-auto">
                {filteredUsers.map((u) => (
                  <div key={u.id} className="flex justify-between py-1 border-b border-slate-100">
                    <span className="truncate">{u.email}</span>
                    <span className="font-semibold text-primary capitalize shrink-0">{u.role.replace(/_/g, " ")}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

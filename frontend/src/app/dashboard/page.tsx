"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Download, FolderKanban, Plus, Trash2 } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function UserDashboardPage() {
  const router = useRouter();
  const { user, accessToken, lang, setLang, logout } = useApp();
  const [profileData, setProfileData] = useState<any>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [caseTitle, setCaseTitle] = useState("");
  const [caseSummary, setCaseSummary] = useState("");
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

  const loadDashboard = async () => {
    if (!accessToken) {
      setLoading(false);
      return;
    }
    try {
      const [me, cs] = await Promise.all([
        apiFetch("/users/me", { token: accessToken }),
        apiFetch("/cases", { token: accessToken }),
      ]);
      setProfileData(me);
      setCases(cs.items || []);
    } catch {
      // token expired
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken]);

  if (!user || !accessToken) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-14 text-center space-y-4">
        <h1 className="text-2xl font-bold text-secondary">Citizen Dashboard</h1>
        <p className="text-sm text-muted">
          Sign in to manage saved conversations, personal case trackers, generated document history, and DPDP privacy controls.
        </p>
        <Link href="/login" className="inline-block px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold">
          Sign In
        </Link>
      </div>
    );
  }

  const createCase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!caseTitle.trim()) return;
    await apiFetch("/cases", {
      method: "POST",
      token: accessToken,
      body: JSON.stringify({ title: caseTitle, summary: caseSummary }),
    });
    setCaseTitle("");
    setCaseSummary("");
    loadDashboard();
  };

  const updateCaseStatus = async (id: string, status: string) => {
    await apiFetch(`/cases/${id}`, {
      method: "PATCH",
      token: accessToken,
      body: JSON.stringify({ status }),
    });
    loadDashboard();
  };

  const deleteCase = async (id: string) => {
    await apiFetch(`/cases/${id}`, { method: "DELETE", token: accessToken });
    loadDashboard();
  };

  const exportData = async () => {
    const exported = await apiFetch("/users/me/export", { token: accessToken });
    const blob = new Blob([JSON.stringify(exported, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "janadhikar-my-data.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAccount = async () => {
    if (!confirm("Permanently erase your JanAdhikar account and all saved cases/history?")) return;
    await apiFetch("/users/me", { method: "DELETE", token: accessToken });
    logout();
    router.push("/");
  };

  const saveLanguagePref = async (newLang: "en" | "hi") => {
    setLang(newLang);
    await apiFetch("/users/me/preferences", {
      method: "PATCH",
      token: accessToken,
      body: JSON.stringify({ preferred_language: newLang }),
    });
    setMsg("Language preference saved.");
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary">Welcome, {user.full_name}</h1>
          <p className="text-xs text-muted mt-1">{user.email} · Role: {user.role}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => saveLanguagePref(lang === "en" ? "hi" : "en")}
            className="px-3.5 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
          >
            Switch Default Language ({lang === "en" ? "EN → HI" : "HI → EN"})
          </button>
          <button
            type="button"
            onClick={exportData}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
          >
            <Download className="w-3.5 h-3.5" /> Export My Data (DPDP)
          </button>
          <button
            type="button"
            onClick={deleteAccount}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-red-50 text-red-700 text-xs font-semibold hover:bg-red-100"
          >
            <Trash2 className="w-3.5 h-3.5" /> Delete Account
          </button>
        </div>
      </div>

      {msg && <div className="p-3 rounded-xl bg-emerald-50 text-primary text-xs font-medium">{msg}</div>}
      {loading && <div className="text-sm text-muted">Loading your dashboard...</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Personal Case Tracker */}
        <div className="lg:col-span-7 space-y-5">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
            <h2 className="text-lg font-bold text-secondary flex items-center gap-2">
              <FolderKanban className="w-5 h-5 text-primary" /> Personal Case Tracker
            </h2>
            <form onSubmit={createCase} className="space-y-3">
              <input
                type="text"
                required
                value={caseTitle}
                onChange={(e) => setCaseTitle(e.target.value)}
                placeholder="Case title (e.g., Father's Old Age Pension Delay Follow-up)"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
              />
              <textarea
                rows={2}
                value={caseSummary}
                onChange={(e) => setCaseSummary(e.target.value)}
                placeholder="Summary / official portal reference notes (do not store Aadhaar/OTP)"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
              >
                <Plus className="w-3.5 h-3.5" /> Add Personal Case
              </button>
            </form>

            <div className="space-y-3 pt-2">
              {cases.length === 0 ? (
                <p className="text-xs text-muted">No tracked cases yet.</p>
              ) : (
                cases.map((c) => (
                  <div key={c.id} className="border border-slate-200 rounded-xl p-4 bg-slate-50/50 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="font-bold text-sm text-secondary">{c.title}</h3>
                        <p className="text-xs text-muted mt-0.5">{c.summary}</p>
                      </div>
                      <select
                        value={c.status}
                        onChange={(e) => updateCaseStatus(c.id, e.target.value)}
                        className="rounded-lg border border-slate-300 px-2 py-1 text-xs bg-white"
                      >
                        <option value="open">Open</option>
                        <option value="in_progress">In Progress</option>
                        <option value="waiting_govt">Waiting Govt</option>
                        <option value="resolved">Resolved</option>
                        <option value="closed">Closed</option>
                      </select>
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-muted pt-1">
                      <span>{c.events?.length || 0} timeline event(s)</span>
                      <button
                        type="button"
                        onClick={() => deleteCase(c.id)}
                        className="text-red-600 hover:underline"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Saved Conversations & Generated Documents */}
        <div className="lg:col-span-5 space-y-5">
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
            <h2 className="font-bold text-secondary">Saved AI Conversations</h2>
            {profileData?.saved_conversations?.length ? (
              <ul className="space-y-2 text-xs">
                {profileData.saved_conversations.map((cv: any) => (
                  <li key={cv.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-secondary">{cv.title}</div>
                    <div className="text-muted mt-0.5">{cv.updated_at?.slice(0, 10)} · {cv.language.toUpperCase()}</div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">No saved conversations yet.</p>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
            <h2 className="font-bold text-secondary">Generated Document History</h2>
            {profileData?.generated_documents?.length ? (
              <ul className="space-y-2 text-xs">
                {profileData.generated_documents.map((doc: any) => (
                  <li key={doc.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-secondary">{doc.title}</div>
                    <div className="text-muted mt-0.5">{doc.created_at?.slice(0, 10)} · {doc.language.toUpperCase()}</div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">No saved document drafts yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

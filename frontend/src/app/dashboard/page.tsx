"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  CheckCircle2,
  Download,
  FolderKanban,
  KeyRound,
  LogOut,
  Mail,
  Plus,
  ShieldCheck,
  Smartphone,
  Trash2,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { DetailPageSkeleton } from "@/components/SkeletonCards";
import { CountryPhoneInput } from "@/components/auth/CountryPhoneInput";
import { OtpVerificationCard } from "@/components/auth/OtpVerificationCard";
import { PasswordInput, validatePasswordClient } from "@/components/auth/PasswordInput";

export default function UserDashboardPage() {
  const router = useRouter();
  const { user, accessToken, authReady, lang, setLang, setAuthSession, logout } = useApp();
  const [profileData, setProfileData] = useState<any>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [sessions, setSessions] = useState<any[]>([]);
  const [caseTitle, setCaseTitle] = useState("");
  const [caseSummary, setCaseSummary] = useState("");
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");
  const [errMsg, setErrMsg] = useState("");

  // Security panel states
  const [securityPanel, setSecurityPanel] = useState<"none" | "password" | "email" | "phone" | "mfa">("none");
  const [reauthPassword, setReauthPassword] = useState("");
  const [mfaPending, setMfaPending] = useState<{ otpauth_uri: string; manual_entry_key: string } | null>(null);
  const [mfaTotpCode, setMfaTotpCode] = useState("");
  const [mfaRecoveryCodes, setMfaRecoveryCodes] = useState<string[]>([]);

  // Change password state
  const [currentPw, setCurrentPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");

  // Change email / phone state
  const [newEmail, setNewEmail] = useState("");
  const [newCountryCode, setNewCountryCode] = useState("+91");
  const [newPhone, setNewPhone] = useState("");
  const [contactOtp, setContactOtp] = useState<{
    channel: "email" | "sms";
    purpose: "change_email" | "change_phone";
    flowToken: string;
    challengeId: string;
    maskedTarget: string;
    expiresIn: number;
    resendCooldown: number;
  } | null>(null);

  const loadDashboard = async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    try {
      const [me, cs, sess] = await Promise.all([
        apiFetch("/users/me", { token: accessToken }),
        apiFetch("/cases", { token: accessToken }),
        apiFetch("/users/me/sessions", { token: accessToken }),
      ]);
      setProfileData(me);
      setCases(cs.items || []);
      setSessions(sess.items || []);
    } catch {
      // token expired or unauthorized
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (authReady) {
      loadDashboard();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authReady, user?.id, accessToken]);

  if (!authReady) {
    return <DetailPageSkeleton />;
  }

  if (!user) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-14">
        <div className="ja-card p-8 text-center space-y-4">
          <div className="w-11 h-11 rounded-lg bg-emerald-50 text-primary mx-auto flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" strokeWidth={1.5} aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-semibold text-secondary tracking-tight">
            {lang === "hi" ? "नागरिक डैशबोर्ड" : "Citizen Dashboard"}
          </h1>
          <p className="text-sm text-muted max-w-xl mx-auto leading-relaxed">
            {lang === "hi"
              ? "सहेजी गई बातचीत, व्यक्तिगत केस ट्रैकर, दस्तावेज़ इतिहास, सत्यापित संपर्क और DPDP गोपनीयता नियंत्रण प्रबंधित करने के लिए साइन इन करें।"
              : "Sign in to manage saved conversations, personal case trackers, generated document history, verified contacts, and DPDP privacy controls."}
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <Link href="/login" className="ja-btn-primary">
              {lang === "hi" ? "साइन इन करें" : "Sign In"}
            </Link>
            <Link href="/schemes" className="ja-btn-secondary">
              {lang === "hi" ? "योजनाएं देखें" : "Explore Schemes"}
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const createCase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!caseTitle.trim()) return;
    setErrMsg("");
    setMsg("");
    try {
      await apiFetch("/cases", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ title: caseTitle, summary: caseSummary }),
      });
      setCaseTitle("");
      setCaseSummary("");
      setMsg("Case created and saved.");
      loadDashboard();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to create case.");
    }
  };

  const updateCaseStatus = async (id: string, status: string) => {
    setErrMsg("");
    try {
      await apiFetch(`/cases/${id}`, {
        method: "PATCH",
        token: accessToken,
        body: JSON.stringify({ status }),
      });
      loadDashboard();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to update case status.");
    }
  };

  const deleteCase = async (id: string) => {
    setErrMsg("");
    try {
      await apiFetch(`/cases/${id}`, { method: "DELETE", token: accessToken });
      loadDashboard();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to delete case.");
    }
  };

  const exportData = async () => {
    setErrMsg("");
    try {
      const exported = await apiFetch("/users/me/export", { token: accessToken });
      const blob = new Blob([JSON.stringify(exported, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "janadhikar-my-data.json";
      a.click();
      URL.revokeObjectURL(url);
      setMsg("Your data export download has started.");
    } catch (err: any) {
      setErrMsg(err.message || "Unable to export account data.");
    }
  };

  const deleteAccount = async () => {
    if (!confirm("Permanently erase your JanAdhikar account and all saved cases/history?")) return;
    setErrMsg("");
    try {
      await apiFetch("/users/me", { method: "DELETE", token: accessToken });
      await logout();
      router.push("/");
    } catch (err: any) {
      setErrMsg(err.message || "Unable to delete account.");
    }
  };

  const saveLanguagePref = async (newLang: "en" | "hi") => {
    setErrMsg("");
    setLang(newLang);
    try {
      await apiFetch("/users/me/preferences", {
        method: "PATCH",
        token: accessToken,
        body: JSON.stringify({ preferred_language: newLang }),
      });
      setMsg("Language preference saved.");
    } catch (err: any) {
      setErrMsg(err.message || "Unable to save language preference.");
    }
  };

  const ensureRecentAuthIfPasswordEntered = async () => {
    if (reauthPassword.trim()) {
      await apiFetch("/auth/reauthenticate", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ password: reauthPassword }),
      });
    }
  };

  const handleStartMfaEnroll = async () => {
    setErrMsg("");
    setMsg("");
    setMfaRecoveryCodes([]);
    try {
      await ensureRecentAuthIfPasswordEntered();
      const res = await apiFetch("/auth/mfa/totp/enroll", {
        method: "POST",
        token: accessToken,
      });
      setMfaPending({
        otpauth_uri: res.otpauth_uri,
        manual_entry_key: res.manual_entry_key,
      });
    } catch (err: any) {
      setErrMsg(err.message || "Unable to start TOTP MFA enrollment.");
    }
  };

  const handleVerifyMfaEnroll = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setMsg("");
    try {
      await ensureRecentAuthIfPasswordEntered();
      const res = await apiFetch("/auth/mfa/totp/verify-enroll", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ totp_code: mfaTotpCode.trim() }),
      });
      setMfaRecoveryCodes(res.recovery_codes || []);
      setMfaPending(null);
      setMfaTotpCode("");
      setMsg("Admin TOTP MFA enabled. Save your single-use recovery codes below.");
    } catch (err: any) {
      setErrMsg(err.message || "Invalid authenticator verification code.");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setMsg("");
    const checks = validatePasswordClient(newPw);
    if (!Object.values(checks).every(Boolean)) {
      setErrMsg("New password must be at least 12 characters with uppercase, lowercase, number, and symbol.");
      return;
    }
    if (newPw !== confirmPw) {
      setErrMsg("New Password and Confirm Password do not match.");
      return;
    }
    try {
      await apiFetch("/users/me/change-password", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          current_password: currentPw || undefined,
          new_password: newPw,
          confirm_password: confirmPw,
        }),
      });
      setMsg("Password updated successfully and other sessions revoked.");
      setCurrentPw("");
      setNewPw("");
      setConfirmPw("");
      setSecurityPanel("none");
      loadDashboard();
    } catch (err: any) {
      setErrMsg(err.message || "Unable to change password.");
    }
  };

  const handleRequestEmailChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setMsg("");
    try {
      await ensureRecentAuthIfPasswordEntered();
      const res = await apiFetch("/users/me/contact/email/request", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ new_email: newEmail.trim() }),
      });
      setContactOtp({
        channel: "email",
        purpose: "change_email",
        flowToken: res.flow_token,
        challengeId: res.challenge_id,
        maskedTarget: res.masked_target,
        expiresIn: res.expires_in || 300,
        resendCooldown: res.resend_cooldown || 60,
      });
    } catch (err: any) {
      setErrMsg(err.message || "Unable to initiate email change.");
    }
  };

  const handleRequestPhoneChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg("");
    setMsg("");
    try {
      await ensureRecentAuthIfPasswordEntered();
      const res = await apiFetch("/users/me/contact/phone/request", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ country_code: newCountryCode, phone_number: newPhone.trim() }),
      });
      setContactOtp({
        channel: "sms",
        purpose: "change_phone",
        flowToken: res.flow_token,
        challengeId: res.challenge_id,
        maskedTarget: res.masked_target,
        expiresIn: res.expires_in || 300,
        resendCooldown: res.resend_cooldown || 60,
      });
    } catch (err: any) {
      setErrMsg(err.message || "Unable to initiate mobile number change.");
    }
  };

  const handleVerifyContactOtp = async (otp: string, activeChallengeId: string) => {
    if (!contactOtp) return;
    const endpoint =
      contactOtp.purpose === "change_email"
        ? "/users/me/contact/email/verify"
        : "/users/me/contact/phone/verify";
    const res = await apiFetch(endpoint, {
      method: "POST",
      token: accessToken,
      body: JSON.stringify({
        flow_token: contactOtp.flowToken,
        challenge_id: activeChallengeId,
        otp,
      }),
    });
    if (res.email) {
      setAuthSession({ ...user, email: res.email, email_verified: true }, accessToken);
    }
    if (res.phone_number) {
      setAuthSession({ ...user, phone_number: res.phone_number, phone_verified: true }, accessToken);
    }
    setContactOtp(null);
    setSecurityPanel("none");
    setNewEmail("");
    setNewPhone("");
    setReauthPassword("");
    setMsg("Verified contact information updated and previous contact notified.");
    loadDashboard();
  };

  const revokeSession = async (sessionId: string) => {
    await apiFetch(`/users/me/sessions/${sessionId}`, { method: "DELETE", token: accessToken });
    setMsg("Session revoked.");
    loadDashboard();
  };

  const logoutAllDevices = async () => {
    await apiFetch("/auth/logout-all", { method: "POST", token: accessToken });
    await logout();
    router.push("/login");
  };

  const u = profileData?.user || user;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
      <div className="ja-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1.5">
          <h1 className="text-2xl font-semibold text-secondary tracking-tight">
            {lang === "hi" ? `नागरिक डैशबोर्ड · ${u.full_name}` : `Citizen Dashboard · ${u.full_name}`}
          </h1>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
            <span>{u.email}</span>
            {u.email_verified ? (
              <span className="ja-badge bg-emerald-50 text-primary">
                <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "ईमेल सत्यापित" : "Email verified"}
              </span>
            ) : (
              <span className="ja-badge bg-amber-50 text-warning">
                {lang === "hi" ? "ईमेल असत्यापित" : "Email unverified"}
              </span>
            )}
            {u.phone_number && (
              <span>· {u.phone_number}</span>
            )}
            {u.phone_verified ? (
              <span className="ja-badge bg-emerald-50 text-primary">
                <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "मोबाइल सत्यापित" : "Mobile verified"}
              </span>
            ) : (
              <span className="ja-badge bg-slate-100 text-muted">
                {lang === "hi" ? "मोबाइल नहीं जुड़ा" : "Mobile not added"}
              </span>
            )}
            <span className="capitalize">· {lang === "hi" ? "भूमिका:" : "Role:"} {u.role}</span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => saveLanguagePref(lang === "en" ? "hi" : "en")}
            className="ja-btn-secondary h-9 px-3 text-xs"
          >
            {lang === "hi" ? "भाषा बदलें (HI → EN)" : "Switch Language (EN → HI)"}
          </button>
          <button
            type="button"
            onClick={exportData}
            className="ja-btn-secondary h-9 px-3 text-xs"
          >
            <Download className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "डेटा निर्यात (DPDP)" : "Export Data (DPDP)"}
          </button>
          <button
            type="button"
            onClick={deleteAccount}
            className="inline-flex items-center gap-1.5 px-3 py-2 h-9 rounded-lg bg-red-50 text-danger text-xs font-semibold hover:bg-red-100 transition-colors duration-150"
          >
            <Trash2 className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "खाता हटाएं" : "Delete Account"}
          </button>
        </div>
      </div>

      {/* Real Citizen Overview & Quick Shortcuts */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: lang === "hi" ? "सहेजे गए केस" : "Tracked Cases",
            value: cases.length,
            href: "#case-tracker",
            action: lang === "hi" ? "केस देखें" : "Manage cases",
          },
          {
            label: lang === "hi" ? "AI बातचीत" : "Saved AI Chats",
            value: profileData?.saved_conversations?.length ?? 0,
            href: "/assistant",
            action: lang === "hi" ? "AI सहायक खोलें" : "Open AI Assistant",
          },
          {
            label: lang === "hi" ? "तैयार दस्तावेज़" : "Drafted Documents",
            value: profileData?.generated_documents?.length ?? 0,
            href: "/documents",
            action: lang === "hi" ? "नया पत्र बनाएं" : "Create draft",
          },
          {
            label: lang === "hi" ? "सक्रिय सत्र" : "Active Sessions",
            value: sessions.length,
            href: "/schemes",
            action: lang === "hi" ? "योजनाएं खोजें" : "Explore schemes",
          },
        ].map((stat) => (
          <div key={stat.label} className="ja-card p-4 flex flex-col justify-between gap-2">
            <div>
              <div className="text-xs text-muted">{stat.label}</div>
              <div className="text-2xl font-semibold text-secondary tabular-nums mt-1">{stat.value}</div>
            </div>
            <Link href={stat.href} className="text-xs font-semibold text-primary hover:underline">
              {stat.action}
            </Link>
          </div>
        ))}
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-primary text-xs font-medium">{msg}</div>}
      {errMsg && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-danger text-xs font-medium">{errMsg}</div>}
      {loading && <div className="text-sm text-muted">{lang === "hi" ? "डैशबोर्ड लोड हो रहा है..." : "Loading your dashboard..."}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Personal Case Tracker */}
        <div id="case-tracker" className="lg:col-span-7 space-y-6">
          <div className="ja-card p-6 space-y-4">
            <h2 className="text-lg font-semibold text-secondary flex items-center gap-2">
              <FolderKanban className="w-5 h-5 text-primary" strokeWidth={1.5} />
              <span>{lang === "hi" ? "व्यक्तिगत केस ट्रैकर" : "Personal Case Tracker"}</span>
            </h2>
            <form onSubmit={createCase} className="space-y-3">
              <input
                type="text"
                required
                value={caseTitle}
                onChange={(e) => setCaseTitle(e.target.value)}
                placeholder={lang === "hi" ? "केस शीर्षक (उदा. वृद्धावस्था पेंशन देरी)" : "Case title (e.g., Father's Old Age Pension Delay Follow-up)"}
                className="ja-input"
              />
              <textarea
                rows={2}
                value={caseSummary}
                onChange={(e) => setCaseSummary(e.target.value)}
                placeholder={lang === "hi" ? "सारांश / आधिकारिक पोर्टल नोट्स (आधार या OTP न लिखें)" : "Summary / official portal reference notes (do not store Aadhaar/OTP)"}
                className="ja-input"
              />
              <button
                type="submit"
                className="ja-btn-primary h-9 px-4 text-xs"
              >
                <Plus className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "नया केस जोड़ें" : "Add Personal Case"}
              </button>
            </form>

            <div className="space-y-3 pt-2">
              {cases.length === 0 ? (
                <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 text-xs text-muted">
                  {lang === "hi" ? "अभी कोई केस सहेजा नहीं गया है। ऊपर अपना पहला फॉलो-अप जोड़ें।" : "No tracked cases yet. Add your first follow-up above."}
                </div>
              ) : (
                cases.map((c) => (
                  <div key={c.id} className="border border-slate-200 rounded-lg p-4 bg-slate-50/50 space-y-2">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <h3 className="font-semibold text-sm text-secondary">{c.title}</h3>
                        <p className="text-xs text-muted mt-0.5">{c.summary}</p>
                      </div>
                      <select
                        value={c.status}
                        onChange={(e) => updateCaseStatus(c.id, e.target.value)}
                        aria-label="Case status"
                        className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs bg-white focus:outline-none focus:ring-2 focus:ring-primary"
                      >
                        <option value="open">{lang === "hi" ? "खुला (Open)" : "Open"}</option>
                        <option value="in_progress">{lang === "hi" ? "प्रगति पर" : "In Progress"}</option>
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

          {/* Account Security & Verified Contacts */}
          <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-secondary flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-primary" /> Account Security & Verified Contacts
              </h2>
              <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-secondary">
                Provider: {u.authentication_provider || "password"}
              </span>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => {
                  setSecurityPanel(securityPanel === "password" ? "none" : "password");
                  setContactOtp(null);
                  setErrMsg("");
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
              >
                <KeyRound className="w-3.5 h-3.5 text-primary" />{" "}
                {profileData?.user?.has_password === false ? "Set Account Password" : "Change Password"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setSecurityPanel(securityPanel === "email" ? "none" : "email");
                  setContactOtp(null);
                  setErrMsg("");
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
              >
                <Mail className="w-3.5 h-3.5 text-primary" /> Change Email (OTP)
              </button>
              <button
                type="button"
                onClick={() => {
                  setSecurityPanel(securityPanel === "phone" ? "none" : "phone");
                  setContactOtp(null);
                  setErrMsg("");
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
              >
                <Smartphone className="w-3.5 h-3.5 text-primary" /> Change Mobile (SMS OTP)
              </button>
              {u.role !== "citizen" && (
                <button
                  type="button"
                  onClick={() => {
                    setSecurityPanel(securityPanel === "mfa" ? "none" : "mfa");
                    setContactOtp(null);
                    setErrMsg("");
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-secondary hover:bg-slate-50"
                >
                  <ShieldCheck className="w-3.5 h-3.5 text-primary" /> Admin TOTP MFA
                </button>
              )}
            </div>

            {securityPanel === "mfa" && u.role !== "citizen" && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-secondary">Administrator Authenticator (TOTP)</h3>
                    <p className="text-xs text-muted">
                      Protect administrative access with an authenticator app and single-use recovery codes.
                    </p>
                  </div>
                  {!mfaPending && (
                    <button
                      type="button"
                      onClick={handleStartMfaEnroll}
                      className="ja-btn-primary h-9 px-3 text-xs"
                    >
                      Generate Setup Key
                    </button>
                  )}
                </div>

                {profileData?.user?.has_password !== false && (
                  <PasswordInput
                    id="dash-mfa-reauth"
                    label="Current Password (required if recent auth expired)"
                    value={reauthPassword}
                    onChange={setReauthPassword}
                    placeholder="Optional if just signed in"
                  />
                )}

                {mfaPending && (
                  <form onSubmit={handleVerifyMfaEnroll} className="space-y-3 pt-2 border-t border-slate-200">
                    <div className="text-xs space-y-1">
                      <div className="font-medium text-secondary">Manual Setup Key (Base32):</div>
                      <code className="block p-2 rounded bg-white border border-slate-200 font-mono text-xs break-all select-all">
                        {mfaPending.manual_entry_key}
                      </code>
                    </div>
                    <div className="flex flex-col sm:flex-row gap-2">
                      <input
                        type="text"
                        inputMode="numeric"
                        maxLength={6}
                        required
                        value={mfaTotpCode}
                        onChange={(e) => setMfaTotpCode(e.target.value)}
                        placeholder="Enter 6-digit authenticator code"
                        className="ja-input flex-1 font-mono"
                      />
                      <button type="submit" className="ja-btn-primary h-10 px-4 text-xs shrink-0">
                        Verify & Enable MFA
                      </button>
                    </div>
                  </form>
                )}

                {mfaRecoveryCodes.length > 0 && (
                  <div className="p-3 rounded-lg bg-white border border-emerald-200 space-y-2">
                    <div className="text-xs font-semibold text-primary">
                      Single-Use Recovery Codes (save securely — shown once):
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                      {mfaRecoveryCodes.map((code) => (
                        <code key={code} className="px-2 py-1 rounded bg-slate-50 border border-slate-200 font-mono text-xs text-center">
                          {code}
                        </code>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {securityPanel === "password" && (
              <form onSubmit={handleChangePassword} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                {profileData?.user?.has_password !== false && (
                  <PasswordInput
                    id="dash-cur-pw"
                    label="Current Password"
                    value={currentPw}
                    onChange={setCurrentPw}
                    placeholder="Enter current password"
                  />
                )}
                <PasswordInput
                  id="dash-new-pw"
                  label="New Strong Password"
                  value={newPw}
                  onChange={setNewPw}
                  showStrength
                  autoComplete="new-password"
                />
                <PasswordInput
                  id="dash-conf-pw"
                  label="Confirm New Password"
                  value={confirmPw}
                  onChange={setConfirmPw}
                  placeholder="Re-enter new password"
                  autoComplete="new-password"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
                >
                  Update Password
                </button>
              </form>
            )}

            {securityPanel === "email" && !contactOtp && (
              <form onSubmit={handleRequestEmailChange} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <p className="text-xs text-muted">
                  Your current email stays active until you verify the new email with a 6-digit OTP.
                </p>
                {profileData?.user?.has_password !== false && (
                  <PasswordInput
                    id="reauth-email-pw"
                    label="Confirm Current Password (if signed in > 15m)"
                    value={reauthPassword}
                    onChange={setReauthPassword}
                    required={false}
                    placeholder="Current password"
                  />
                )}
                <div>
                  <label htmlFor="new-email-input" className="block text-xs font-semibold text-secondary mb-1">
                    New Email Address *
                  </label>
                  <input
                    id="new-email-input"
                    type="email"
                    required
                    value={newEmail}
                    onChange={(e) => setNewEmail(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm bg-white"
                  />
                </div>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
                >
                  Send OTP to New Email
                </button>
              </form>
            )}

            {securityPanel === "phone" && !contactOtp && (
              <form onSubmit={handleRequestPhoneChange} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <p className="text-xs text-muted">
                  Your current verified mobile number remains active until the new number passes SMS OTP verification.
                </p>
                {profileData?.user?.has_password !== false && (
                  <PasswordInput
                    id="reauth-phone-pw"
                    label="Confirm Current Password (if signed in > 15m)"
                    value={reauthPassword}
                    onChange={setReauthPassword}
                    required={false}
                    placeholder="Current password"
                  />
                )}
                <CountryPhoneInput
                  id="new-phone-input"
                  label="New Mobile Number"
                  countryCode={newCountryCode}
                  onCountryCodeChange={setNewCountryCode}
                  phoneNumber={newPhone}
                  onPhoneNumberChange={setNewPhone}
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
                >
                  Send SMS OTP to New Number
                </button>
              </form>
            )}

            {contactOtp && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <OtpVerificationCard
                  title={contactOtp.channel === "email" ? "Verify New Email Address" : "Verify New Mobile Number"}
                  subtitle="Enter the 6-digit verification code sent to your new contact destination."
                  channel={contactOtp.channel}
                  maskedTarget={contactOtp.maskedTarget}
                  flowToken={contactOtp.flowToken}
                  challengeId={contactOtp.challengeId}
                  purpose={contactOtp.purpose}
                  expiresIn={contactOtp.expiresIn}
                  resendCooldown={contactOtp.resendCooldown}
                  onChallengeRefreshed={(cid) => setContactOtp({ ...contactOtp, challengeId: cid })}
                  onVerify={handleVerifyContactOtp}
                  verifyLabel="Confirm Contact Update"
                />
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Sessions, Security Events, Saved Conversations & Docs */}
        <div className="lg:col-span-5 space-y-5">
          <div className="ja-card p-5 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-semibold text-secondary tabular-nums">
                {lang === "hi" ? `सक्रिय सत्र (${sessions.length})` : `Active Sessions (${sessions.length})`}
              </h2>
              <button
                type="button"
                onClick={logoutAllDevices}
                className="inline-flex items-center gap-1 text-xs font-semibold text-danger hover:underline"
              >
                <LogOut className="w-3.5 h-3.5" strokeWidth={1.5} /> {lang === "hi" ? "सभी से साइन आउट" : "Sign Out All"}
              </button>
            </div>
            {sessions.length ? (
              <ul className="space-y-2 text-xs">
                {sessions.map((s) => (
                  <li key={s.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                    <div>
                      <div className="font-semibold text-secondary">
                        {lang === "hi" ? "विधि:" : "Method:"} {s.auth_method} {s.is_current ? (lang === "hi" ? "(वर्तमान)" : "(Current)") : ""}
                      </div>
                      <div className="text-muted tabular-nums">
                        {lang === "hi" ? "अंतिम सक्रिय:" : "Last active:"} {s.last_seen_at?.slice(0, 16).replace("T", " ")}
                      </div>
                    </div>
                    {!s.is_current && (
                      <button
                        type="button"
                        onClick={() => revokeSession(s.id)}
                        className="text-danger font-semibold hover:underline"
                      >
                        {lang === "hi" ? "हटाएं" : "Revoke"}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">{lang === "hi" ? "कोई सक्रिय सत्र नहीं मिला।" : "No active sessions listed."}</p>
            )}
          </div>

          <div className="ja-card p-5 space-y-3">
            <h2 className="font-semibold text-secondary">
              {lang === "hi" ? "हाल की सुरक्षा गतिविधियां" : "Recent Security Events"}
            </h2>
            {profileData?.security_events?.length ? (
              <ul className="space-y-1.5 text-xs">
                {profileData.security_events.slice(0, 6).map((ev: any) => (
                  <li key={ev.id} className="p-2 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                    <span className="font-medium text-secondary">{ev.event_type}</span>
                    <span className="text-muted tabular-nums">{ev.created_at?.slice(0, 10)} · {ev.outcome}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">{lang === "hi" ? "कोई हाल की सुरक्षा गतिविधि नहीं।" : "No recent security events."}</p>
            )}
          </div>

          <div className="ja-card p-5 space-y-3">
            <h2 className="font-semibold text-secondary">
              {lang === "hi" ? "सहेजी गई AI बातचीत" : "Saved AI Conversations"}
            </h2>
            {profileData?.saved_conversations?.length ? (
              <ul className="space-y-2 text-xs">
                {profileData.saved_conversations.map((cv: any) => (
                  <li key={cv.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-secondary">{cv.title}</div>
                    <div className="text-muted mt-0.5 tabular-nums">{cv.updated_at?.slice(0, 10)} · {cv.language.toUpperCase()}</div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">{lang === "hi" ? "अभी कोई बातचीत सहेजी नहीं गई है।" : "No saved conversations yet."}</p>
            )}
          </div>

          <div className="ja-card p-5 space-y-3">
            <h2 className="font-semibold text-secondary">
              {lang === "hi" ? "दस्तावेज़ निर्माण इतिहास" : "Generated Document History"}
            </h2>
            {profileData?.generated_documents?.length ? (
              <ul className="space-y-2 text-xs">
                {profileData.generated_documents.map((doc: any) => (
                  <li key={doc.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-secondary">{doc.title}</div>
                    <div className="text-muted mt-0.5 tabular-nums">{doc.created_at?.slice(0, 10)} · {doc.language.toUpperCase()}</div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-muted">{lang === "hi" ? "अभी कोई दस्तावेज़ ड्राफ्ट नहीं है।" : "No saved document drafts yet."}</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

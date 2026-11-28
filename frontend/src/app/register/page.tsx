"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const { setAuthSession, lang } = useApp();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [stateCode, setStateCode] = useState("");
  const [consent, setConsent] = useState(false);
  const [states, setStates] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    apiFetch("/states").then((r) => setStates(r.items || [])).catch(() => {});
  }, []);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await apiFetch("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
          preferred_language: lang,
          state_code: stateCode || null,
          dpdp_consent: consent,
        }),
      });
      setAuthSession(data.user, data.access_token, data.refresh_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-7 shadow-sm space-y-5">
        <div>
          <h1 className="text-2xl font-bold text-secondary">Optional Citizen Registration</h1>
          <p className="text-xs text-muted mt-1">
            Register only if you wish to save conversations, track personal cases, or store drafted letters.
          </p>
        </div>

        <form onSubmit={handleRegister} className="space-y-4">
          <div>
            <label htmlFor="reg-name" className="block text-xs font-semibold text-secondary mb-1">Full Name *</label>
            <input
              id="reg-name"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="reg-email" className="block text-xs font-semibold text-secondary mb-1">Email *</label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="reg-pass" className="block text-xs font-semibold text-secondary mb-1">Password (min 8 chars) *</label>
            <input
              id="reg-pass"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="reg-state" className="block text-xs font-semibold text-secondary mb-1">Home State / UT (optional)</label>
            <select
              id="reg-state"
              value={stateCode}
              onChange={(e) => setStateCode(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white"
            >
              <option value="">All India</option>
              {states.map((s) => (
                <option key={s.code} value={s.code}>{s.name_en}</option>
              ))}
            </select>
          </div>

          <label className="flex items-start gap-2.5 text-xs text-ink bg-slate-50 p-3 rounded-xl border border-slate-200">
            <input
              type="checkbox"
              required
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              I consent under the DPDP Act, 2023 to JanAdhikar storing my name, email, and saved case notes for personal use. I can export or delete my account anytime.{" "}
              <Link href="/privacy" className="text-primary underline">Privacy Policy</Link>.
            </span>
          </label>

          {error && <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 min-h-[44px]"
          >
            {loading ? "Creating account..." : "Create Optional Account"}
          </button>
        </form>
      </div>
    </div>
  );
}

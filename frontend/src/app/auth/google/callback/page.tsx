"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { CountryPhoneInput } from "@/components/auth/CountryPhoneInput";
import { OtpVerificationCard } from "@/components/auth/OtpVerificationCard";
import { PasswordInput } from "@/components/auth/PasswordInput";

type CallbackStage =
  | "exchanging"
  | "phone_input"
  | "phone_otp"
  | "link_password"
  | "link_otp"
  | "error";

function GoogleCallbackInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setAuthSession } = useApp();

  const [stage, setStage] = useState<CallbackStage>("exchanging");
  const [flowToken, setFlowToken] = useState("");
  const [challengeId, setChallengeId] = useState("");
  const [maskedEmail, setMaskedEmail] = useState("");
  const [maskedPhone, setMaskedPhone] = useState("");
  const [countryCode, setCountryCode] = useState("+91");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [linkPassword, setLinkPassword] = useState("");
  const [expiresIn, setExpiresIn] = useState(300);
  const [resendCooldown, setResendCooldown] = useState(60);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const rememberMe =
    typeof window !== "undefined" ? sessionStorage.getItem("ja_google_rm") === "1" : false;

  useEffect(() => {
    const oauthErr = searchParams.get("error");
    const code = searchParams.get("code");
    const state = searchParams.get("state");
    try {
      sessionStorage.removeItem("ja_google_rm");
      if (typeof window !== "undefined" && window.location.search) {
        window.history.replaceState({}, "", "/auth/google/callback");
      }
    } catch {
      // ignore history/storage errors
    }

    if (oauthErr) {
      setError(`Google Sign-In was cancelled or denied (${oauthErr}).`);
      setStage("error");
      return;
    }
    if (!code || !state) {
      setError("Missing Google OAuth authorization code or state parameter.");
      setStage("error");
      return;
    }

    const redirectUri = `${window.location.origin}/auth/google/callback`;
    apiFetch("/auth/google/callback", {
      method: "POST",
      body: JSON.stringify({ code, state, redirect_uri: redirectUri, remember_me: rememberMe }),
    })
      .then((res) => {
        if (res.status === "authenticated") {
          setAuthSession(res.user, res.access_token, res.refresh_token);
          router.replace(res.user?.role && res.user.role !== "citizen" ? "/admin" : "/dashboard");
          return;
        }
        if (res.status === "phone_verification_required") {
          setFlowToken(res.flow_token);
          setMaskedEmail(res.masked_email || "");
          setStage("phone_input");
          return;
        }
        if (res.status === "account_link_required") {
          setFlowToken(res.flow_token);
          setMaskedEmail(res.masked_email || "");
          setStage("link_password");
          return;
        }
        setError("Unexpected Google Sign-In response.");
        setStage("error");
      })
      .catch((err: any) => {
        setError(err.message || "Google authentication failed.");
        setStage("error");
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSendPhoneOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res = await apiFetch("/auth/google/phone/send", {
        method: "POST",
        body: JSON.stringify({
          flow_token: flowToken,
          country_code: countryCode,
          phone_number: phoneNumber.trim(),
        }),
      });
      setChallengeId(res.challenge_id);
      setMaskedPhone(res.masked_phone);
      setExpiresIn(res.expires_in || 300);
      setResendCooldown(res.resend_cooldown || 60);
      setStage("phone_otp");
    } catch (err: any) {
      setError(err.message || "Unable to send SMS OTP.");
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyPhoneOtp = async (otp: string, activeChallengeId: string) => {
    const res = await apiFetch("/auth/google/phone/verify", {
      method: "POST",
      body: JSON.stringify({
        flow_token: flowToken,
        challenge_id: activeChallengeId,
        otp,
        remember_me: rememberMe,
      }),
    });
    setAuthSession(res.user, res.access_token, res.refresh_token);
    router.replace("/dashboard");
  };

  const handleLinkPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res = await apiFetch("/auth/google/link/start", {
        method: "POST",
        body: JSON.stringify({
          flow_token: flowToken,
          password: linkPassword,
        }),
      });
      if (res.status === "authenticated") {
        setAuthSession(res.user, res.access_token, res.refresh_token);
        router.replace(res.user?.role && res.user.role !== "citizen" ? "/admin" : "/dashboard");
        return;
      }
      setChallengeId(res.challenge_id);
      setMaskedEmail(res.masked_email);
      setExpiresIn(res.expires_in || 300);
      setResendCooldown(res.resend_cooldown || 60);
      setStage("link_otp");
    } catch (err: any) {
      setError(err.message || "Password verification failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyLinkOtp = async (otp: string, activeChallengeId: string) => {
    const res = await apiFetch("/auth/google/link/verify", {
      method: "POST",
      body: JSON.stringify({
        flow_token: flowToken,
        challenge_id: activeChallengeId,
        otp,
        remember_me: rememberMe,
      }),
    });
    if (res.status === "phone_verification_required") {
      setFlowToken(res.flow_token);
      setStage("phone_input");
      return;
    }
    setAuthSession(res.user, res.access_token, res.refresh_token);
    router.replace(res.user?.role && res.user.role !== "citizen" ? "/admin" : "/dashboard");
  };

  return (
    <div className="max-w-md mx-auto px-4 py-14">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-7 shadow-sm space-y-5">
        {stage === "exchanging" && (
          <div className="text-center space-y-3 py-6">
            <Loader2 className="w-8 h-8 text-primary animate-spin mx-auto" />
            <h1 className="text-lg font-bold text-secondary">Verifying Google Sign-In...</h1>
            <p className="text-xs text-muted">Validating OAuth state & cryptographic Google ID token.</p>
          </div>
        )}

        {stage === "phone_input" && (
          <form onSubmit={handleSendPhoneOtp} className="space-y-4">
            <div className="text-center space-y-1">
              <ShieldCheck className="w-9 h-9 text-primary mx-auto" />
              <h1 className="text-xl font-bold text-secondary">Mobile Verification Required</h1>
              <p className="text-xs text-muted">
                Google verified <strong>{maskedEmail}</strong>. Enter your mobile number to receive an SMS OTP and activate your account (no separate password needed).
              </p>
            </div>
            <CountryPhoneInput
              id="google-phone"
              countryCode={countryCode}
              onCountryCodeChange={setCountryCode}
              phoneNumber={phoneNumber}
              onPhoneNumberChange={setPhoneNumber}
            />
            {error && (
              <div role="alert" className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                {error}
              </div>
            )}
            <button
              type="submit"
              disabled={busy}
              className="w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 disabled:opacity-60 min-h-[44px]"
            >
              {busy ? "Sending SMS OTP..." : "Send SMS Verification Code"}
            </button>
          </form>
        )}

        {stage === "phone_otp" && (
          <OtpVerificationCard
            title="Verify Mobile Number"
            subtitle="Enter the 6-digit SMS OTP sent to finish setting up Google Sign-In."
            channel="sms"
            maskedTarget={maskedPhone}
            flowToken={flowToken}
            challengeId={challengeId}
            purpose="google_phone"
            expiresIn={expiresIn}
            resendCooldown={resendCooldown}
            onChallengeRefreshed={setChallengeId}
            onVerify={handleVerifyPhoneOtp}
            verifyLabel="Verify & Sign In"
          />
        )}

        {stage === "link_password" && (
          <form onSubmit={handleLinkPassword} className="space-y-4">
            <div className="text-center space-y-1">
              <ShieldAlert className="w-9 h-9 text-amber-600 mx-auto" />
              <h1 className="text-xl font-bold text-secondary">Confirm Account Ownership</h1>
              <p className="text-xs text-muted">
                An account for <strong>{maskedEmail}</strong> already exists. For your protection, confirm your existing password and email OTP before linking Google Sign-In.
              </p>
            </div>
            <PasswordInput
              id="link-pw"
              label="Existing Account Password"
              value={linkPassword}
              onChange={setLinkPassword}
              placeholder="Enter your existing JanAdhikar password"
            />
            {error && (
              <div role="alert" className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                {error}
              </div>
            )}
            <button
              type="submit"
              disabled={busy}
              className="w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 min-h-[44px]"
            >
              {busy ? "Verifying..." : "Verify Password & Send OTP"}
            </button>
          </form>
        )}

        {stage === "link_otp" && (
          <OtpVerificationCard
            title="Verify Account Link"
            subtitle="Enter the 6-digit email OTP to securely link your Google account."
            channel="email"
            maskedTarget={maskedEmail}
            flowToken={flowToken}
            challengeId={challengeId}
            purpose="link_google"
            expiresIn={expiresIn}
            resendCooldown={resendCooldown}
            onChallengeRefreshed={setChallengeId}
            onVerify={handleVerifyLinkOtp}
            verifyLabel="Link Google & Sign In"
          />
        )}

        {stage === "error" && (
          <div className="text-center space-y-4 py-4">
            <ShieldAlert className="w-10 h-10 text-red-600 mx-auto" />
            <h1 className="text-lg font-bold text-secondary">Google Sign-In Could Not Complete</h1>
            <p className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{error}</p>
            <Link
              href="/login"
              className="inline-flex items-center justify-center w-full py-2.5 rounded-xl bg-primary text-white text-sm font-semibold"
            >
              Back to Sign In
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}

export default function GoogleCallbackPage() {
  return (
    <Suspense fallback={<div className="max-w-md mx-auto px-4 py-14 text-center text-sm text-muted">Connecting...</div>}>
      <GoogleCallbackInner />
    </Suspense>
  );
}

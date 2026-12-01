"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Loader2 } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { JanAdhikarLogoMark } from "@/components/JanAdhikarLogo";
import { apiFetch } from "@/lib/api";
import { CountryPhoneInput } from "@/components/auth/CountryPhoneInput";
import { CaptchaBox } from "@/components/auth/CaptchaBox";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { OtpVerificationCard } from "@/components/auth/OtpVerificationCard";
import { PasswordInput, validatePasswordClient } from "@/components/auth/PasswordInput";

type RegStep = "form" | "email_otp" | "phone_otp" | "done";

export default function RegisterPage() {
  const router = useRouter();
  const { lang, setAuthSession } = useApp();
  const [step, setStep] = useState<RegStep>("form");
  const [authCaps, setAuthCaps] = useState<{ email_otp_enabled: boolean; sms_otp_enabled: boolean } | null>(null);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [countryCode, setCountryCode] = useState("+91");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [stateCode, setStateCode] = useState("");
  const [consent, setConsent] = useState(false);
  const [states, setStates] = useState<any[]>([]);

  const [flowToken, setFlowToken] = useState("");
  const [challengeId, setChallengeId] = useState("");
  const [maskedEmail, setMaskedEmail] = useState("");
  const [maskedPhone, setMaskedPhone] = useState("");
  const [expiresIn, setExpiresIn] = useState(300);
  const [resendCooldown, setResendCooldown] = useState(60);
  const [doneMsg, setDoneMsg] = useState("");

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const [captchaToken, setCaptchaToken] = useState("");
  const [captchaImage, setCaptchaImage] = useState("");
  const [captchaAnswer, setCaptchaAnswer] = useState("");
  const [captchaLoading, setCaptchaLoading] = useState(false);

  const refreshCaptcha = async () => {
    setCaptchaLoading(true);
    setCaptchaToken("");
    setCaptchaAnswer("");
    try {
      const cap = await apiFetch("/auth/captcha");
      setCaptchaToken(cap.captcha_token || "");
      setCaptchaImage(cap.image_data_url || "");
    } catch {
      // ignore transient error
    } finally {
      setCaptchaLoading(false);
    }
  };

  useEffect(() => {
    apiFetch("/states").then((r) => setStates(r.items || [])).catch(() => {});
    apiFetch("/auth/google/config")
      .then((r) =>
        setAuthCaps({
          email_otp_enabled: Boolean(r?.email_otp_enabled),
          sms_otp_enabled: Boolean(r?.sms_otp_enabled),
        })
      )
      .catch(() => {});
    refreshCaptcha();
  }, []);

  const handleStartRegistration = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    const checks = validatePasswordClient(password);
    if (!Object.values(checks).every(Boolean)) {
      setError("Password must be at least 12 characters with uppercase, lowercase, number, and symbol.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Password and Confirm Password do not match.");
      return;
    }
    if (!consent) {
      setError("Explicit DPDP Act 2023 consent is required.");
      return;
    }

    setLoading(true);
    try {
      const data = await apiFetch("/auth/register/start", {
        method: "POST",
        maxRetries: 0,
        body: JSON.stringify({
          full_name: fullName.trim(),
          email: email.trim(),
          country_code: countryCode,
          phone_number: phoneNumber.trim(),
          password,
          confirm_password: confirmPassword,
          preferred_language: lang,
          state_code: stateCode || null,
          dpdp_consent: consent,
          captcha_token: captchaToken,
          captcha_answer: captchaAnswer.trim(),
        }),
      });
      if (data.status === "account_activated") {
        if (data.access_token && data.user) {
          setAuthSession(data.user, data.access_token, data.refresh_token);
          router.push("/dashboard");
          return;
        }
        setDoneMsg(data.message || "Your account is active — please sign in.");
        setStep("done");
        return;
      }
      setFlowToken(data.flow_token);
      setChallengeId(data.challenge_id);
      setMaskedEmail(data.masked_email);
      setMaskedPhone(data.masked_phone);
      setExpiresIn(data.expires_in || 600);
      setResendCooldown(data.resend_cooldown || 60);
      setStep("email_otp");
    } catch (err: any) {
      setError(err.message || "Unable to start registration.");
      await refreshCaptcha();
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyEmail = async (otp: string, activeChallengeId: string) => {
    const res = await apiFetch("/auth/register/verify-email", {
      method: "POST",
      body: JSON.stringify({
        flow_token: flowToken,
        challenge_id: activeChallengeId,
        otp,
      }),
    });
    if (res.status === "account_activated") {
      if (res.access_token && res.user) {
        setAuthSession(res.user, res.access_token, res.refresh_token);
        router.push("/dashboard");
        return;
      }
      setDoneMsg(res.message || "Email verified! Your account is now active — please sign in.");
      setStep("done");
      return;
    }
    setFlowToken(res.flow_token);
    setChallengeId(res.challenge_id);
    setMaskedPhone(res.masked_phone || maskedPhone);
    setExpiresIn(res.expires_in || 300);
    setResendCooldown(res.resend_cooldown || 60);
    setStep("phone_otp");
  };

  const handleVerifyPhone = async (otp: string, activeChallengeId: string) => {
    const res = await apiFetch("/auth/register/verify-phone", {
      method: "POST",
      body: JSON.stringify({
        flow_token: flowToken,
        challenge_id: activeChallengeId,
        otp,
      }),
    });
    setDoneMsg(res.message || "");
    setStep("done");
  };

  const instantActivation = authCaps !== null && !authCaps.email_otp_enabled;
  const emailOnlyOtp = authCaps !== null && authCaps.email_otp_enabled && !authCaps.sms_otp_enabled;
  const stepItems = instantActivation
    ? [
        { n: 1, label: "Details" },
        { n: 4, label: "Activated" },
      ]
    : emailOnlyOtp
    ? [
        { n: 1, label: "Details" },
        { n: 2, label: "Email OTP" },
        { n: 4, label: "Activated" },
      ]
    : [
        { n: 1, label: "Details" },
        { n: 2, label: "Email OTP" },
        { n: 3, label: "SMS OTP" },
        { n: 4, label: "Activated" },
      ];
  const stepIndex = step === "form" ? 1 : step === "email_otp" ? 2 : step === "phone_otp" ? 3 : 4;

  return (
    <div className="max-w-lg mx-auto px-4 py-10">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-6">
        <div className="text-center space-y-1.5">
          <JanAdhikarLogoMark size={44} className="mx-auto drop-shadow-sm" />
          <h1 className="text-2xl font-bold text-secondary">Create JanAdhikar Account</h1>
          <p className="text-xs text-muted">
            {instantActivation
              ? "Accounts are optional. Sign up with Google or create your account below for instant access."
              : emailOnlyOtp
              ? "Accounts are optional. Quick Email OTP verification is required before activation."
              : "Accounts are optional. Both Email OTP and Mobile SMS OTP verification are required before activation."}
          </p>
        </div>

        {/* Step progress indicator */}
        <div className={`grid ${instantActivation ? "grid-cols-2" : emailOnlyOtp ? "grid-cols-3" : "grid-cols-2 sm:grid-cols-4"} gap-1.5 text-[11px] font-semibold text-center`}>
          {stepItems.map((item, idx) => (
            <div
              key={item.n}
              className={`py-1.5 px-1 rounded-lg border ${
                stepIndex === item.n
                  ? "bg-emerald-50 border-primary text-primary"
                  : stepIndex > item.n
                  ? "bg-primary text-white border-primary"
                  : "bg-slate-50 border-slate-200 text-muted"
              }`}
            >
              {idx + 1}. {item.label}
            </div>
          ))}
        </div>

        {step === "form" && (
          <div className="space-y-4">
            <GoogleSignInButton onError={(m) => setError(m)} />
            <div className="relative flex py-1 items-center">
              <div className="flex-grow border-t border-slate-200" />
              <span className="shrink mx-3 text-[11px] uppercase tracking-wider text-muted font-semibold">
                or register with email & mobile
              </span>
              <div className="flex-grow border-t border-slate-200" />
            </div>

            <form onSubmit={handleStartRegistration} className="space-y-4">
              <div>
                <label htmlFor="reg-name" className="block text-xs font-semibold text-secondary mb-1">
                  Full Name *
                </label>
                <input
                  id="reg-name"
                  type="text"
                  required
                  minLength={2}
                  autoComplete="name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Enter your full name"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>

              <div>
                <label htmlFor="reg-email" className="block text-xs font-semibold text-secondary mb-1">
                  Email Address *
                </label>
                <input
                  id="reg-email"
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>

              <CountryPhoneInput
                id="reg-phone"
                countryCode={countryCode}
                onCountryCodeChange={setCountryCode}
                phoneNumber={phoneNumber}
                onPhoneNumberChange={setPhoneNumber}
              />

              <PasswordInput
                id="reg-pass"
                label="Password"
                value={password}
                onChange={setPassword}
                showStrength
                autoComplete="new-password"
              />

              <PasswordInput
                id="reg-confirm-pass"
                label="Confirm Password"
                value={confirmPassword}
                onChange={setConfirmPassword}
                placeholder="Re-enter your password"
                autoComplete="new-password"
              />
              {confirmPassword.length > 0 && password !== confirmPassword && (
                <p className="text-xs text-red-600 -mt-2">Passwords do not match.</p>
              )}

              <div>
                <label htmlFor="reg-state" className="block text-xs font-semibold text-secondary mb-1">
                  Home State / UT (optional)
                </label>
                <select
                  id="reg-state"
                  value={stateCode}
                  onChange={(e) => setStateCode(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white"
                >
                  <option value="">All India</option>
                  {states.map((s) => (
                    <option key={s.code} value={s.code}>
                      {s.name_en}
                    </option>
                  ))}
                </select>
              </div>

              <CaptchaBox
                id="reg-captcha"
                imageUrl={captchaImage}
                answer={captchaAnswer}
                onAnswerChange={setCaptchaAnswer}
                onRefresh={refreshCaptcha}
                loading={captchaLoading}
              />

              <label className="flex items-start gap-2.5 text-xs text-ink bg-slate-50 p-3 rounded-xl border border-slate-200">
                <input
                  type="checkbox"
                  required
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  I consent under the DPDP Act, 2023 to JanAdhikar storing my name, verified email, mobile number, and saved case notes for personal use.{" "}
                  <Link href="/privacy" className="text-primary underline">
                    Privacy Policy
                  </Link>
                  .
                </span>
              </label>

              {error && (
                <div role="alert" className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 disabled:opacity-60 min-h-[44px] inline-flex items-center justify-center gap-2"
              >
                {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                <span>{loading ? "Sending Email OTP..." : "Create Account"}</span>
              </button>
            </form>
          </div>
        )}

        {step === "email_otp" && (
          <OtpVerificationCard
            title="Verify Your Email Address"
            subtitle={
              authCaps && !authCaps.sms_otp_enabled
                ? "Enter the 6-digit code sent to your email address (valid for 10 minutes) to activate your account."
                : "Step 2 of 3: Enter the 6-digit code sent to your email address. After verification, we will send an SMS OTP to your phone."
            }
            channel="email"
            maskedTarget={maskedEmail}
            flowToken={flowToken}
            challengeId={challengeId}
            purpose="register_email"
            expiresIn={expiresIn}
            resendCooldown={resendCooldown}
            onChallengeRefreshed={setChallengeId}
            onVerify={handleVerifyEmail}
            verifyLabel={
              authCaps && !authCaps.sms_otp_enabled
                ? "Verify Email"
                : "Verify Email & Continue to SMS OTP"
            }
          />
        )}

        {step === "phone_otp" && (
          <OtpVerificationCard
            title="Verify Your Mobile Number"
            subtitle="Step 3 of 3: Email verified! Now enter the 6-digit SMS OTP sent to your mobile number to activate your account."
            channel="sms"
            maskedTarget={maskedPhone}
            flowToken={flowToken}
            challengeId={challengeId}
            purpose="register_phone"
            expiresIn={expiresIn}
            resendCooldown={resendCooldown}
            onChallengeRefreshed={setChallengeId}
            onVerify={handleVerifyPhone}
            verifyLabel="Verify Mobile & Activate Account"
          />
        )}

        {step === "done" && (
          <div className="text-center space-y-4 py-4">
            <CheckCircle2 className="w-12 h-12 text-emerald-600 mx-auto" />
            <h2 className="text-xl font-bold text-secondary">Account Created & Activated</h2>
            <p className="text-sm text-muted">
              {doneMsg || `Your account (${maskedEmail || email}) is now active. You can sign in below.`}
            </p>
            <Link
              href="/login?registered=1"
              className="inline-flex items-center justify-center w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 min-h-[44px]"
            >
              Proceed to Sign In
            </Link>
          </div>
        )}

        <div className="text-center text-xs text-muted pt-3 border-t border-slate-100">
          Already have a verified account?{" "}
          <Link href="/login" className="text-primary font-semibold hover:underline">
            Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}

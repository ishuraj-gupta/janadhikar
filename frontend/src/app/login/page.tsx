"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2, Mail, Smartphone } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { JanAdhikarLogoMark } from "@/components/JanAdhikarLogo";
import { apiFetch } from "@/lib/api";
import { CountryPhoneInput } from "@/components/auth/CountryPhoneInput";
import { CaptchaBox } from "@/components/auth/CaptchaBox";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { OtpVerificationCard } from "@/components/auth/OtpVerificationCard";
import { PasswordInput } from "@/components/auth/PasswordInput";

type LoginMode = "email" | "phone";

function LoginContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setAuthSession } = useApp();

  const [mode, setMode] = useState<LoginMode>("email");
  const [email, setEmail] = useState("");
  const [countryCode, setCountryCode] = useState("+91");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);

  const [otpStep, setOtpStep] = useState<{
    flowToken: string;
    challengeId: string;
    channel: "email" | "sms";
    purpose: "login_email" | "login_phone";
    maskedTarget: string;
    expiresIn: number;
    resendCooldown: number;
  } | null>(null);

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [authCaps, setAuthCaps] = useState<{ email_otp_enabled: boolean; sms_otp_enabled: boolean } | null>(null);
  const [captchaToken, setCaptchaToken] = useState("");
  const [captchaImage, setCaptchaImage] = useState("");
  const [captchaAnswer, setCaptchaAnswer] = useState("");
  const [captchaLoading, setCaptchaLoading] = useState(false);

  const refreshCaptcha = async () => {
    setCaptchaLoading(true);
    try {
      const cap = await apiFetch("/auth/captcha");
      setCaptchaToken(cap.captcha_token || "");
      setCaptchaImage(cap.image_data_url || "");
      setCaptchaAnswer("");
    } catch {
      // ignore transient error
    } finally {
      setCaptchaLoading(false);
    }
  };

  useEffect(() => {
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

  const justRegistered = searchParams.get("registered") === "1";
  const justReset = searchParams.get("reset") === "1";

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const endpoint = mode === "email" ? "/auth/login/email" : "/auth/login/phone";
      const payload =
        mode === "email"
          ? {
              email: email.trim(),
              password,
              remember_me: rememberMe,
              captcha_token: captchaToken,
              captcha_answer: captchaAnswer.trim(),
            }
          : {
              country_code: countryCode,
              phone_number: phoneNumber.trim(),
              password,
              remember_me: rememberMe,
              captcha_token: captchaToken,
              captcha_answer: captchaAnswer.trim(),
            };

      const data = await apiFetch(endpoint, {
        method: "POST",
        body: JSON.stringify(payload),
      });

      if (data.status === "authenticated") {
        setAuthSession(data.user, data.access_token, data.refresh_token);
        if (data.user?.role && data.user.role !== "citizen") {
          router.push("/admin");
        } else {
          router.push("/dashboard");
        }
        return;
      }

      setOtpStep({
        flowToken: data.flow_token,
        challengeId: data.challenge_id,
        channel: data.channel,
        purpose: data.channel === "sms" ? "login_phone" : "login_email",
        maskedTarget: data.masked_target,
        expiresIn: data.expires_in || 300,
        resendCooldown: data.resend_cooldown || 60,
      });
    } catch (err: any) {
      setError(err.message || "Invalid credentials.");
      refreshCaptcha();
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyLoginOtp = async (otp: string, activeChallengeId: string) => {
    if (!otpStep) return;
    const data = await apiFetch("/auth/login/verify-otp", {
      method: "POST",
      body: JSON.stringify({
        flow_token: otpStep.flowToken,
        challenge_id: activeChallengeId,
        otp,
        remember_me: rememberMe,
      }),
    });
    setAuthSession(data.user, data.access_token, data.refresh_token);
    if (data.user.role && data.user.role !== "citizen") {
      router.push("/admin");
    } else {
      router.push("/dashboard");
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-7 shadow-sm space-y-5">
        <div className="text-center space-y-1.5">
          <JanAdhikarLogoMark size={44} className="mx-auto drop-shadow-sm" />
          <h1 className="text-2xl font-bold text-secondary">Sign In to JanAdhikar</h1>
          <p className="text-xs text-muted">
            {authCaps && !authCaps.email_otp_enabled && !authCaps.sms_otp_enabled
              ? "Sign in with your Email or Mobile Number & Password, or Continue with Google."
              : "Two-factor verification enabled via Email OTP, Mobile SMS OTP, or verified Google Sign-In."}
          </p>
        </div>

        {justRegistered && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
            Account verified & activated! Sign in below using your registered email or mobile number.
          </div>
        )}
        {justReset && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
            Password reset complete and old sessions revoked. Please sign in with your new password.
          </div>
        )}

        {!otpStep ? (
          <div className="space-y-4">
            {/* Login Method Tabs */}
            <div className="grid grid-cols-2 gap-1.5 bg-slate-100 p-1 rounded-xl" role="tablist">
              <button
                type="button"
                role="tab"
                aria-selected={mode === "email"}
                onClick={() => {
                  setMode("email");
                  setError("");
                }}
                className={`py-2 px-3 rounded-lg text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition ${
                  mode === "email" ? "bg-white text-secondary shadow-sm" : "text-muted hover:text-secondary"
                }`}
              >
                <Mail className="w-3.5 h-3.5" /> Email & Password
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === "phone"}
                onClick={() => {
                  setMode("phone");
                  setError("");
                }}
                className={`py-2 px-3 rounded-lg text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition ${
                  mode === "phone" ? "bg-white text-secondary shadow-sm" : "text-muted hover:text-secondary"
                }`}
              >
                <Smartphone className="w-3.5 h-3.5" /> Phone & Password
              </button>
            </div>

            <form onSubmit={handlePasswordSubmit} className="space-y-4">
              {mode === "email" ? (
                <div>
                  <label htmlFor="login-email" className="block text-xs font-semibold text-secondary mb-1">
                    Registered Email Address *
                  </label>
                  <input
                    id="login-email"
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  />
                </div>
              ) : (
                <CountryPhoneInput
                  id="login-phone"
                  label="Registered Mobile Number"
                  countryCode={countryCode}
                  onCountryCodeChange={setCountryCode}
                  phoneNumber={phoneNumber}
                  onPhoneNumberChange={setPhoneNumber}
                />
              )}

              <PasswordInput
                id="login-password"
                label="Password"
                value={password}
                onChange={setPassword}
                placeholder="Enter your password"
                autoComplete="current-password"
              />

              <div className="flex items-center justify-between text-xs">
                <label className="inline-flex items-center gap-2 text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  <span>Remember me on this device</span>
                </label>
                <Link href="/forgot-password" className="text-primary font-semibold hover:underline">
                  Forgot Password?
                </Link>
              </div>

              <CaptchaBox
                id="login-captcha"
                imageUrl={captchaImage}
                answer={captchaAnswer}
                onAnswerChange={setCaptchaAnswer}
                onRefresh={refreshCaptcha}
                loading={captchaLoading}
              />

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
                <span>{loading ? "Checking credentials..." : "Sign In"}</span>
              </button>
            </form>

            <div className="relative flex py-1 items-center">
              <div className="flex-grow border-t border-slate-200" />
              <span className="shrink mx-3 text-[11px] uppercase tracking-wider text-muted font-semibold">or</span>
              <div className="flex-grow border-t border-slate-200" />
            </div>

            <GoogleSignInButton rememberMe={rememberMe} onError={(m) => setError(m)} />
          </div>
        ) : (
          <div className="space-y-4">
            <OtpVerificationCard
              title={otpStep.channel === "sms" ? "SMS Login Verification" : "Email Login Verification"}
              subtitle="Enter the 6-digit one-time verification code sent to complete sign-in."
              channel={otpStep.channel}
              maskedTarget={otpStep.maskedTarget}
              flowToken={otpStep.flowToken}
              challengeId={otpStep.challengeId}
              purpose={otpStep.purpose}
              expiresIn={otpStep.expiresIn}
              resendCooldown={otpStep.resendCooldown}
              onChallengeRefreshed={(cid) => setOtpStep({ ...otpStep, challengeId: cid })}
              onVerify={handleVerifyLoginOtp}
              verifyLabel="Verify OTP & Open Dashboard"
            />
            <button
              type="button"
              onClick={() => setOtpStep(null)}
              className="w-full text-center text-xs text-muted hover:text-secondary underline"
            >
              Use a different email or phone number
            </button>
          </div>
        )}

        <div className="text-center text-xs text-muted pt-3 border-t border-slate-100">
          Need an optional account to save cases?{" "}
          <Link href="/register" className="text-primary font-semibold hover:underline">
            Create Account
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="max-w-md mx-auto px-4 py-14 text-center text-sm text-muted">Loading sign-in...</div>}>
      <LoginContent />
    </Suspense>
  );
}

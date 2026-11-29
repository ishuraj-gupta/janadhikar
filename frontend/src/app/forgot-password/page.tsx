"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, Loader2, Mail, Smartphone } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { JanAdhikarLogoMark } from "@/components/JanAdhikarLogo";
import { CountryPhoneInput } from "@/components/auth/CountryPhoneInput";
import { OtpVerificationCard } from "@/components/auth/OtpVerificationCard";
import { PasswordInput, validatePasswordClient } from "@/components/auth/PasswordInput";

type RecoveryStep = "request" | "verify_otp" | "new_password" | "done";

export default function ForgotPasswordPage() {
  const [step, setStep] = useState<RecoveryStep>("request");
  const [channel, setChannel] = useState<"email" | "sms">("email");
  const [email, setEmail] = useState("");
  const [countryCode, setCountryCode] = useState("+91");
  const [phoneNumber, setPhoneNumber] = useState("");

  const [flowToken, setFlowToken] = useState("");
  const [challengeId, setChallengeId] = useState("");
  const [maskedTarget, setMaskedTarget] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [expiresIn, setExpiresIn] = useState(300);
  const [resendCooldown, setResendCooldown] = useState(60);

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const [authCaps, setAuthCaps] = useState<{ email_otp_enabled: boolean; sms_otp_enabled: boolean } | null>(null);

  useEffect(() => {
    apiFetch("/auth/google/config")
      .then((r) =>
        setAuthCaps({
          email_otp_enabled: Boolean(r?.email_otp_enabled),
          sms_otp_enabled: Boolean(r?.sms_otp_enabled),
        })
      )
      .catch(() => {});
  }, []);

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const payload =
        channel === "email"
          ? { channel: "email", email: email.trim() }
          : { channel: "sms", country_code: countryCode, phone_number: phoneNumber.trim() };

      const res = await apiFetch("/auth/recovery/request", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setFlowToken(res.flow_token);
      setChallengeId(res.challenge_id);
      setMaskedTarget(res.masked_target);
      setExpiresIn(res.expires_in || 300);
      setResendCooldown(res.resend_cooldown || 60);
      setInfo(res.message);
      setStep("verify_otp");
    } catch (err: any) {
      setError(err.message || "Unable to initiate password recovery.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (otp: string, activeChallengeId: string) => {
    const res = await apiFetch("/auth/recovery/verify-otp", {
      method: "POST",
      body: JSON.stringify({
        flow_token: flowToken,
        challenge_id: activeChallengeId,
        otp,
      }),
    });
    setResetToken(res.reset_token);
    setStep("new_password");
  };

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const checks = validatePasswordClient(newPassword);
    if (!Object.values(checks).every(Boolean)) {
      setError("Password must be at least 12 characters with uppercase, lowercase, number, and symbol.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("New Password and Confirm Password do not match.");
      return;
    }
    setLoading(true);
    try {
      await apiFetch("/auth/recovery/reset-password", {
        method: "POST",
        body: JSON.stringify({
          reset_token: resetToken,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      setStep("done");
    } catch (err: any) {
      setError(err.message || "Password reset failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-7 shadow-sm space-y-5">
        <div className="text-center space-y-1.5">
          <JanAdhikarLogoMark size={44} className="mx-auto drop-shadow-sm" />
          <h1 className="text-2xl font-bold text-secondary">Account Recovery</h1>
          <p className="text-xs text-muted">
            Reset your password securely using verified Email OTP or Mobile SMS OTP. All active sessions will be revoked.
          </p>
        </div>

        {step === "request" && authCaps && !authCaps.email_otp_enabled && !authCaps.sms_otp_enabled && (
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 space-y-1.5">
            <p className="font-semibold">OTP recovery delivery is currently paused</p>
            <p>
              Email and SMS delivery providers are not active right now. If your account is linked to Google, you can sign in directly on the{" "}
              <Link href="/login" className="underline font-semibold">
                Sign In page
              </Link>
              .
            </p>
          </div>
        )}

        {step === "request" && (
          <form onSubmit={handleRequestOtp} className="space-y-4">
            <div className="grid grid-cols-2 gap-1.5 bg-slate-100 p-1 rounded-xl" role="tablist" aria-label="Recovery channel">
              <button
                type="button"
                role="tab"
                aria-selected={channel === "email"}
                onClick={() => {
                  setChannel("email");
                  setError("");
                }}
                className={`py-2 px-3 rounded-lg text-xs font-semibold inline-flex items-center justify-center gap-1.5 ${
                  channel === "email" ? "bg-white text-secondary shadow-sm" : "text-muted"
                }`}
              >
                <Mail className="w-3.5 h-3.5" /> Via Email
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={channel === "sms"}
                onClick={() => {
                  setChannel("sms");
                  setError("");
                }}
                className={`py-2 px-3 rounded-lg text-xs font-semibold inline-flex items-center justify-center gap-1.5 ${
                  channel === "sms" ? "bg-white text-secondary shadow-sm" : "text-muted"
                }`}
              >
                <Smartphone className="w-3.5 h-3.5" /> Via Mobile SMS
              </button>
            </div>

            {channel === "email" ? (
              <div>
                <label htmlFor="rec-email" className="block text-xs font-semibold text-secondary mb-1">
                  Registered Email Address *
                </label>
                <input
                  id="rec-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                />
              </div>
            ) : (
              <CountryPhoneInput
                id="rec-phone"
                label="Registered Mobile Number"
                countryCode={countryCode}
                onCountryCodeChange={setCountryCode}
                phoneNumber={phoneNumber}
                onPhoneNumberChange={setPhoneNumber}
              />
            )}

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
              <span>{loading ? "Sending Recovery OTP..." : "Send 6-Digit Recovery Code"}</span>
            </button>
          </form>
        )}

        {step === "verify_otp" && (
          <div className="space-y-3">
            {info && (
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-secondary">{info}</div>
            )}
            <OtpVerificationCard
              title="Enter Recovery OTP"
              subtitle="Verify your identity with the 6-digit recovery code."
              channel={channel}
              maskedTarget={maskedTarget}
              flowToken={flowToken}
              challengeId={challengeId}
              purpose="recovery_otp"
              expiresIn={expiresIn}
              resendCooldown={resendCooldown}
              onChallengeRefreshed={setChallengeId}
              onVerify={handleVerifyOtp}
              verifyLabel="Verify Recovery Code"
            />
          </div>
        )}

        {step === "new_password" && (
          <form onSubmit={handleResetPassword} className="space-y-4">
            <PasswordInput
              id="rec-new-pass"
              label="New Strong Password"
              value={newPassword}
              onChange={setNewPassword}
              showStrength
              autoComplete="new-password"
            />
            <PasswordInput
              id="rec-confirm-pass"
              label="Confirm New Password"
              value={confirmPassword}
              onChange={setConfirmPassword}
              placeholder="Re-enter new password"
              autoComplete="new-password"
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
              <span>{loading ? "Updating Password..." : "Reset Password & Revoke Old Sessions"}</span>
            </button>
          </form>
        )}

        {step === "done" && (
          <div className="text-center space-y-4 py-3">
            <CheckCircle2 className="w-11 h-11 text-emerald-600 mx-auto" />
            <h2 className="text-lg font-bold text-secondary">Password Reset Successful</h2>
            <p className="text-xs text-muted">
              All previous sessions have been logged out for your protection. Sign in with your new password.
            </p>
            <Link
              href="/login?reset=1"
              className="inline-flex items-center justify-center w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 min-h-[44px]"
            >
              Return to Sign In
            </Link>
          </div>
        )}

        <div className="text-center text-xs text-muted pt-3 border-t border-slate-100">
          Remembered your password?{" "}
          <Link href="/login" className="text-primary font-semibold hover:underline">
            Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}

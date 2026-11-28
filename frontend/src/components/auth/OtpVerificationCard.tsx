"use client";

import React, { useEffect, useRef, useState } from "react";
import { Loader2, Mail, RefreshCw, ShieldCheck, Smartphone } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface OtpVerificationCardProps {
  title: string;
  subtitle: string;
  channel: "email" | "sms";
  maskedTarget: string;
  flowToken: string;
  challengeId: string;
  purpose: string;
  expiresIn?: number;
  resendCooldown?: number;
  onChallengeRefreshed?: (newChallengeId: string) => void;
  onVerify: (otp: string, challengeId: string) => Promise<void>;
  verifyLabel?: string;
}

export function OtpVerificationCard({
  title,
  subtitle,
  channel,
  maskedTarget,
  flowToken,
  challengeId,
  purpose,
  expiresIn = 300,
  resendCooldown = 60,
  onChallengeRefreshed,
  onVerify,
  verifyLabel = "Verify Code",
}: OtpVerificationCardProps) {
  const [digits, setDigits] = useState<string[]>(["", "", "", "", "", ""]);
  const [activeChallengeId, setActiveChallengeId] = useState(challengeId);
  const [expiryRemaining, setExpiryRemaining] = useState(expiresIn);
  const [cooldownRemaining, setCooldownRemaining] = useState(resendCooldown);
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);

  useEffect(() => {
    setActiveChallengeId(challengeId);
    setDigits(["", "", "", "", "", ""]);
    setExpiryRemaining(expiresIn);
    setCooldownRemaining(resendCooldown);
    setError("");
    inputRefs.current[0]?.focus();
  }, [challengeId, expiresIn, resendCooldown]);

  useEffect(() => {
    const timer = setInterval(() => {
      setExpiryRemaining((s) => (s > 0 ? s - 1 : 0));
      setCooldownRemaining((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const formatTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  };

  const handleDigitChange = (idx: number, raw: string) => {
    const clean = raw.replace(/\D/g, "");
    if (!clean) {
      const next = [...digits];
      next[idx] = "";
      setDigits(next);
      return;
    }
    if (clean.length > 1) {
      const chars = clean.slice(0, 6).split("");
      const next = [...digits];
      for (let i = 0; i < 6; i++) {
        next[i] = chars[i] || "";
      }
      setDigits(next);
      const focusIdx = Math.min(5, chars.length);
      inputRefs.current[focusIdx]?.focus();
      return;
    }
    const next = [...digits];
    next[idx] = clean;
    setDigits(next);
    if (idx < 5) {
      inputRefs.current[idx + 1]?.focus();
    }
  };

  const handleKeyDown = (idx: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !digits[idx] && idx > 0) {
      inputRefs.current[idx - 1]?.focus();
    } else if (e.key === "ArrowLeft" && idx > 0) {
      inputRefs.current[idx - 1]?.focus();
    } else if (e.key === "ArrowRight" && idx < 5) {
      inputRefs.current[idx + 1]?.focus();
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (pasted.length > 0) {
      e.preventDefault();
      const next = ["", "", "", "", "", ""];
      for (let i = 0; i < pasted.length; i++) {
        next[i] = pasted[i];
      }
      setDigits(next);
      inputRefs.current[Math.min(5, pasted.length - 1)]?.focus();
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const otp = digits.join("");
    if (otp.length !== 6) {
      setError("Please enter all 6 digits.");
      return;
    }
    setError("");
    setInfo("");
    setVerifying(true);
    try {
      await onVerify(otp, activeChallengeId);
    } catch (err: any) {
      setError(err.message || "Verification failed.");
    } finally {
      setVerifying(false);
    }
  };

  const handleResend = async () => {
    if (cooldownRemaining > 0 || resending) return;
    setError("");
    setInfo("");
    setResending(true);
    try {
      const res = await apiFetch("/auth/otp/resend", {
        method: "POST",
        body: JSON.stringify({ flow_token: flowToken, purpose }),
      });
      setActiveChallengeId(res.challenge_id);
      onChallengeRefreshed?.(res.challenge_id);
      setDigits(["", "", "", "", "", ""]);
      setExpiryRemaining(res.expires_in || 300);
      setCooldownRemaining(res.resend_cooldown || 60);
      setInfo("A fresh 6-digit code has been sent.");
      inputRefs.current[0]?.focus();
    } catch (err: any) {
      setError(err.message || "Unable to resend verification code.");
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="text-center space-y-2">
        <div className="w-12 h-12 rounded-2xl bg-emerald-50 text-primary mx-auto flex items-center justify-center">
          {channel === "email" ? <Mail className="w-6 h-6" /> : <Smartphone className="w-6 h-6" />}
        </div>
        <h2 className="text-xl font-bold text-secondary">{title}</h2>
        <p className="text-xs text-muted leading-relaxed">{subtitle}</p>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-100 text-xs font-semibold text-secondary">
          <ShieldCheck className="w-3.5 h-3.5 text-primary" />
          <span>{maskedTarget}</span>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex justify-center gap-2 sm:gap-2.5" role="group" aria-label="6-digit verification code">
          {digits.map((d, idx) => (
            <input
              key={idx}
              ref={(el) => {
                inputRefs.current[idx] = el;
              }}
              type="text"
              inputMode="numeric"
              autoComplete={idx === 0 ? "one-time-code" : "off"}
              maxLength={6}
              aria-label={`OTP digit ${idx + 1}`}
              value={d}
              onChange={(e) => handleDigitChange(idx, e.target.value)}
              onKeyDown={(e) => handleKeyDown(idx, e)}
              onPaste={handlePaste}
              className="w-11 h-12 sm:w-12 sm:h-13 text-center text-lg font-bold rounded-xl border border-slate-300 bg-white text-secondary focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary"
            />
          ))}
        </div>

        <div className="flex items-center justify-between text-xs text-muted px-1">
          <span>
            Expires in:{" "}
            <strong className={expiryRemaining <= 30 ? "text-red-600" : "text-secondary"}>
              {formatTime(expiryRemaining)}
            </strong>
          </span>
          <button
            type="button"
            disabled={cooldownRemaining > 0 || resending}
            onClick={handleResend}
            className={`inline-flex items-center gap-1 font-semibold ${
              cooldownRemaining > 0 || resending
                ? "text-slate-400 cursor-not-allowed"
                : "text-primary hover:underline"
            }`}
          >
            <RefreshCw className={`w-3.5 h-3.5 ${resending ? "animate-spin" : ""}`} />
            <span>
              {cooldownRemaining > 0 ? `Resend in ${cooldownRemaining}s` : "Resend OTP"}
            </span>
          </button>
        </div>

        {info && (
          <div role="status" className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
            {info}
          </div>
        )}
        {error && (
          <div role="alert" className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={verifying || expiryRemaining === 0}
          className="w-full py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 disabled:opacity-50 min-h-[44px] inline-flex items-center justify-center gap-2"
        >
          {verifying && <Loader2 className="w-4 h-4 animate-spin" />}
          <span>{verifying ? "Verifying..." : verifyLabel}</span>
        </button>
      </form>
    </div>
  );
}

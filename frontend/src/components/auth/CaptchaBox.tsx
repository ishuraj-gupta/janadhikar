"use client";

import React from "react";
import { RefreshCw } from "lucide-react";

interface CaptchaBoxProps {
  imageUrl: string;
  answer: string;
  onAnswerChange: (val: string) => void;
  onRefresh: () => void;
  loading?: boolean;
  id?: string;
}

export function CaptchaBox({
  imageUrl,
  answer,
  onAnswerChange,
  onRefresh,
  loading = false,
  id = "auth-captcha-input",
}: CaptchaBoxProps) {
  return (
    <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-xs font-semibold text-secondary">
          Security Verification (CAPTCHA) *
        </label>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
          <span>New Code</span>
        </button>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="shrink-0 bg-white rounded-lg border border-slate-200 p-1 flex items-center justify-center min-h-[56px] min-w-[190px]">
          {imageUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={imageUrl}
              alt="Type the 5-character security code shown"
              width={190}
              height={56}
              className="rounded select-none"
            />
          ) : (
            <span className="text-xs text-muted">Loading code...</span>
          )}
        </div>
        <input
          id={id}
          type="text"
          required
          maxLength={8}
          autoComplete="off"
          spellCheck={false}
          value={answer}
          onChange={(e) => onAnswerChange(e.target.value.toUpperCase())}
          placeholder="Enter code"
          className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-mono tracking-widest uppercase placeholder:tracking-normal placeholder:normal-case placeholder:font-sans focus:outline-none focus:ring-2 focus:ring-primary"
        />
      </div>
    </div>
  );
}

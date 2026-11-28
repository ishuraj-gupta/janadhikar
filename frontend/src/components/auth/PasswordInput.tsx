"use client";

import React, { useState } from "react";
import { Check, Eye, EyeOff, X } from "lucide-react";

interface PasswordInputProps {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  required?: boolean;
  showStrength?: boolean;
  autoComplete?: string;
}

export function validatePasswordClient(pw: string) {
  return {
    length: pw.length >= 12,
    upper: /[A-Z]/.test(pw),
    lower: /[a-z]/.test(pw),
    digit: /\d/.test(pw),
    special: /[^A-Za-z0-9\s]/.test(pw),
  };
}

export function PasswordInput({
  id,
  label,
  value,
  onChange,
  placeholder = "Minimum 12 characters",
  required = true,
  showStrength = false,
  autoComplete = "current-password",
}: PasswordInputProps) {
  const [visible, setVisible] = useState(false);
  const checks = validatePasswordClient(value);
  const score = Object.values(checks).filter(Boolean).length;

  return (
    <div>
      <label htmlFor={id} className="block text-xs font-semibold text-secondary mb-1">
        {label} {required ? "*" : ""}
      </label>
      <div className="relative">
        <input
          id={id}
          type={visible ? "text" : "password"}
          required={required}
          autoComplete={autoComplete}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="w-full rounded-xl border border-slate-300 pl-3.5 pr-11 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        />
        <button
          type="button"
          onClick={() => setVisible(!visible)}
          aria-label={visible ? "Hide password" : "Show password"}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 rounded-lg text-muted hover:text-secondary focus:outline-none focus:ring-2 focus:ring-primary"
        >
          {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>

      {showStrength && value.length > 0 && (
        <div className="mt-2 space-y-1.5">
          <div className="grid grid-cols-5 gap-1">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className={`h-1 rounded-full transition-colors ${
                  score >= i
                    ? score >= 5
                      ? "bg-emerald-600"
                      : score >= 3
                      ? "bg-amber-500"
                      : "bg-red-500"
                    : "bg-slate-200"
                }`}
              />
            ))}
          </div>
          <div className="grid grid-cols-2 gap-x-2 gap-y-0.5 text-[11px]">
            {[
              { ok: checks.length, text: "12+ characters" },
              { ok: checks.upper, text: "Uppercase (A-Z)" },
              { ok: checks.lower, text: "Lowercase (a-z)" },
              { ok: checks.digit, text: "Number (0-9)" },
              { ok: checks.special, text: "Special symbol (!@#...)" },
            ].map((item) => (
              <div key={item.text} className={`flex items-center gap-1 ${item.ok ? "text-emerald-700" : "text-muted"}`}>
                {item.ok ? <Check className="w-3 h-3 shrink-0" /> : <X className="w-3 h-3 shrink-0" />}
                <span>{item.text}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

"use client";

import React from "react";

const COUNTRY_CODES = [
  { code: "+91", label: "India (+91)" },
  { code: "+1", label: "USA / Canada (+1)" },
  { code: "+44", label: "UK (+44)" },
  { code: "+971", label: "UAE (+971)" },
  { code: "+65", label: "Singapore (+65)" },
  { code: "+61", label: "Australia (+61)" },
  { code: "+49", label: "Germany (+49)" },
];

interface CountryPhoneInputProps {
  id?: string;
  label?: string;
  countryCode: string;
  onCountryCodeChange: (v: string) => void;
  phoneNumber: string;
  onPhoneNumberChange: (v: string) => void;
  required?: boolean;
}

export function CountryPhoneInput({
  id = "phone-input",
  label = "Mobile Number",
  countryCode,
  onCountryCodeChange,
  phoneNumber,
  onPhoneNumberChange,
  required = true,
}: CountryPhoneInputProps) {
  return (
    <div>
      <label htmlFor={id} className="block text-xs font-semibold text-secondary mb-1">
        {label} {required ? "*" : ""}
      </label>
      <div className="flex gap-2">
        <select
          aria-label="Country calling code"
          value={countryCode}
          onChange={(e) => onCountryCodeChange(e.target.value)}
          className="w-36 shrink-0 rounded-xl border border-slate-300 px-2.5 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary"
        >
          {COUNTRY_CODES.map((c) => (
            <option key={c.code} value={c.code}>
              {c.label}
            </option>
          ))}
        </select>
        <input
          id={id}
          type="tel"
          inputMode="numeric"
          autoComplete="tel-national"
          required={required}
          value={phoneNumber}
          onChange={(e) => onPhoneNumberChange(e.target.value.replace(/[^\d\s-]/g, ""))}
          placeholder={countryCode === "+91" ? "9876543210" : "Phone number"}
          className="flex-1 min-w-0 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        />
      </div>
      {countryCode === "+91" && (
        <p className="text-[11px] text-muted mt-1">10-digit Indian mobile number for SMS OTP verification.</p>
      )}
    </div>
  );
}

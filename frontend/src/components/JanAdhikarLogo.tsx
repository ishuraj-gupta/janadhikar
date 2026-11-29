"use client";

import React, { useId } from "react";

interface LogoMarkProps {
  size?: number;
  className?: string;
}

/**
 * Sovereign Civic Shield & Resolution Mark for JanAdhikar.
 * Designed for crisp recognition from 16px favicons up to full hero banners.
 */
export function JanAdhikarLogoMark({ size = 38, className = "" }: LogoMarkProps) {
  const uid = useId().replace(/:/g, "");
  const bgGradId = `ja-bg-${uid}`;
  const shieldGradId = `ja-shield-${uid}`;
  const accentGradId = `ja-accent-${uid}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 100 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className={`shrink-0 ${className}`}
    >
      <defs>
        <linearGradient id={bgGradId} x1="10" y1="6" x2="90" y2="94" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#166534" />
          <stop offset="100%" stopColor="#0D4A26" />
        </linearGradient>
        <linearGradient id={shieldGradId} x1="50" y1="18" x2="50" y2="85" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#163352" />
          <stop offset="100%" stopColor="#0B1B2E" />
        </linearGradient>
        <linearGradient id={accentGradId} x1="36" y1="42" x2="66" y2="62" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#4ADE80" />
          <stop offset="100%" stopColor="#22C55E" />
        </linearGradient>
      </defs>

      {/* Rounded Sovereign Emerald Badge */}
      <rect x="4" y="4" width="92" height="92" rx="22" fill={`url(#${bgGradId})`} />
      <rect
        x="5.5"
        y="5.5"
        width="89"
        height="89"
        rx="20.5"
        stroke="#4ADE80"
        strokeOpacity="0.32"
        strokeWidth="1.5"
      />

      {/* Warm Saffron Citizen Beacon Arc */}
      <path
        d="M32 22 C38 14.5 62 14.5 68 22"
        stroke="#FBBF24"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeOpacity="0.92"
      />
      <circle cx="50" cy="13.5" r="2.5" fill="#FBBF24" />
      <circle cx="38" cy="15.8" r="1.8" fill="#FDE68A" />
      <circle cx="62" cy="15.8" r="1.8" fill="#FDE68A" />

      {/* Protective Civic Shield */}
      <path
        d="M50 20 L77 30.2 V50.5 C77 66.2 65.4 79.4 50 84.5 C34.6 79.4 23 66.2 23 50.5 V30.2 L50 20 Z"
        fill={`url(#${shieldGradId})`}
        stroke="#FFFFFF"
        strokeWidth="3.2"
        strokeLinejoin="round"
      />

      {/* Justice Pillar Highlight Star */}
      <circle cx="50" cy="34.5" r="3.2" fill="#FBBF24" />

      {/* Bold Verified Resolution Checkmark */}
      <path
        d="M36.5 51.5 L46 61 L64.5 41.5"
        stroke={`url(#${accentGradId})`}
        strokeWidth="6.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Balanced Justice Base Bar */}
      <path
        d="M39 70 H61"
        stroke="#FBBF24"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeOpacity="0.95"
      />
    </svg>
  );
}

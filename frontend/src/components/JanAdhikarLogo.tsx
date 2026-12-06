"use client";

import React from "react";

interface LogoMarkProps {
  size?: number;
  className?: string;
  onDark?: boolean;
}

/**
 * Official JanAdhikar Brand Emblem Mark.
 */
export function JanAdhikarLogoMark({ size = 38, className = "", onDark = false }: LogoMarkProps) {
  return (
    <img
      src="/logo-mark.png"
      alt="JanAdhikar Logo"
      width={size}
      height={size}
      className={`shrink-0 object-contain ${
        onDark ? "bg-white rounded-xl p-1" : ""
      } ${className}`}
      style={{ width: size, height: size }}
    />
  );
}

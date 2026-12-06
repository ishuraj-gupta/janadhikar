"use client";

import React from "react";
import Link from "next/link";
import { ChevronRight, Home } from "lucide-react";
import { useApp } from "@/context/AppContext";

export interface BreadcrumbItem {
  labelEn: string;
  labelHi: string;
  href?: string;
}

export function Breadcrumbs({ items }: { items: BreadcrumbItem[] }) {
  const { lang } = useApp();

  return (
    <nav aria-label="Breadcrumb" className="text-xs text-muted flex flex-wrap items-center gap-1.5">
      <Link
        href="/"
        className="inline-flex items-center gap-1 hover:text-primary transition-colors"
      >
        <Home className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
        <span>{lang === "hi" ? "होम" : "Home"}</span>
      </Link>
      {items.map((item, idx) => (
        <React.Fragment key={idx}>
          <ChevronRight className="w-3.5 h-3.5 text-slate-400" strokeWidth={1.5} aria-hidden="true" />
          {item.href ? (
            <Link href={item.href} className="hover:text-primary transition-colors">
              {lang === "hi" ? item.labelHi : item.labelEn}
            </Link>
          ) : (
            <span className="text-secondary font-medium">
              {lang === "hi" ? item.labelHi : item.labelEn}
            </span>
          )}
        </React.Fragment>
      ))}
    </nav>
  );
}

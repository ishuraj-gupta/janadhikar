import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Employment & Worker Assistance",
  description: "Navigate MGNREGA wage rights, e-Shram UAN registration, and PM Vishwakarma artisan support.",
  alternates: { canonical: "/modules/employment" },
};

export default function EmploymentLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Healthcare & Ayushman Bharat Navigation",
  description: "Check Ayushman Bharat PM-JAY eligibility, 70+ Vaya Vandana coverage, and PMMVY maternity assistance.",
  alternates: { canonical: "/modules/healthcare" },
};

export default function HealthcareLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

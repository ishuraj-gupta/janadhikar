import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Legal Aid & Citizen Rights Navigator",
  description: "Understand NALSA Section 12 free legal aid eligibility, helpline 15100, and DLSA services.",
  alternates: { canonical: "/modules/legal-aid" },
};

export default function LegalAidLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Education & Scholarship Assistance",
  description: "NSP, state scholarships, OTR registration, and rejection troubleshooting for Indian students.",
  alternates: { canonical: "/modules/education" },
};

export default function EducationLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

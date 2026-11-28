import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Problem Diagnosis Engine",
  description:
    "Guided citizen troubleshooting workflows for pension delays, PM-KISAN holds, scholarship rejections, DBT/NPCI failures, and ration card issues.",
  alternates: { canonical: "/problems" },
};

export default function ProblemsLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

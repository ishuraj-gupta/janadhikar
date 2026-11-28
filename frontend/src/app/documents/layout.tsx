import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Application & Document Generator",
  description:
    "Generate bilingual (Hindi & English) government applications, grievance letters, and document correction requests with print-ready PDF export.",
  alternates: { canonical: "/documents" },
};

export default function DocumentsLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Explore Government Schemes",
  description:
    "Search verified Central and State welfare schemes across India by state, category, eligibility, and required documents.",
  alternates: { canonical: "/schemes" },
};

export default function SchemesLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

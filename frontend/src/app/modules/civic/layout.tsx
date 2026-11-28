import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Civic Issue & CPGRAMS Grievance Navigator",
  description: "Route municipal water, sanitation, road, and central department grievances to official portals.",
  alternates: { canonical: "/modules/civic" },
};

export default function CivicLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

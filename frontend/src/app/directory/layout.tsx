import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "State & District Directory (All 28 States & 8 UTs)",
  description:
    "Browse official citizen portals, grievance channels, and verified scheme coverage across all 28 Indian States and 8 Union Territories.",
  alternates: { canonical: "/directory" },
};

export default function DirectoryLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

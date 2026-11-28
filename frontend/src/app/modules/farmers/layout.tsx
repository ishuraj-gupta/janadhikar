import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Farmer Assistance & PM-KISAN Navigation",
  description: "Troubleshoot PM-KISAN installments, e-KYC, land seeding, and farmer welfare schemes.",
  alternates: { canonical: "/modules/farmers" },
};

export default function FarmersLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Account Recovery",
  description: "Reset your JanAdhikar account password securely via Email OTP or Mobile SMS OTP.",
  robots: { index: false, follow: false },
};

export default function ForgotPasswordLayout({ children }: { children: React.ReactNode }) {
  return children;
}

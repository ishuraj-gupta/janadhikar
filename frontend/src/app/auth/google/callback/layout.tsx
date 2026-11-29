import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Google Authentication",
  robots: { index: false, follow: false },
};

export default function GoogleCallbackLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

import type { Metadata } from "next";
import { Inter, Noto_Sans_Devanagari } from "next/font/google";
import "./globals.css";
import { AppProvider } from "@/context/AppContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const devanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-devanagari",
  display: "swap",
});

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://janadhikar.org";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "JANADHIKAR — Your Rights. Your Solutions.",
    template: "%s | JANADHIKAR",
  },
  description:
    "Independent AI-powered Indian citizen assistance platform founded by Ishuraj Gupta to discover verified government schemes, diagnose delayed applications, and draft formal applications in English & Hindi.",
  authors: [{ name: "Ishuraj Gupta" }],
  creator: "Ishuraj Gupta",
  publisher: "JanAdhikar",
  openGraph: {
    type: "website",
    locale: "en_IN",
    siteName: "JANADHIKAR",
    title: "JANADHIKAR — Your Rights. Your Solutions.",
    description:
      "Discover government schemes, diagnose payment or application delays, and prepare citizen applications across all 28 Indian States and 8 UTs.",
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "JANADHIKAR — Your Rights. Your Solutions.",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "JANADHIKAR — Your Rights. Your Solutions.",
    description:
      "Independent AI-powered citizen problem-solving platform for India.",
    images: ["/og-image.png"],
  },
  icons: {
    icon: [
      { url: "/icon.svg", type: "image/svg+xml" },
      { url: "/favicon-32x32.png", sizes: "32x32", type: "image/png" },
      { url: "/favicon-48x48.png", sizes: "48x48", type: "image/png" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    apple: [{ url: "/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
    shortcut: ["/favicon.ico"],
  },
  robots: {
    index: true,
    follow: true,
  },
  verification: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION
    ? { google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION }
    : undefined,
  manifest: "/manifest.webmanifest",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const orgJsonLd = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "JanAdhikar",
    url: SITE_URL,
    logo: `${SITE_URL}/icon-512.png`,
    founder: {
      "@type": "Person",
      name: "Ishuraj Gupta",
      jobTitle: "Founder & Creator of JanAdhikar",
    },
    description:
      "Independent AI-powered citizen assistance platform founded by Ishuraj Gupta, helping Indian citizens understand public services, welfare schemes, and official resolution channels.",
  };

  const websiteJsonLd = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "JanAdhikar",
    url: SITE_URL,
    potentialAction: {
      "@type": "SearchAction",
      target: `${SITE_URL}/schemes?q={search_term_string}`,
      "query-input": "required name=search_term_string",
    },
  };

  return (
    <html lang="en" className={`${inter.variable} ${devanagari.variable}`}>
      <body className="font-sans min-h-screen flex flex-col bg-background text-ink antialiased">
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(orgJsonLd) }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(websiteJsonLd) }}
        />
        <AppProvider>
          <a href="#main-content" className="skip-link">
            Skip to main content
          </a>
          <Navbar />
          <main id="main-content" className="flex-1">
            {children}
          </main>
          <Footer />
        </AppProvider>
      </body>
    </html>
  );
}

import type { Metadata } from "next";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const fallbackTitle = slug
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");

  try {
    const res = await fetch(`${API_BASE}/schemes/${encodeURIComponent(slug)}`, {
      next: { revalidate: 3600 },
      signal: AbortSignal.timeout(4000),
    });
    if (res.ok) {
      const data = await res.json();
      return {
        title: data.title_en || fallbackTitle,
        description: data.summary_en || `Eligibility, benefits, required documents, and official application link for ${fallbackTitle}.`,
        alternates: { canonical: `/schemes/${slug}` },
      };
    }
  } catch {
    // Fallback when API is unreachable during build
  }

  return {
    title: fallbackTitle,
    description: `Verified eligibility, benefits, required documents, and official application portal guide for ${fallbackTitle} on JanAdhikar.`,
    alternates: { canonical: `/schemes/${slug}` },
  };
}

export default function SchemeSlugLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

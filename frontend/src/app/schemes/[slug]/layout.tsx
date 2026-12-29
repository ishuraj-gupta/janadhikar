import type { Metadata } from "next";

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

  return {
    title: fallbackTitle,
    description: `Verified eligibility, benefits, required documents, and official application portal guide for ${fallbackTitle} on JanAdhikar.`,
    alternates: { canonical: `/schemes/${slug}` },
  };
}

export default function SchemeSlugLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

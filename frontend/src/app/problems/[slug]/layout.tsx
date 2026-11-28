import type { Metadata } from "next";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const title = slug
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");

  return {
    title: `${title} — Guided Diagnosis`,
    description: `Step-by-step troubleshooting for ${title}: separate citizen-fixable steps from bank/departmental actions and government processing queues.`,
    alternates: { canonical: `/problems/${slug}` },
  };
}

export default function ProblemSlugLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

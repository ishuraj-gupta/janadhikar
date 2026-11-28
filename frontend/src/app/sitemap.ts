import type { MetadataRoute } from "next";

export const dynamic = "force-static";

const STATE_CODES = [
  "AP", "AR", "AS", "BR", "CG", "GA", "GJ", "HR", "HP", "JH", "KA", "KL", "MP", "MH",
  "MN", "ML", "MZ", "NL", "OD", "PB", "RJ", "SK", "TN", "TS", "TR", "UP", "UK", "WB",
  "AN", "CH", "DN", "DL", "JK", "LA", "LD", "PY",
];

const SCHEME_SLUGS = [
  "pm-kisan-samman-nidhi",
  "nsap-old-age-pension-ignoaps",
  "national-scholarship-portal-nsp",
  "ayushman-bharat-pmjay",
  "one-nation-one-ration-card-nfsa",
  "mgnrega-rural-employment",
  "pm-vishwakarma-artisans",
  "eshram-unorganised-workers",
  "pm-matru-vandana-yojana",
  "cpgrams-public-grievance",
  "nalsa-free-legal-aid",
  "up-postmatric-scholarship",
  "mahadbt-maharashtra-scholarships",
  "pm-awas-yojana-gramin",
];

export default function sitemap(): MetadataRoute.Sitemap {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "https://janadhikar.org";
  const now = new Date("2026-11-28T00:00:00Z");

  const publicRoutes = [
    "",
    "/about",
    "/mission",
    "/assistant",
    "/schemes",
    "/problems",
    "/modules/education",
    "/modules/farmers",
    "/modules/healthcare",
    "/modules/employment",
    "/modules/civic",
    "/modules/legal-aid",
    "/documents",
    "/directory",
    "/sources",
    "/faq",
    "/contact",
    "/privacy",
    "/terms",
    "/disclaimer",
    "/accessibility",
  ];

  return [
    ...publicRoutes.map((route) => ({
      url: `${siteUrl}${route}`,
      lastModified: now,
      changeFrequency: "weekly" as const,
      priority: route === "" ? 1.0 : 0.8,
    })),
    ...SCHEME_SLUGS.map((slug) => ({
      url: `${siteUrl}/schemes/${slug}`,
      lastModified: now,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
    ...STATE_CODES.map((code) => ({
      url: `${siteUrl}/directory/${code}`,
      lastModified: now,
      changeFrequency: "monthly" as const,
      priority: 0.6,
    })),
  ];
}

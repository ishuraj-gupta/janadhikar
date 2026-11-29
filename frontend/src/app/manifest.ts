import type { MetadataRoute } from "next";

export const dynamic = "force-static";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "JANADHIKAR — Your Rights. Your Solutions.",
    short_name: "JanAdhikar",
    description:
      "Independent AI-powered citizen assistance platform for India: verified schemes, problem diagnosis, and bilingual document drafting.",
    start_url: "/",
    display: "standalone",
    background_color: "#F8FAFC",
    theme_color: "#166534",
    lang: "en-IN",
    icons: [
      {
        src: "/icon-192.png",
        sizes: "192x192",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icon-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icon.svg",
        sizes: "any",
        type: "image/svg+xml",
      },
    ],
  };
}

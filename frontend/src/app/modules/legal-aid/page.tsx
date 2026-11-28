import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function LegalAidNavigatorPage() {
  return (
    <ServiceModuleView
      titleEn="Legal Aid & Citizen Rights Navigator"
      titleHi="निःशुल्क विधिक सहायता एवं अधिकार मार्गदर्शक"
      subtitleEn="Understand free legal representation eligibility under NALSA Section 12, District Legal Services Authorities (DLSA), and formal administrative representations. Informational only—not formal legal advice."
      subtitleHi="NALSA धारा 12 के तहत निःशुल्क वकील की पात्रता, जिला विधिक सेवा प्राधिकरण (DLSA) और औपचारिक निवेदन प्रक्रिया समझें। (यह केवल सूचनात्मक मार्गदर्शन है, औपचारिक कानूनी सलाह नहीं।)"
      categorySlug="legal-aid"
      samplePrompt="Who is eligible for free legal aid through NALSA?"
      recommendedTemplate="general-rti-or-representation"
      keyTopics={[
        {
          titleEn: "NALSA Section 12 Free Legal Aid",
          titleHi: "NALSA धारा 12 निःशुल्क विधिक सहायता",
          descEn: "Women, children, SC/ST citizens, persons with disabilities, industrial workmen, and low-income citizens qualify for free advocates & court fee exemption.",
          descHi: "महिलाएं, बच्चे, SC/ST, दिव्यांगजन, श्रमिक और कम आय वर्ग के नागरिक निःशुल्क वकील के पात्र हैं।",
        },
        {
          titleEn: "Helpline 15100 & DLSA Desks",
          titleHi: "हेल्पलाइन 15100 व जिला विधिक सेवा प्राधिकरण",
          descEn: "Call NALSA Helpline 15100 or visit your District Court DLSA front office for Lok Adalat & mediation assistance.",
          descHi: "निःशुल्क मार्गदर्शन के लिए 15100 पर कॉल करें या जिला न्यायालय में DLSA कार्यालय जाएं।",
        },
        {
          titleEn: "Important Legal Disclaimer",
          titleHi: "महत्वपूर्ण कानूनी अस्वीकरण",
          descEn: "JanAdhikar provides structured public information and draft templates, NOT professional legal representation or formal legal advice.",
          descHi: "जनअधिकार केवल जन-सूचना और ड्राफ्ट टेम्पलेट प्रदान करता है, पेशेवर कानूनी सलाह नहीं।",
        },
      ]}
      officialPortals={[
        { name: "NALSA Official Portal", url: "https://nalsa.gov.in" },
        { name: "Department of Justice", url: "https://doj.gov.in" },
      ]}
    />
  );
}

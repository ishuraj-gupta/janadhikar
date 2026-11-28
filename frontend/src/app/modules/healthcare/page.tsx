import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function HealthcareNavigationPage() {
  return (
    <ServiceModuleView
      titleEn="Healthcare & Insurance Navigation"
      titleHi="स्वास्थ्य एवं चिकित्सा सहायता मार्गदर्शन"
      subtitleEn="Check Ayushman Bharat PM-JAY eligibility, 70+ Vaya Vandana senior citizen cover, PMMVY maternity benefits, and hospital helpdesk channels."
      subtitleHi="आयुष्मान भारत PM-JAY पात्रता, 70+ वरिष्ठ नागरिक बीमा, PMMVY मातृत्व सहायता और अस्पताल सहायता डेस्क की जानकारी।"
      categorySlug="healthcare"
      samplePrompt="How do I check eligibility and get an Ayushman Bharat PM-JAY card?"
      recommendedTemplate="general-rti-or-representation"
      keyTopics={[
        {
          titleEn: "Ayushman Bharat Rs. 5 Lakh Cover",
          titleHi: "आयुष्मान भारत ₹5 लाख कैशलेस बीमा",
          descEn: "Verify family eligibility or 70+ senior citizen cover at beneficiary.nha.gov.in before visiting an empanelled hospital.",
          descHi: "सूचीबद्ध अस्पताल जाने से पहले beneficiary.nha.gov.in पर पात्रता और ई-केवाईसी जांचें।",
        },
        {
          titleEn: "Ayushman Mitra & Helpline 14555",
          titleHi: "आयुष्मान मित्र और हेल्पलाइन 14555",
          descEn: "Every PM-JAY empanelled hospital has an Ayushman Mitra desk for cashless admission verification and grievance support.",
          descHi: "किसी भी सूचीबद्ध अस्पताल में कैशलेस भर्ती सहायता के लिए आयुष्मान मित्र डेस्क से संपर्क करें।",
        },
        {
          titleEn: "Maternity Support (PMMVY)",
          titleHi: "मातृत्व सहायता (PMMVY 2.0)",
          descEn: "Register via Anganwadi / ASHA workers with your MCP card for phased DBT maternity incentives.",
          descHi: "MCP कार्ड के साथ आंगनवाड़ी या आशा कार्यकर्ता के माध्यम से पंजीकरण करें।",
        },
      ]}
      officialPortals={[
        { name: "PM-JAY Beneficiary Portal", url: "https://beneficiary.nha.gov.in" },
        { name: "PMMVY Official Portal", url: "https://pmmvy.wcd.gov.in" },
      ]}
    />
  );
}

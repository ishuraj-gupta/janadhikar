import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function EmploymentAssistancePage() {
  return (
    <ServiceModuleView
      titleEn="Employment & Worker Assistance"
      titleHi="रोजगार एवं श्रमिक सहायता"
      subtitleEn="Navigate MGNREGA 100-day employment rights and wage delays, e-Shram UAN registration, and PM Vishwakarma artisan support."
      subtitleHi="मनरेगा 100-दिन रोजगार अधिकार व मजदूरी देरी, ई-श्रम UAN पंजीकरण और पीएम विश्वकर्मा कारीगर सहायता।"
      categorySlug="employment"
      samplePrompt="My MGNREGA wages are delayed due to bank ABPS issue"
      recommendedTemplate="dbt-bank-seeding-request"
      keyTopics={[
        {
          titleEn: "MGNREGA Work Demand & Wages",
          titleHi: "मनरेगा कार्य मांग और मजदूरी भुगतान",
          descEn: "Always collect a dated work-demand receipt at the Gram Panchayat and ensure your bank account supports ABPS DBT.",
          descHi: "ग्राम पंचायत से कार्य मांग की दिनांकित पावती लें और बैंक खाते में ABPS सीडिंग सुनिश्चित करें।",
        },
        {
          titleEn: "e-Shram Unorganised Worker UAN",
          titleHi: "ई-श्रम असंगठित श्रमिक UAN कार्ड",
          descEn: "Free registration on eshram.gov.in for construction, gig, agricultural, and domestic workers aged 16–59.",
          descHi: "16-59 वर्ष के असंगठित श्रमिक eshram.gov.in पर निःशुल्क UAN कार्ड प्राप्त कर सकते हैं।",
        },
        {
          titleEn: "PM Vishwakarma Artisan Support",
          titleHi: "पीएम विश्वकर्मा कारीगर सहायता",
          descEn: "18 traditional trades receive training stipends, Rs. 15,000 toolkit e-vouchers, and concessional credit.",
          descHi: "18 पारंपरिक व्यवसायों के कारीगरों को प्रशिक्षण, ₹15,000 टूलकिट और सस्ता ऋण।",
        },
      ]}
      officialPortals={[
        { name: "MGNREGA Portal", url: "https://nrega.nic.in" },
        { name: "e-Shram Portal", url: "https://eshram.gov.in" },
        { name: "PM Vishwakarma", url: "https://pmvishwakarma.gov.in" },
      ]}
    />
  );
}

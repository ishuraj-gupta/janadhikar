import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function CivicIssueNavigatorPage() {
  return (
    <ServiceModuleView
      titleEn="Civic Issue & Grievance Navigator"
      titleHi="नागरिक समस्या एवं जनसुनवाई नेविगेटर"
      subtitleEn="Route municipal water, sanitation, road, streetlight, and central ministry complaints to the exact official portal—CPGRAMS or State Grievance systems."
      subtitleHi="जल, स्वच्छता, सड़क, बिजली और केंद्रीय विभागों की शिकायतें सही आधिकारिक पोर्टल (CPGRAMS / राज्य जनसुनवाई) तक पहुँचाएं।"
      categorySlug="civic-grievance"
      samplePrompt="How do I file a civic or central administrative complaint on CPGRAMS?"
      recommendedTemplate="civic-grievance-letter"
      keyTopics={[
        {
          titleEn: "Local Municipal Issues",
          titleHi: "स्थानीय नगर निगम व पंचायत समस्याएं",
          descEn: "Log water supply, drainage, street light, and waste issues with your Municipal portal or State CM Helpline to obtain a tracking ID.",
          descHi: "पानी, नाली, सड़क व कचरा शिकायत के लिए नगर निकाय या राज्य सीएम हेल्पलाइन से टिकट नंबर लें।",
        },
        {
          titleEn: "Central Grievances (CPGRAMS)",
          titleHi: "केंद्रीय लोक शिकायत (CPGRAMS)",
          descEn: "Use pgportal.gov.in for delays in Central Ministries, Banking, Post Office, Railways, Telecom, and Central PSUs.",
          descHi: "केंद्रीय मंत्रालयों, बैंक, डाक या रेलवे शिकायतों के लिए pgportal.gov.in का उपयोग करें।",
        },
        {
          titleEn: "Escalation & Appeals",
          titleHi: "अपीलीय अधिकारी को एस्केलेशन",
          descEn: "If a grievance is closed without resolving the root issue, use the portal Appeal option with your Registration Number.",
          descHi: "यदि शिकायत बिना समाधान के बंद कर दी जाए तो पंजीकरण संख्या से अपील दर्ज करें।",
        },
      ]}
      officialPortals={[
        { name: "CPGRAMS (pgportal.gov.in)", url: "https://pgportal.gov.in" },
        { name: "National Portal of India", url: "https://www.india.gov.in" },
      ]}
    />
  );
}

import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function FarmerAssistancePage() {
  return (
    <ServiceModuleView
      titleEn="Farmer Assistance & PM-KISAN Navigation"
      titleHi="किसान सहायता एवं पीएम-किसान मार्गदर्शन"
      subtitleEn="Diagnose missing PM-KISAN installments, resolve Land Seeding 'No' or e-KYC issues, and draft formal verification requests for Tehsil/Agriculture offices."
      subtitleHi="PM-KISAN किस्त रुकने, Land Seeding 'No' या e-KYC समस्या की जांच करें और तहसील/कृषि कार्यालय के लिए आवेदन तैयार करें।"
      categorySlug="agriculture"
      samplePrompt="My PM-KISAN installment has not arrived"
      recommendedTemplate="pm-kisan-correction-request"
      keyTopics={[
        {
          titleEn: "3 Mandatory PM-KISAN Checks",
          titleHi: "PM-KISAN की 3 अनिवार्य जांच",
          descEn: "Verify e-KYC, Land Seeding, and Aadhaar Bank Account Seeding all show 'Yes' under Know Your Status on pmkisan.gov.in.",
          descHi: "pmkisan.gov.in पर Know Your Status में e-KYC, Land Seeding और बैंक सीडिंग तीनों 'Yes' होने चाहिए।",
        },
        {
          titleEn: "Land Seeding Verification",
          titleHi: "भूमि सत्यापन (Land Seeding)",
          descEn: "Submit certified Khatauni / RoR copies to your Lekhpal, Patwari, or Block Agriculture Officer if Land Seeding shows 'No'.",
          descHi: "यदि Land Seeding 'No' है तो तहसील या ब्लॉक कृषि कार्यालय में खतौनी जमा करें।",
        },
        {
          titleEn: "Avoid Unnecessary Visits",
          titleHi: "अनावश्यक कार्यालय जाने से बचें",
          descEn: "When all 3 flags are 'Yes' and FTO Processed is 'Yes', payments are in the central DBT release batch.",
          descHi: "तीनों मानदंड 'Yes' होने पर भुगतान सरकारी DBT चक्र में होता है—कार्यालय जाने की आवश्यकता नहीं।",
        },
      ]}
      officialPortals={[
        { name: "PM-KISAN Official Portal", url: "https://pmkisan.gov.in" },
        { name: "Ministry of Agriculture", url: "https://agricoop.nic.in" },
      ]}
    />
  );
}

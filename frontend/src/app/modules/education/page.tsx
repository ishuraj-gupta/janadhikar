import { ServiceModuleView } from "@/components/ServiceModuleView";

export default function EducationAssistancePage() {
  return (
    <ServiceModuleView
      titleEn="Education & Scholarship Assistance"
      titleHi="शिक्षा एवं छात्रवृत्ति सहायता"
      subtitleEn="Discover Central and State scholarships, fix rejected or defective NSP/MahaDBT/UP Scholarship applications, and prepare verification requests."
      subtitleHi="केंद्रीय व राज्य छात्रवृत्ति योजनाएं खोजें, खारिज या लंबित आवेदन सुधारें और सत्यापन प्रार्थना पत्र तैयार करें।"
      categorySlug="education"
      samplePrompt="Why was my scholarship application rejected on NSP?"
      recommendedTemplate="scholarship-reconsideration"
      keyTopics={[
        {
          titleEn: "One Time Registration (OTR) & NSP",
          titleHi: "OTR पंजीकरण और राष्ट्रीय छात्रवृत्ति पोर्टल",
          descEn: "Complete OTR on scholarships.gov.in and ensure your Institute Nodal Officer (INO) forwards the form before deadline.",
          descHi: "scholarships.gov.in पर OTR पूरा करें और संस्थान नोडल अधिकारी से समय पर सत्यापन कराएं।",
        },
        {
          titleEn: "Fixing Defective Documents",
          titleHi: "अधूरे या पुराने दस्तावेज़ों का सुधार",
          descEn: "Ensure your income, caste, and bonafide certificates are valid and match your bank passbook & marksheet details.",
          descHi: "आय, जाति और बोनाफाइड प्रमाण पत्र की वैधता व नाम मिलान सुनिश्चित करें।",
        },
        {
          titleEn: "PFMS / NPCI Bank DBT Readiness",
          titleHi: "PFMS और NPCI बैंक DBT सत्यापन",
          descEn: "Scholarship disbursements require active Aadhaar-seeded NPCI DBT bank accounts without minor withdrawal limits.",
          descHi: "छात्रवृत्ति भुगतान हेतु बैंक खाते में NPCI DBT सक्रिय होना आवश्यक है।",
        },
      ]}
      officialPortals={[
        { name: "National Scholarship Portal (NSP)", url: "https://scholarships.gov.in" },
        { name: "UP Scholarship Portal", url: "https://scholarship.up.gov.in" },
        { name: "Maharashtra MahaDBT", url: "https://mahadbt.maharashtra.gov.in" },
      ]}
    />
  );
}

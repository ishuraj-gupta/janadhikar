export type Lang = "en" | "hi";

export const UI_TEXT = {
  en: {
    brand: "JANADHIKAR",
    tagline: "Your Rights. Your Solutions.",
    independentNotice:
      "Independent Citizen Assistance Platform — Not an Official Government Website",
    skipToContent: "Skip to main content",
    nav: {
      home: "Home",
      assistant: "AI Assistant",
      schemes: "Schemes",
      problems: "Problems",
      documents: "Documents",
      directory: "States & UTs",
      sources: "Sources",
      dashboard: "Dashboard",
      admin: "Admin",
      login: "Sign In",
    },
    hero: {
      badge: "Verified Information · Bilingual AI · All 28 States & 8 UTs",
      title: "Understand your rights, public schemes, and exact solutions.",
      subtitle:
        "JanAdhikar helps Indian citizens diagnose delayed pensions, scholarships, PM-KISAN & DBT issues, discover verified welfare schemes, and prepare formal applications — without visiting the wrong office.",
      searchPlaceholder: "What problem are you facing today?",
      searchCta: "Find Solution",
      askAiCta: "Open AI Assistant",
      browseSchemesCta: "Explore Schemes",
    },
    quickSuggestions: [
      "My pension has not arrived for three months",
      "PM-KISAN installment not credited",
      "Scholarship application rejected on NSP",
      "Bank DBT / NPCI Aadhaar seeding issue",
      "Ration card e-KYC or member update",
    ],
    sections: {
      categoriesTitle: "How can JanAdhikar help you today?",
      categoriesSub: "Choose a citizen assistance module or problem category.",
      schemesTitle: "Popular Verified Government Schemes",
      schemesSub: "Always linked directly to official .gov.in / .nic.in portals with verification dates.",
      howItWorksTitle: "How JanAdhikar Works",
      trustTitle: "Verified Information & Source Transparency",
      directoryTitle: "All 28 States & 8 Union Territories",
      missionTitle: "Built for Every Indian Citizen",
      faqTitle: "Frequently Asked Questions",
    },
    footer: {
      disclaimer:
        "JanAdhikar is an independent social-impact technology initiative. It is NOT affiliated with the Government of India or any State Government, and cannot check live personal application statuses or submit official complaints on your behalf.",
      founderAttribution: "JanAdhikar — Founded and Created by Ishuraj Gupta.",
      copyright: "© 2026 JanAdhikar. All rights reserved.",
    },
  },
  hi: {
    brand: "जनअधिकार",
    tagline: "आपके अधिकार। आपके समाधान।",
    independentNotice:
      "स्वतंत्र नागरिक सहायता मंच — यह कोई आधिकारिक सरकारी वेबसाइट नहीं है",
    skipToContent: "मुख्य सामग्री पर जाएं",
    nav: {
      home: "मुख्य पृष्ठ",
      assistant: "AI सहायक",
      schemes: "योजनाएं",
      problems: "समस्या जांच",
      documents: "दस्तावेज़",
      directory: "राज्य व UT",
      sources: "स्रोत",
      dashboard: "डैशबोर्ड",
      admin: "एडमिन",
      login: "लॉगिन",
    },
    hero: {
      badge: "सत्यापित जानकारी · द्विभाषी AI · सभी 28 राज्य व 8 केंद्र शासित प्रदेश",
      title: "अपने अधिकार, सरकारी योजनाएं और सही समाधान सरलता से समझें।",
      subtitle:
        "जनअधिकार भारतीय नागरिकों को रुकी पेंशन, छात्रवृत्ति, पीएम-किसान, DBT समस्याओं की जांच करने, सत्यापित योजनाएं खोजने और आवेदन पत्र तैयार करने में मदद करता है — बिना गलत कार्यालयों के चक्कर लगाए।",
      searchPlaceholder: "आज आपको क्या समस्या आ रही है?",
      searchCta: "समाधान खोजें",
      askAiCta: "AI सहायक खोलें",
      browseSchemesCta: "योजनाएं देखें",
    },
    quickSuggestions: [
      "मेरी पेंशन तीन महीने से नहीं आई है",
      "PM-KISAN की किस्त खाते में नहीं आई",
      "छात्रवृत्ति आवेदन खारिज हो गया",
      "बैंक DBT / NPCI आधार सीडिंग समस्या",
      "राशन कार्ड e-KYC या नाम जोड़ना",
    ],
    sections: {
      categoriesTitle: "आज जनअधिकार आपकी क्या सहायता कर सकता है?",
      categoriesSub: "अपनी समस्या श्रेणी या सेवा मॉड्यूल चुनें।",
      schemesTitle: "प्रमुख सत्यापित सरकारी योजनाएं",
      schemesSub: "सत्यापन तिथि के साथ सीधे आधिकारिक .gov.in / .nic.in पोर्टल से जुड़ी जानकारी।",
      howItWorksTitle: "जनअधिकार कैसे काम करता है",
      trustTitle: "सत्यापित जानकारी एवं स्रोत पारदर्शिता",
      directoryTitle: "सभी 28 राज्य और 8 केंद्र शासित प्रदेश",
      missionTitle: "हर भारतीय नागरिक के लिए निर्मित",
      faqTitle: "अक्सर पूछे जाने वाले प्रश्न (FAQ)",
    },
    footer: {
      disclaimer:
        "जनअधिकार एक स्वतंत्र सामाजिक-प्रभाव प्रौद्योगिकी पहल है। यह भारत सरकार या किसी राज्य सरकार से संबद्ध नहीं है, और न ही किसी नागरिक के आवेदन की लाइव स्थिति देख सकता है।",
      founderAttribution: "जनअधिकार — संस्थापक एवं निर्माता: ईशुराज गुप्ता।",
      copyright: "© 2026 जनअधिकार। सर्वाधिकार सुरक्षित।",
    },
  },
} as const;

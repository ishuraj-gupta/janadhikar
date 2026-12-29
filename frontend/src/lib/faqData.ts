export const FAQ = [
  {
    q_en: "Is JanAdhikar affiliated with the Government of India or any State Government?",
    q_hi: "क्या जनअधिकार भारत सरकार या किसी राज्य सरकार से जुड़ा है?",
    a_en: "No. JanAdhikar is an independent citizen-assistance platform. We provide verified guidance and direct links to official .gov.in and .nic.in portals. We are not a government department or a grievance authority.",
    a_hi: "नहीं। जनअधिकार एक स्वतंत्र नागरिक सहायता मंच है। हम सत्यापित मार्गदर्शन और आधिकारिक .gov.in तथा .nic.in पोर्टल के सीधे लिंक देते हैं। हम कोई सरकारी विभाग या शिकायत प्राधिकरण नहीं हैं।",
  },
  {
    q_en: "Can JanAdhikar check the live status of my pension, PM-KISAN, or scholarship?",
    q_hi: "क्या जनअधिकार मेरी पेंशन, पीएम-किसान या छात्रवृत्ति की लाइव स्थिति देख सकता है?",
    a_en: "No. Without an authorised government connection, JanAdhikar does not claim to know your personal live status. We point you to the official portal, such as nsap.nic.in, pmkisan.gov.in, or scholarships.gov.in, where you can check it yourself.",
    a_hi: "नहीं। अधिकृत सरकारी कनेक्शन के बिना जनअधिकार आपकी व्यक्तिगत लाइव स्थिति जानने का दावा नहीं करता। हम आपको nsap.nic.in, pmkisan.gov.in या scholarships.gov.in जैसे आधिकारिक पोर्टल तक ले जाते हैं, जहाँ आप स्वयं जाँच कर सकते हैं।",
  },
  {
    q_en: "Why does JanAdhikar block messages that contain an Aadhaar number or an OTP?",
    q_hi: "जनअधिकार आधार नंबर या OTP वाले संदेश क्यों रोकता है?",
    a_en: "Under the Digital Personal Data Protection Act, 2023, JanAdhikar refuses Aadhaar numbers, OTPs, UPI PINs, and bank passwords so they are not stored by accident.",
    a_hi: "डिजिटल व्यक्तिगत डेटा संरक्षण अधिनियम, 2023 के तहत जनअधिकार आधार नंबर, OTP, UPI पिन और बैंक पासवर्ड अस्वीकार करता है, ताकि वे गलती से सहेजे न जाएँ।",
  },
  {
    q_en: "Do I have to pay or register?",
    q_hi: "क्या भुगतान या पंजीकरण ज़रूरी है?",
    a_en: "No payment is required. You can search schemes, diagnose problems, and browse states without an account. The assistant allows 3 free questions, and the document generator allows 1 free sample draft. A free account removes those limits and lets you save a case.",
    a_hi: "कोई शुल्क नहीं है। योजना खोज, समस्या जाँच और राज्य सूची बिना खाते के उपलब्ध हैं। सहायक में 3 निःशुल्क प्रश्न और पत्र जनरेटर में 1 निःशुल्क नमूना मसौदा मिलता है। मुफ़्त खाता ये सीमाएँ हटाता है और केस सहेजने देता है।",
  },
  {
    q_en: "How do I know if the information applies to my state?",
    q_hi: "मुझे कैसे पता चलेगा कि जानकारी मेरे राज्य पर लागू होती है?",
    a_en: "Each scheme and article says whether it is an all-India central rule or a state rule that has been checked against that state's portal. If a state-specific rule has not been verified, the page says so.",
    a_hi: "हर योजना और लेख बताता है कि यह अखिल भारतीय केंद्रीय नियम है या उस राज्य के पोर्टल से जाँचा गया राज्य नियम। यदि राज्य-विशेष नियम सत्यापित नहीं है, तो पृष्ठ यह साफ़ लिखता है।",
  },
  {
    q_en: "How can I report outdated or incorrect information?",
    q_hi: "पुरानी या गलत जानकारी की रिपोर्ट कैसे करें?",
    a_en: "Open Sources and use the form Report outdated or incorrect information. A reviewer checks the official source and updates the record.",
    a_hi: "स्रोत पृष्ठ खोलें और “पुरानी या गलत जानकारी की रिपोर्ट” फ़ॉर्म भरें। समीक्षक आधिकारिक स्रोत जाँचकर रिकॉर्ड अपडेट करता है।",
  },
];

export const FAQ_JSON_LD = FAQ.map((item) => ({ q: item.q_en, a: item.a_en }));

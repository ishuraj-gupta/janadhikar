"use client";

import { useApp } from "@/context/AppContext";
import { tx } from "@/lib/locale";

export function PrivacyBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-5 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-semibold text-secondary">
          {tx(lang, "Privacy policy (aligned with the DPDP Act, 2023)", "गोपनीयता नीति (DPDP अधिनियम, 2023 के अनुरूप)")}
        </h1>
        <p className="text-xs text-muted">
          {tx(lang, "Effective date: 28 November 2026 · Policy version: 2026.1", "प्रभावी तिथि: 28 नवम्बर 2026 · नीति संस्करण: 2026.1")}
        </p>
        <p>
          {tx(
            lang,
            "JanAdhikar treats citizen privacy as basic. The service follows the Digital Personal Data Protection Act, 2023: collect little, use it only for the stated purpose, ask before keeping an account, and let you control what is stored.",
            "जनअधिकार नागरिक की गोपनीयता को बुनियादी मानता है। सेवा डिजिटल व्यक्तिगत डेटा संरक्षण अधिनियम, 2023 का पालन करती है: कम डेटा लें, उसे बताए गए उद्देश्य के लिए ही रखें, खाता बनाने से पहले सहमति लें, और संग्रहीत डेटा पर आपका नियंत्रण रखें।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">
          {tx(lang, "1. What we do not collect", "1. हम क्या नहीं लेते")}
        </h2>
        <p>
          {tx(
            lang,
            "Scheme search, problem diagnosis, guidance, and document templates work without registration. We never ask you to store an Aadhaar number, bank password, OTP, CVV, or UPI PIN, and the form blocks those if they are typed.",
            "योजना खोज, समस्या जाँच, मार्गदर्शन और दस्तावेज़ टेम्पलेट बिना पंजीकरण के चलते हैं। हम आधार नंबर, बैंक पासवर्ड, OTP, CVV या UPI पिन सहेजने को नहीं कहते, और फ़ॉर्म में ये लिखे जाने पर रोक दिए जाते हैं।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">
          {tx(lang, "2. Optional account", "2. वैकल्पिक खाता")}
        </h2>
        <p>
          {tx(
            lang,
            "If you choose to register, we store your name, email, a hashed password, language and state preference, and the cases or drafts you save. Consent is recorded with a version and a time.",
            "यदि आप पंजीकरण चुनते हैं, तो हम आपका नाम, ईमेल, हैश किया पासवर्ड, भाषा और राज्य पसंद, तथा आपके सहेजे केस या मसौदे रखते हैं। सहमति संस्करण और समय के साथ दर्ज होती है।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">
          {tx(lang, "3. Export and erasure", "3. निर्यात और मिटाना")}
        </h2>
        <p>
          {tx(
            lang,
            "A signed-in person can export stored data as JSON or permanently erase the account and related records from the dashboard.",
            "साइन-इन व्यक्ति डैशबोर्ड से संग्रहीत डेटा JSON के रूप में निर्यात कर सकता है, या खाता और संबंधित रिकॉर्ड स्थायी रूप से मिटा सकता है।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">
          {tx(lang, "4. Legal review", "4. विधिक समीक्षा")}
        </h2>
        <p className="text-xs text-muted">
          {tx(
            lang,
            "Anyone running JanAdhikar for the public should take a formal Indian legal review before commercial or high-volume use.",
            "जो कोई जनअधिकार को सार्वजनिक रूप से चलाए, उसे व्यावसायिक या बड़े पैमाने के उपयोग से पहले औपचारिक भारतीय विधिक समीक्षा करानी चाहिए।",
          )}
        </p>
      </div>
    </div>
  );
}

export function TermsBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-semibold text-secondary">{tx(lang, "Terms and conditions", "नियम और शर्तें")}</h1>
        <p>
          {tx(
            lang,
            "By using JanAdhikar you accept that it is an independent information and drafting tool. It is not a government department and it does not file applications for you.",
            "जनअधिकार का उपयोग करके आप स्वीकार करते हैं कि यह एक स्वतंत्र जानकारी और पत्र-मसौदा उपकरण है। यह कोई सरकारी विभाग नहीं है और आपकी ओर से आवेदन दाखिल नहीं करता।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">{tx(lang, "1. Permitted use", "1. अनुमत उपयोग")}</h2>
        <p>
          {tx(
            lang,
            "You may read verified public welfare information, check common service problems, and draft your own letters. Scraping, attempts to override the assistant, and sending someone else's sensitive credentials are not allowed.",
            "आप सत्यापित सार्वजनिक कल्याण जानकारी पढ़ सकते हैं, आम सेवा समस्याओं की जाँच कर सकते हैं, और अपना पत्र तैयार कर सकते हैं। स्क्रैपिंग, सहायक को बाईपास करने की कोशिश, और किसी और के संवेदनशील क्रेडेंशियल भेजना मना है।",
          )}
        </p>
        <h2 className="text-lg font-semibold text-secondary">{tx(lang, "2. Check the official portal", "2. आधिकारिक पोर्टल पर पुष्टि करें")}</h2>
        <p>
          {tx(
            lang,
            "Government circulars and state rules change. Before you submit anything, confirm eligibility, deadlines, and the document list on the linked .gov.in or .nic.in portal.",
            "सरकारी परिपत्र और राज्य नियम बदलते रहते हैं। कुछ भी जमा करने से पहले लिंक किए गए .gov.in या .nic.in पोर्टल पर पात्रता, अंतिम तिथि और दस्तावेज़ सूची की पुष्टि करें।",
          )}
        </p>
      </div>
    </div>
  );
}

export function DisclaimerBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-semibold text-secondary">{tx(lang, "Disclaimer", "अस्वीकरण")}</h1>
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 font-medium">
          {tx(
            lang,
            "JanAdhikar is an independent citizen-assistance platform. It is not an official government website, a government department, or a grievance authority.",
            "जनअधिकार एक स्वतंत्र नागरिक सहायता मंच है। यह कोई आधिकारिक सरकारी वेबसाइट, सरकारी विभाग या शिकायत प्राधिकरण नहीं है।",
          )}
        </div>
        <p>
          <strong>{tx(lang, "No live government connection.", "कोई लाइव सरकारी कनेक्शन नहीं।")}</strong>{" "}
          {tx(
            lang,
            "JanAdhikar cannot open government databases, verify your Aadhaar or bank record, or fetch the live status of an application.",
            "जनअधिकार सरकारी डेटाबेस नहीं खोल सकता, आपका आधार या बैंक रिकॉर्ड सत्यापित नहीं कर सकता, और आवेदन की लाइव स्थिति नहीं ला सकता।",
          )}
        </p>
        <p>
          <strong>{tx(lang, "Not legal or medical advice.", "यह विधिक या चिकित्सकीय सलाह नहीं है।")}</strong>{" "}
          {tx(
            lang,
            "Legal aid, healthcare, and document pages are for information and organisation only. They are not legal representation or medical advice.",
            "विधिक सहायता, स्वास्थ्य और दस्तावेज़ पृष्ठ केवल जानकारी और व्यवस्था के लिए हैं। ये विधिक प्रतिनिधित्व या चिकित्सकीय सलाह नहीं हैं।",
          )}
        </p>
        <p>
          <strong>{tx(lang, "Where a rule applies.", "नियम कहाँ लागू होता है।")}</strong>{" "}
          {tx(
            lang,
            "Central schemes are checked for all-India use. A state rule is labelled only where that state's portal and rule have been written down and checked.",
            "केंद्रीय योजनाएँ अखिल भारतीय उपयोग के लिए जाँची जाती हैं। राज्य नियम तभी लिखा जाता है जब उस राज्य का पोर्टल और नियम दर्ज और जाँचा जा चुका हो।",
          )}
        </p>
      </div>
    </div>
  );
}

export function AccessibilityBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-4 text-sm sm:text-base text-ink leading-relaxed">
        <h1 className="text-3xl font-semibold text-secondary">
          {tx(lang, "Accessibility statement", "सुगम्यता विवरण")}
        </h1>
        <p>
          {tx(
            lang,
            "JanAdhikar is meant for people in cities and villages, including low-cost Android phones, slow networks, and assistive tools.",
            "जनअधिकार शहर और गाँव दोनों के लोगों के लिए है, जिसमें सस्ते एंड्रॉइड फ़ोन, धीमा नेटवर्क और सहायक उपकरण शामिल हैं।",
          )}
        </p>
        <ul className="list-disc pl-5 space-y-2">
          <li>
            <strong>{tx(lang, "Contrast.", "कंट्रास्ट।")}</strong>{" "}
            {tx(
              lang,
              "Text uses a dark charcoal on a light ground, with a one-click high contrast control in the top bar.",
              "पाठ हल्की ज़मीन पर गहरे रंग में है, और ऊपर की पट्टी में एक क्लिक से उच्च कंट्रास्ट खोला जा सकता है।",
            )}
          </li>
          <li>
            <strong>{tx(lang, "Keyboard and screen readers.", "कीबोर्ड और स्क्रीन रीडर।")}</strong>{" "}
            {tx(
              lang,
              "Pages use landmarks, a skip link, and a visible focus ring. The assistant announces new answers.",
              "पृष्ठों में लैंडमार्क, स्किप लिंक और दिखाई देने वाली फ़ोकस रिंग है। सहायक नया उत्तर घोषित करता है।",
            )}
          </li>
          <li>
            <strong>{tx(lang, "Hindi and English type.", "हिंदी और अंग्रेज़ी अक्षर।")}</strong>{" "}
            {tx(
              lang,
              "Latin text uses Inter. Hindi uses Noto Sans Devanagari so matras are not clipped.",
              "लैटिन पाठ Inter में है। हिंदी Noto Sans Devanagari में है, ताकि मात्राएँ कटी न दिखें।",
            )}
          </li>
          <li>
            <strong>{tx(lang, "Motion and bandwidth.", "गति और बैंडविड्थ।")}</strong>{" "}
            {tx(
              lang,
              "The site follows the reduced-motion setting and avoids heavy media.",
              "साइट कम-गति सेटिंग का पालन करती है और भारी मीडिया से बचती है।",
            )}
          </li>
        </ul>
      </div>
    </div>
  );
}

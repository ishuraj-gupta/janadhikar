"use client";

import Link from "next/link";
import { ArrowRight, ExternalLink, Mail, ShieldCheck } from "lucide-react";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { useApp } from "@/context/AppContext";
import { tx } from "@/lib/locale";

export function AboutBody() {
  const { lang } = useApp();

  const steps = [
    {
      step: tx(lang, "1. SELECT", "1. चुनें"),
      desc: tx(
        lang,
        "Search welfare schemes or choose a specific citizen problem such as delayed pension, scholarship rejection, or DBT failure.",
        "कल्याण योजना खोजें, या रुकी पेंशन, छात्रवृत्ति अस्वीकृति, या DBT विफलता जैसी समस्या चुनें।",
      ),
    },
    {
      step: tx(lang, "2. VERIFY", "2. जाँचें"),
      desc: tx(
        lang,
        "Answer guided diagnostic questions to identify possible causes, required documents, and verified official portal steps.",
        "निर्देशित प्रश्नों के उत्तर दें, ताकि संभव कारण, आवश्यक दस्तावेज़ और आधिकारिक पोर्टल के चरण स्पष्ट हों।",
      ),
    },
    {
      step: tx(lang, "3. DRAFT", "3. पत्र बनाएँ"),
      desc: tx(
        lang,
        "Prepare structured application, grievance, or correction letters in English or Hindi with zero fabricated details.",
        "अंग्रेज़ी या हिंदी में आवेदन, शिकायत या सुधार पत्र तैयार करें। कोई काल्पनिक विवरण नहीं जोड़ा जाता।",
      ),
    },
    {
      step: tx(lang, "4. PRINT", "4. प्रिंट करें"),
      desc: tx(
        lang,
        "Edit, download, or print clean letters ready for submission through official government portals or offices.",
        "पत्र संपादित करें, डाउनलोड करें या प्रिंट करें, और आधिकारिक पोर्टल या कार्यालय में स्वयं जमा करें।",
      ),
    },
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <Breadcrumbs items={[{ labelEn: "About JanAdhikar", labelHi: "जनअधिकार के बारे में" }]} />
      <section className="ja-card p-6 sm:p-8 space-y-4">
        <span className="ja-eyebrow">{tx(lang, "About the platform", "मंच के बारे में")}</span>
        <h1 className="ja-page-title">
          {tx(lang, "JanAdhikar — your rights, your solutions", "जनअधिकार — आपके अधिकार, आपके समाधान")}
        </h1>
        <p className="text-ink leading-relaxed">
          {tx(
            lang,
            "JanAdhikar is an independent citizen assistance platform built to make public welfare services across India clearer and easier to navigate. Across 28 States and 8 Union Territories, citizens frequently struggle with scattered portals, technical eligibility rules, rejected or delayed benefit payments, and formal application paperwork.",
            "जनअधिकार एक स्वतंत्र नागरिक सहायता मंच है, जो भारत की सार्वजनिक कल्याण सेवाओं को समझना और उन तक पहुँचना आसान बनाता है। 28 राज्यों और 8 केंद्र शासित प्रदेशों में नागरिक बिखरे पोर्टल, कठिन पात्रता नियमों, रुके या अस्वीकृत भुगतान और औपचारिक आवेदन पत्रों से जूझते हैं।",
          )}
        </p>
        <p className="text-ink leading-relaxed">
          {tx(
            lang,
            "JanAdhikar brings together scheme discovery, guided problem diagnosis, English and Hindi assistance, and editable document drafting, so you can see what may have gone wrong and which official step comes next.",
            "जनअधिकार योजना खोज, समस्या जाँच, हिंदी और अंग्रेज़ी सहायता, और संपादन योग्य पत्र एक जगह लाता है, ताकि आप समझ सकें कि कहाँ अड़चन है और अगला आधिकारिक कदम क्या है।",
          )}
        </p>
        <div className="pt-2 flex flex-wrap gap-3">
          <Link
            href="/schemes"
            className="px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800 transition inline-flex items-center gap-1.5"
          >
            {tx(lang, "Explore schemes", "योजनाएँ देखें")} <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
          <Link
            href="/sources"
            className="px-5 py-2.5 rounded-xl border border-slate-300 text-secondary text-sm font-semibold hover:bg-slate-50 transition"
          >
            {tx(lang, "How we verify", "सत्यापन कैसे होता है")}
          </Link>
        </div>
      </section>

      <section className="bg-secondary text-white rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
        <div className="border-b border-slate-700 pb-4">
          <span className="text-xs font-medium text-emerald-300">{tx(lang, "About the founder", "संस्थापक के बारे में")}</span>
          <h2 className="text-2xl font-semibold text-white mt-1">Ishuraj Gupta</h2>
          <p className="text-sm font-medium text-emerald-300 mt-0.5">
            {tx(lang, "Founder and creator of JanAdhikar", "जनअधिकार के संस्थापक और निर्माता")}
          </p>
        </div>
        <p className="text-slate-200 leading-relaxed text-sm sm:text-base">
          {tx(
            lang,
            "JanAdhikar was founded and created by Ishuraj Gupta to bridge the everyday information gap between citizens and public welfare systems. Seeing how hard it is for ordinary households to read administrative rules or prepare a formal grievance letter, he built JanAdhikar as a clear, bilingual, public platform.",
            "जनअधिकार की स्थापना ईशुराज गुप्ता ने नागरिकों और कल्याण व्यवस्था के बीच रोजमर्रा की जानकारी की खाई को कम करने के लिए की। आम परिवारों के लिए नियम पढ़ना और शिकायत पत्र लिखना कठिन होता है, इसलिए उन्होंने इसे स्पष्ट, द्विभाषी और सार्वजनिक मंच के रूप में बनाया।",
          )}
        </p>
        <blockquote className="bg-slate-900/70 border-l-4 border-emerald-400 rounded-r-xl p-5 space-y-3 text-sm sm:text-base text-slate-200 leading-relaxed">
          <p>
            {tx(
              lang,
              "“JanAdhikar was created with a simple vision: every citizen should be able to understand the welfare services and benefits available to them without struggling through complicated procedures.”",
              "“जनअधिकार एक सरल सोच से बना: हर नागरिक को यह समझ आना चाहिए कि कौन सी कल्याण सेवा और लाभ उसके लिए है, बिना उलझी प्रक्रिया में फँसे।”",
            )}
          </p>
          <p>
            {tx(
              lang,
              "“I believe access to reliable information should not depend on technical knowledge or familiarity with government systems.”",
              "“मेरा मानना है कि भरोसेमंद जानकारी पाने के लिए तकनीकी ज्ञान या सरकारी तंत्र की गहरी जानकारी ज़रूरी नहीं होनी चाहिए।”",
            )}
          </p>
          <p>
            {tx(
              lang,
              "“Through JanAdhikar, my goal is to make welfare information easier to understand, help citizens identify possible problems, and simplify the process of preparing the documents they need.”",
              "“जनअधिकार के जरिए मेरा लक्ष्य है कि कल्याण जानकारी आसान हो, नागरिक संभावित समस्या पहचान सकें, और ज़रूरी दस्तावेज़ तैयार करना सरल हो।”",
            )}
          </p>
          <p>
            {tx(
              lang,
              "“This is an independent initiative built around access, transparency, and the citizen.”",
              "“यह एक स्वतंत्र पहल है, जिसका केंद्र पहुँच, पारदर्शिता और नागरिक है।”",
            )}
          </p>
          <cite className="block not-italic pt-2 text-xs font-semibold text-emerald-300">
            {tx(lang, "— Ishuraj Gupta, Founder and Creator, JanAdhikar", "— ईशुराज गुप्ता, संस्थापक और निर्माता, जनअधिकार")}
          </cite>
        </blockquote>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-2.5">
          <span className="text-xs font-medium text-primary">{tx(lang, "Founder's vision", "संस्थापक की दृष्टि")}</span>
          <h2 className="text-xl font-semibold text-secondary">{tx(lang, "Clarity over complexity", "जटिलता के बजाय स्पष्टता")}</h2>
          <p className="text-sm text-ink leading-relaxed">
            {tx(
              lang,
              "The aim is to make welfare rules easier to read, help people spot common payment or application problems early, and keep public guidance available across India whatever a person's technical background.",
              "लक्ष्य है कि कल्याण नियम पढ़ने में आसान हों, भुगतान या आवेदन की आम समस्या जल्दी दिखे, और भारत भर में सार्वजनिक मार्गदर्शन उपलब्ध रहे, चाहे व्यक्ति की तकनीकी पृष्ठभूमि कोई भी हो।",
            )}
          </p>
        </section>
        <section className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-2.5">
          <span className="text-xs font-medium text-primary">{tx(lang, "Our mission", "हमारा उद्देश्य")}</span>
          <h2 className="text-xl font-semibold text-secondary">
            {tx(lang, "Hindi, English, and privacy first", "हिंदी, अंग्रेज़ी, और गोपनीयता पहले")}
          </h2>
          <p className="text-sm text-ink leading-relaxed">
            {tx(
              lang,
              "JanAdhikar publishes source-cited welfare information in English and Hindi, keeps core search open without an account, and follows the Digital Personal Data Protection Act, 2023.",
              "जनअधिकार अंग्रेज़ी और हिंदी में स्रोत-सहित कल्याण जानकारी देता है, बिना खाते के मुख्य खोज खुली रखता है, और डिजिटल व्यक्तिगत डेटा संरक्षण अधिनियम, 2023 का पालन करता है।",
            )}
          </p>
        </section>
      </div>

      <section className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
        <div>
          <span className="text-xs font-medium text-primary">{tx(lang, "Our approach", "हमारा तरीका")}</span>
          <h2 className="text-2xl font-semibold text-secondary mt-1">
            {tx(lang, "Select, verify, draft, print", "चुनें, जाँचें, पत्र बनाएँ, प्रिंट करें")}
          </h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {steps.map((item) => (
            <div key={item.step} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-1.5">
              <div className="text-xs font-semibold text-primary">{item.step}</div>
              <p className="text-xs text-ink leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-6 space-y-2.5">
          <div className="flex items-center gap-2 text-primary font-semibold text-sm">
            <ShieldCheck className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>{tx(lang, "Our independence", "हमारी स्वतंत्रता")}</span>
          </div>
          <p className="text-sm text-ink leading-relaxed">
            {tx(
              lang,
              "JanAdhikar is an independent public-interest initiative. It is not an official government website or government authority. We do not claim government affiliation, guaranteed benefit approval, or automatic filing. You complete every official application yourself on .gov.in and .nic.in portals.",
              "जनअधिकार एक स्वतंत्र जनहित पहल है। यह कोई आधिकारिक सरकारी वेबसाइट या सरकारी प्राधिकरण नहीं है। हम सरकारी संबद्धता, लाभ की गारंटी, या अपने आप आवेदन दाखिल करने का दावा नहीं करते। हर आधिकारिक आवेदन आप स्वयं .gov.in और .nic.in पोर्टल पर पूरा करते हैं।",
            )}
          </p>
        </section>
        <section className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3">
          <span className="text-xs font-medium text-primary">{tx(lang, "Project links", "परियोजना लिंक")}</span>
          <h2 className="text-lg font-semibold text-secondary">{tx(lang, "Connect and verify", "संपर्क और सत्यापन")}</h2>
          <div className="flex flex-col gap-2.5 text-sm">
            <a
              href="https://github.com/ishuraj-gupta/janadhikar"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-between px-4 py-2.5 rounded-xl border border-slate-200 hover:border-primary hover:bg-slate-50 text-secondary font-medium transition"
            >
              <span>{tx(lang, "GitHub repository", "गिटहब रिपॉज़िटरी")}</span>
              <ExternalLink className="w-4 h-4 text-muted shrink-0" aria-hidden="true" />
            </a>
            <Link
              href="/contact"
              className="inline-flex items-center justify-between px-4 py-2.5 rounded-xl border border-slate-200 hover:border-primary hover:bg-slate-50 text-secondary font-medium transition"
            >
              <span>{tx(lang, "Contact and inquiries", "संपर्क और प्रश्न")}</span>
              <Mail className="w-4 h-4 text-muted shrink-0" aria-hidden="true" />
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}

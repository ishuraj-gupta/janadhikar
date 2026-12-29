"use client";

import Link from "next/link";
import { useApp } from "@/context/AppContext";
import { tx } from "@/lib/locale";

export function MissionBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-5">
        <span className="text-xs font-medium text-primary">{tx(lang, "Our mission", "हमारा उद्देश्य")}</span>
        <h1 className="text-3xl font-semibold text-secondary">
          {tx(lang, "Public information should not need a middleman.", "सार्वजनिक जानकारी के लिए बिचौलिए की ज़रूरत नहीं होनी चाहिए।")}
        </h1>
        <blockquote className="border-l-4 border-primary pl-4 text-lg font-medium text-secondary">
          {tx(
            lang,
            "To make public services, government benefits, essential information, and problem-resolution paths easier to understand for every Indian citizen, wherever they live and whichever language they read.",
            "हर भारतीय नागरिक के लिए सार्वजनिक सेवा, सरकारी लाभ, ज़रूरी जानकारी और समस्या निवारण का रास्ता समझना आसान बनाना, चाहे वह कहीं भी रहे और जिस भाषा में पढ़े।",
          )}
        </blockquote>
        <div className="space-y-3 text-sm sm:text-base text-ink leading-relaxed">
          <p>
            <strong>{tx(lang, "1. No invented answers.", "1. कोई गढ़ी हुई जानकारी नहीं।")}</strong>{" "}
            {tx(
              lang,
              "If a reliable official source is not in the verified knowledge base, JanAdhikar says so instead of guessing eligibility or inventing a procedure.",
              "यदि सत्यापित ज्ञानकोश में भरोसेमंद आधिकारिक स्रोत नहीं है, तो जनअधिकार पात्रता का अनुमान नहीं लगाता और प्रक्रिया गढ़ता नहीं।",
            )}
          </p>
          <p>
            <strong>{tx(lang, "2. Respect for time and money.", "2. समय और पैसे का सम्मान।")}</strong>{" "}
            {tx(
              lang,
              "The diagnosis separates what you can fix yourself, what needs the bank or a department, and what is a normal government queue, and says clearly when an office visit is not required.",
              "जाँच यह अलग करती है कि आप स्वयं क्या ठीक कर सकते हैं, कहाँ बैंक या विभाग चाहिए, और कहाँ सामान्य सरकारी कतार है। जब कार्यालय जाने की ज़रूरत नहीं, यह साफ़ लिखा जाता है।",
            )}
          </p>
          <p>
            <strong>{tx(lang, "3. Privacy by design (DPDP Act, 2023).", "3. गोपनीयता पहले (DPDP अधिनियम, 2023)।")}</strong>{" "}
            {tx(
              lang,
              "We collect as little as possible, never ask for an Aadhaar number, OTP, or banking PIN, and let a signed-in person export or erase optional account data.",
              "हम कम से कम डेटा रखते हैं, आधार नंबर, OTP या बैंक पिन कभी नहीं माँगते, और साइन-इन उपयोगकर्ता अपना वैकल्पिक खाता डेटा निर्यात या मिटा सकता है।",
            )}
          </p>
        </div>
        <div className="pt-2">
          <Link href="/assistant" className="inline-block px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-emerald-800">
            {tx(lang, "Ask a question", "प्रश्न पूछें")}
          </Link>
        </div>
      </div>
    </div>
  );
}

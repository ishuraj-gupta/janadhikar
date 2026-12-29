"use client";

import Link from "next/link";
import { useApp } from "@/context/AppContext";
import { tx } from "@/lib/locale";
import { FAQ } from "@/lib/faqData";

export function FaqBody() {
  const { lang } = useApp();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div>
        <h1 className="text-3xl font-semibold text-secondary">
          {tx(lang, "Help and frequently asked questions", "सहायता और अक्सर पूछे जाने वाले प्रश्न")}
        </h1>
        <p className="text-muted mt-2">
          {tx(lang, "How to use JanAdhikar safely.", "जनअधिकार का सुरक्षित उपयोग।")}
        </p>
      </div>
      <div className="space-y-4">
        {FAQ.map((item) => (
          <div key={item.q_en} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <h2 className="font-semibold text-lg text-secondary">{lang === "hi" ? item.q_hi : item.q_en}</h2>
            <p className="text-sm text-ink mt-2 leading-relaxed">{lang === "hi" ? item.a_hi : item.a_en}</p>
          </div>
        ))}
      </div>
      <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-semibold text-secondary">{tx(lang, "Still need guidance?", "अभी भी मदद चाहिए?")}</h2>
          <p className="text-sm text-muted">{tx(lang, "Ask a question or write to us.", "प्रश्न पूछें या हमें लिखें।")}</p>
        </div>
        <div className="flex gap-3">
          <Link href="/assistant" className="px-4 py-2.5 rounded-xl bg-primary text-white text-sm font-semibold">
            {tx(lang, "Ask a question", "प्रश्न पूछें")}
          </Link>
          <Link href="/contact" className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white text-secondary text-sm font-semibold">
            {tx(lang, "Contact", "संपर्क")}
          </Link>
        </div>
      </div>
    </div>
  );
}

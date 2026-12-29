"use client";

import React from "react";
import Link from "next/link";
import { useApp } from "@/context/AppContext";
import { JanAdhikarLogoMark } from "@/components/JanAdhikarLogo";

export function Footer() {
  const { t, lang } = useApp();

  return (
    <footer className="bg-secondary text-slate-200 mt-16 border-t border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          <div>
            <div className="flex items-center gap-3">
              <JanAdhikarLogoMark size={44} onDark />
              <div>
                <h2 className="text-lg font-semibold text-white leading-tight">{t.brand}</h2>
                <p className="text-emerald-300 text-xs font-normal mt-0.5">{t.tagline}</p>
              </div>
            </div>
            <p className="text-sm text-slate-300 mt-3 leading-relaxed">
              {lang === "hi"
                ? "भारतीय नागरिकों को सरकारी योजनाओं, समस्या समाधान और आधिकारिक शिकायत चैनलों तक पहुँचने में सहायता करने वाला स्वतंत्र मंच।"
                : "An independent digital platform helping Indian citizens understand public services, welfare schemes, and official resolution channels."}
            </p>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white mb-3">
              {lang === "hi" ? "नागरिक सेवाएं" : "Citizen Modules"}
            </h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/assistant" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "AI नागरिक सहायक" : "AI Citizen Assistant"}</Link></li>
              <li><Link href="/schemes" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "सरकारी योजनाएं खोजें" : "Explore Government Schemes"}</Link></li>
              <li><Link href="/problems" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "समस्या निदान इंजन" : "Problem Diagnosis Engine"}</Link></li>
              <li><Link href="/documents" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "आवेदन एवं पत्र जनरेटर" : "Application & Document Generator"}</Link></li>
              <li><Link href="/directory" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "राज्य व जिला निर्देशिका" : "State & District Directory"}</Link></li>
              <li><Link href="/news" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "सरकारी समाचार व सूचनाएं" : "Government News & Notices"}</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white mb-3">
              {lang === "hi" ? "विशेष सहायता क्षेत्र" : "Assistance Pathways"}
            </h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/modules/education" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "शिक्षा सहायता" : "Education Assistance"}</Link></li>
              <li><Link href="/modules/farmers" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "किसान सहायता" : "Farmer Assistance"}</Link></li>
              <li><Link href="/modules/healthcare" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "स्वास्थ्य सहायता" : "Healthcare Navigation"}</Link></li>
              <li><Link href="/modules/employment" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "रोजगार सहायता" : "Employment Assistance"}</Link></li>
              <li><Link href="/modules/civic" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "नागरिक समस्या निवारण" : "Civic Issue Navigator"}</Link></li>
              <li><Link href="/modules/legal-aid" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "विधिक सहायता" : "Legal Aid Navigator"}</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white mb-3">
              {lang === "hi" ? "विश्वसनीयता और नीतियां" : "Trust & Legal"}
            </h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/about" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "जनअधिकार के बारे में" : "About JanAdhikar"}</Link></li>
              <li><Link href="/mission" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "हमारा मिशन" : "Our Mission"}</Link></li>
              <li><Link href="/sources" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "ज्ञान एवं आधिकारिक स्रोत" : "Knowledge & Sources"}</Link></li>
              <li><Link href="/faq" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "सहायता एवं FAQ" : "Help & FAQ"}</Link></li>
              <li><Link href="/contact" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "संपर्क करें" : "Contact"}</Link></li>
              <li><Link href="/privacy" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "गोपनीयता नीति (DPDP 2023)" : "Privacy Policy (DPDP 2023)"}</Link></li>
              <li><Link href="/terms" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "नियम एवं शर्तें" : "Terms & Conditions"}</Link></li>
              <li><Link href="/disclaimer" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "अस्वीकरण" : "Disclaimer"}</Link></li>
              <li><Link href="/accessibility" className="hover:text-emerald-300 transition-colors duration-150">{lang === "hi" ? "सुगम्यता विवरण" : "Accessibility Statement"}</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-slate-800 space-y-3">
          <div className="bg-slate-900/70 border border-slate-700 rounded-lg p-3.5 text-xs text-slate-300 leading-relaxed">
            <strong className="text-emerald-300 font-semibold">Independence Notice: </strong>
            {t.footer.disclaimer}
          </div>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 text-xs text-slate-300">
            <p className="text-slate-200 font-medium">{t.footer.founderAttribution}</p>
            <p>{t.footer.copyright}</p>
          </div>
        </div>
      </div>
    </footer>
  );
}

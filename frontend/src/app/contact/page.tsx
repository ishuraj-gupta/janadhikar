"use client";

import React, { useState } from "react";
import { Mail, Send } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";
import { tx } from "@/lib/locale";

export default function ContactPage() {
  const { lang } = useApp();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    setSubmitting(true);
    try {
      await apiFetch("/contact", {
        method: "POST",
        body: JSON.stringify({ name, email, subject, message }),
      });
      setStatusMsg(
        tx(
          lang,
          "Your message has been received. Thank you for helping improve JanAdhikar.",
          "आपका संदेश मिल गया। जनअधिकार को बेहतर बनाने में मदद के लिए धन्यवाद।",
        ),
      );
      setName("");
      setEmail("");
      setSubject("");
      setMessage("");
    } catch (err: any) {
      setError(err.message || tx(lang, "Unable to send the message.", "संदेश नहीं भेजा जा सका।"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm">
        <div className="flex items-center gap-2 text-primary text-sm font-semibold">
          <Mail className="w-4 h-4" /> {tx(lang, "Contact JanAdhikar", "जनअधिकार से संपर्क")}
        </div>
        <h1 className="text-3xl font-bold text-secondary mt-2">{tx(lang, "Write to us", "हमें लिखें")}</h1>
        <p className="text-sm text-muted mt-2">
          {tx(
            lang,
            "For feedback, partnerships, accessibility requests, or a privacy question. Do not send an Aadhaar number, OTP, or bank credential.",
            "प्रतिक्रिया, साझेदारी, सुगम्यता अनुरोध या गोपनीयता प्रश्न के लिए। आधार नंबर, OTP या बैंक क्रेडेंशियल न भेजें।",
          )}
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="contact-name" className="block text-xs font-semibold text-secondary mb-1">
                {tx(lang, "Full name *", "पूरा नाम *")}
              </label>
              <input
                id="contact-name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="contact-email" className="block text-xs font-semibold text-secondary mb-1">
                {tx(lang, "Email *", "ईमेल *")}
              </label>
              <input
                id="contact-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label htmlFor="contact-subject" className="block text-xs font-semibold text-secondary mb-1">
              {tx(lang, "Subject *", "विषय *")}
            </label>
            <input
              id="contact-subject"
              type="text"
              required
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="contact-msg" className="block text-xs font-semibold text-secondary mb-1">
              {tx(lang, "Message *", "संदेश *")}
            </label>
            <textarea
              id="contact-msg"
              required
              rows={4}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          {statusMsg && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-primary font-medium">
              {statusMsg}
            </div>
          )}
          {error && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 disabled:opacity-50 min-h-[44px]"
          >
            <Send className="w-4 h-4" />
            {submitting ? "Sending..." : "Send Message"}
          </button>
        </form>
      </div>
    </div>
  );
}

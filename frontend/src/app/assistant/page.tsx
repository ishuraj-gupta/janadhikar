"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileText,
  Send,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

interface ChatTurn {
  id: string;
  sender: "citizen" | "assistant";
  content: string;
  meta?: any;
  feedbackSent?: string;
}

function renderFormattedText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={i} className="font-semibold text-secondary">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

function AssistantInner() {
  const { lang, stateCode, setStateCode, accessToken, user } = useApp();
  const searchParams = useSearchParams();
  const initialQ = searchParams.get("q") || "";

  const [states, setStates] = useState<any[]>([]);
  const [input, setInput] = useState(initialQ);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [authRequired, setAuthRequired] = useState(false);
  const [freeRemaining, setFreeRemaining] = useState<number | null>(null);
  const [autoRan, setAutoRan] = useState(false);

  useEffect(() => {
    apiFetch("/states")
      .then((res) => setStates(res.items || []))
      .catch(() => {});
  }, []);

  const sendMessage = async (textToSend: string) => {
    const trimmed = textToSend.trim();
    if (!trimmed || loading) return;
    setError("");
    setLoading(true);
    const userTurn: ChatTurn = { id: `u-${Date.now()}`, sender: "citizen", content: trimmed };
    setTurns((prev) => [...prev, userTurn]);
    setInput("");

    try {
      const data = await apiFetch("/ai/chat", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          query: trimmed,
          conversation_id: conversationId,
          language: lang,
          state_code: stateCode || null,
        }),
      });
      setConversationId(data.conversation_id);
      if (typeof data.free_preview_remaining === "number") {
        setFreeRemaining(data.free_preview_remaining);
      } else {
        setFreeRemaining(null);
      }
      setAuthRequired(false);
      setTurns((prev) => [
        ...prev,
        {
          id: data.message_id || `a-${Date.now()}`,
          sender: "assistant",
          content: data.answer,
          meta: data,
        },
      ]);
    } catch (err: any) {
      if (err?.status === 401) {
        setAuthRequired(true);
        setFreeRemaining(0);
      }
      setError(err.message || "Unable to reach AI Assistant right now.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialQ && !autoRan) {
      setAutoRan(true);
      sendMessage(initialQ);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQ]);

  const sendFeedback = async (messageId: string, rating: "helpful" | "not_helpful") => {
    try {
      await apiFetch("/ai/feedback", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ message_id: messageId, rating }),
      });
      setTurns((prev) =>
        prev.map((t) => (t.id === messageId ? { ...t, feedbackSent: rating } : t))
      );
    } catch {
      // ignore non-critical feedback error
    }
  };

  const starters = [
    "My pension has not arrived for three months",
    "PM-KISAN installment not received",
    "Why was my NSP scholarship rejected?",
    "मेरी बैंक DBT / NPCI सीडिंग फेल हो रही है",
  ];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header & Safety Banner */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-secondary">
              {lang === "hi" ? "जनअधिकार AI नागरिक सहायक" : "JanAdhikar AI Citizen Assistant"}
            </h1>
            <p className="text-sm text-muted mt-1">
              {lang === "hi"
                ? "सत्यापित सरकारी स्रोतों पर आधारित द्विभाषी (हिंदी/अंग्रेजी) समस्या मार्गदर्शन"
                : "Verified source-backed RAG guidance in English & Hindi with jurisdiction detection."}
            </p>
          </div>
          <div className="min-w-[210px]">
            <label htmlFor="ai-state-select" className="block text-xs font-semibold text-muted mb-1">
              {lang === "hi" ? "राज्य / केंद्र शासित प्रदेश:" : "Jurisdiction / State:"}
            </label>
            <select
              id="ai-state-select"
              value={stateCode}
              onChange={(e) => setStateCode(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">All India (National)</option>
              {states.map((s) => (
                <option key={s.code} value={s.code}>
                  {s.name_en} ({s.code})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2.5 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" aria-hidden="true" />
          <span>
            <strong>Privacy Guard:</strong> Never enter your 12-digit Aadhaar number, OTP, UPI PIN, or bank passwords. JanAdhikar automatically blocks sensitive credentials.
          </span>
        </div>
        {!user && (
          <div className="mt-3 bg-emerald-50 border border-emerald-200 rounded-xl p-3 flex flex-wrap items-center justify-between gap-2 text-xs text-emerald-900">
            <span>
              {freeRemaining === null
                ? lang === "hi"
                  ? "मुफ़्त पूर्वावलोकन: बिना खाते के 3 प्रश्न पूछें — असीमित सहायता के लिए मुफ़्त साइन इन करें।"
                  : "Free Preview: Try up to 3 questions without an account — sign in free for unlimited AI assistance."
                : lang === "hi"
                ? `मुफ़्त पूर्वावलोकन: ${freeRemaining} प्रश्न शेष`
                : `Free Preview: ${freeRemaining} question${freeRemaining === 1 ? "" : "s"} remaining`}
            </span>
            <Link href="/login" className="font-semibold text-primary hover:underline">
              {lang === "hi" ? "मुफ़्त साइन इन करें →" : "Sign in free →"}
            </Link>
          </div>
        )}
      </div>

      {/* Conversation Feed */}
      <div
        className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-6 min-h-[380px] space-y-6 shadow-sm"
        aria-live="polite"
      >
        {turns.length === 0 ? (
          <div className="py-10 text-center space-y-4">
            <ShieldCheck className="w-10 h-10 text-primary mx-auto" aria-hidden="true" />
            <h2 className="text-lg font-semibold text-secondary">
              {lang === "hi" ? "अपनी समस्या पूछें" : "Describe your citizen service problem"}
            </h2>
            <p className="text-sm text-muted max-w-lg mx-auto">
              {lang === "hi"
                ? "उदाहरण के लिए नीचे दिए किसी प्रश्न पर क्लिक करें या अपनी समस्या लिखें:"
                : "Click an example below or write your question in ordinary English or Hindi:"}
            </p>
            <div className="flex flex-wrap justify-center gap-2 pt-2">
              {starters.map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => sendMessage(st)}
                  className="px-3.5 py-2 rounded-xl border border-slate-200 hover:border-primary hover:bg-emerald-50/40 text-xs sm:text-sm text-secondary transition"
                >
                  {st}
                </button>
              ))}
            </div>
          </div>
        ) : (
          turns.map((turn) => (
            <div key={turn.id} className={turn.sender === "citizen" ? "flex justify-end" : "space-y-3"}>
              {turn.sender === "citizen" ? (
                <div className="max-w-xl bg-primary text-white rounded-2xl rounded-tr-sm px-4 py-3 text-sm sm:text-base">
                  {turn.content}
                </div>
              ) : (
                <div className="border border-slate-200 bg-slate-50/60 rounded-2xl p-4 sm:p-6 space-y-4">
                  {/* Metadata Badges */}
                  {turn.meta && (
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-primary font-semibold">
                        Jurisdiction: {turn.meta.jurisdiction}
                      </span>
                      {turn.meta.problem_slug && (
                        <span className="px-2.5 py-0.5 rounded-full bg-slate-200 text-secondary font-medium">
                          Category: {turn.meta.problem_slug}
                        </span>
                      )}
                      {turn.meta.abstained && (
                        <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold">
                          Verified Abstention / Guard
                        </span>
                      )}
                    </div>
                  )}

                  {/* Main Answer */}
                  <div className="text-sm sm:text-base text-ink whitespace-pre-line leading-relaxed">
                    {renderFormattedText(turn.content)}
                  </div>

                  {/* Possible Causes (4-way separation) */}
                  {turn.meta?.possible_causes?.length > 0 && (
                    <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-2">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-secondary">
                        Possible Causes (Separated by Action Owner)
                      </h3>
                      <div className="space-y-2">
                        {turn.meta.possible_causes.map((c: any, idx: number) => (
                          <div key={idx} className="text-sm">
                            <span className="font-semibold text-primary">{c.category}: </span>
                            <span className="text-ink">{c.detail}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Next Steps & Required Documents */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {turn.meta?.next_steps?.length > 0 && (
                      <div className="bg-white border border-slate-200 rounded-xl p-4">
                        <h3 className="text-xs font-bold uppercase tracking-wider text-secondary mb-2">
                          Recommended Next Steps
                        </h3>
                        <ul className="space-y-1.5 text-sm text-ink list-disc pl-4">
                          {turn.meta.next_steps.map((s: string, i: number) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {turn.meta?.required_documents?.length > 0 && (
                      <div className="bg-white border border-slate-200 rounded-xl p-4">
                        <h3 className="text-xs font-bold uppercase tracking-wider text-secondary mb-2">
                          Required Documents Checklist
                        </h3>
                        <ul className="space-y-1.5 text-sm text-ink">
                          {turn.meta.required_documents.map((d: string, i: number) => (
                            <li key={i} className="flex items-start gap-2">
                              <CheckCircle2 className="w-4 h-4 text-accent shrink-0 mt-0.5" />
                              <span>{d}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {/* Follow-up Questions */}
                  {turn.meta?.follow_up_questions?.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="text-xs font-semibold text-muted">Helpful follow-up questions:</p>
                      <div className="flex flex-wrap gap-2">
                        {turn.meta.follow_up_questions.map((fq: string, i: number) => (
                          <button
                            key={i}
                            type="button"
                            onClick={() => sendMessage(fq)}
                            className="text-xs px-3 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-primary text-secondary text-left"
                          >
                            {fq}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Citations */}
                  {turn.meta?.citations?.length > 0 && (
                    <div className="border-t border-slate-200 pt-3 space-y-1.5">
                      <p className="text-xs font-bold text-secondary">Verified Official Sources:</p>
                      {turn.meta.citations.map((cit: any, i: number) => (
                        <div key={i} className="text-xs text-muted flex flex-wrap items-center gap-2">
                          <a
                            href={cit.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="font-semibold text-primary hover:underline inline-flex items-center gap-1"
                          >
                            {cit.title} <ExternalLink className="w-3 h-3" />
                          </a>
                          <span>· {cit.publisher}</span>
                          <span className="bg-emerald-50 text-primary px-2 py-0.5 rounded">
                            Verified: {cit.verified_at}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Action Bar: Draft Letter + Feedback */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-200">
                    <div className="flex flex-wrap gap-2">
                      {turn.meta?.suggested_template_slug && (
                        <Link
                          href={`/documents?template=${encodeURIComponent(turn.meta.suggested_template_slug)}`}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
                        >
                          <FileText className="w-3.5 h-3.5" />
                          Draft Application / Grievance Letter
                        </Link>
                      )}
                      {turn.meta?.problem_slug && (
                        <Link
                          href={`/problems/${turn.meta.problem_slug}`}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-secondary text-xs font-semibold hover:bg-slate-50"
                        >
                          Run Interactive Diagnosis
                        </Link>
                      )}
                    </div>

                    <div className="flex items-center gap-2 text-xs text-muted">
                      <span>Was this helpful?</span>
                      <button
                        type="button"
                        onClick={() => sendFeedback(turn.id, "helpful")}
                        className={`p-1.5 rounded border ${
                          turn.feedbackSent === "helpful"
                            ? "bg-emerald-100 border-primary text-primary"
                            : "border-slate-200 hover:bg-white"
                        }`}
                        aria-label="Helpful"
                      >
                        <ThumbsUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => sendFeedback(turn.id, "not_helpful")}
                        className={`p-1.5 rounded border ${
                          turn.feedbackSent === "not_helpful"
                            ? "bg-red-100 border-red-400 text-red-700"
                            : "border-slate-200 hover:bg-white"
                        }`}
                        aria-label="Not helpful"
                      >
                        <ThumbsDown className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {turn.meta?.disclaimer && (
                    <p className="text-[11px] text-slate-500">{turn.meta.disclaimer}</p>
                  )}
                </div>
              )}
            </div>
          ))
        )}

        {loading && (
          <div className="text-sm text-primary font-medium animate-pulse">
            Retrieving verified official sources & diagnosing jurisdiction...
          </div>
        )}
        {error && !authRequired && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">{error}</div>
        )}
        {authRequired && (
          <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 space-y-3">
            <p className="text-sm font-semibold text-secondary">
              {lang === "hi"
                ? "असीमित AI नागरिक सहायता के लिए साइन इन करें"
                : "Sign in to continue with unlimited AI Citizen Assistance"}
            </p>
            <p className="text-xs text-ink">{error}</p>
            <div className="flex flex-wrap gap-2.5">
              <Link
                href="/login"
                className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-semibold hover:bg-emerald-800"
              >
                {lang === "hi" ? "साइन इन करें (Google / ईमेल)" : "Sign In (Google / Email)"}
              </Link>
              <Link
                href="/register"
                className="px-4 py-2 rounded-xl bg-white border border-slate-300 text-secondary text-xs font-semibold hover:bg-slate-50"
              >
                {lang === "hi" ? "मुफ़्त खाता बनाएं" : "Create Free Account"}
              </Link>
            </div>
          </div>
        )}
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="flex flex-col sm:flex-row gap-2.5 bg-white border border-slate-300 rounded-2xl p-2 shadow-sm focus-within:border-primary"
      >
        <label htmlFor="assistant-chat-input" className="sr-only">
          Ask your question
        </label>
        <input
          id="assistant-chat-input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            lang === "hi"
              ? "अपनी समस्या यहां लिखें (हिंदी या अंग्रेजी में)..."
              : "Ask about pension delays, PM-KISAN, scholarships, DBT, ration cards, or grievances..."
          }
          className="flex-1 px-4 py-3 text-sm sm:text-base focus:outline-none bg-transparent"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-6 py-3 rounded-xl bg-primary text-white font-semibold text-sm hover:bg-emerald-800 disabled:opacity-50 inline-flex items-center justify-center gap-2 min-h-[44px]"
        >
          <span>{lang === "hi" ? "भेजें" : "Send"}</span>
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}

export default function AssistantPage() {
  return (
    <Suspense fallback={<div className="max-w-5xl mx-auto p-8 text-muted">Loading AI Assistant...</div>}>
      <AssistantInner />
    </Suspense>
  );
}

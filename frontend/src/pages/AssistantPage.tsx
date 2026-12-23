import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Info,
  Send,
  ShieldCheck,
  User,
} from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  steps?: string[];
  mode?: string;
  sources?: string[];
  module_links?: { label: string; to: string }[];
  follow_ups?: string[];
  uncertainty_note?: string | null;
}

const STARTERS = {
  en: [
    "Groundnut sowing season and soil needs",
    "What is the profit estimate for cotton?",
    "Common diseases in cumin and prevention",
    "Latest Gujarat government schemes for farmers",
    "Today's weather in my district",
  ],
  gu: [
    "મગફળીનો વાવેતર સમય અને જમીન જરૂરિયાત",
    "કપાસમાં ખર્ચ અને નફાનો અંદાજ જણાવો",
    "જીરામાં કયા રોગ આવે છે અને ઉપાય?",
    "ગુજરાતની સરકારી ખેતી યોજનાઓ",
    "આજનું હવામાન કેવું રહેશે?",
  ],
  hi: [
    "मूंगफली की बुवाई का समय और मिट्टी",
    "कपास में खर्च और लाभ का अनुमान क्या है?",
    "जीरे के सामान्य रोग और रोकथाम",
    "गुजरात की सरकारी कृषि योजनाएं",
    "आज का मौसम कैसा रहेगा?",
  ],
};

export const AssistantPage: React.FC = () => {
  const { t, lang, selectedDistrictId } = useApp();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [lastCropSlug, setLastCropSlug] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async (textToSend?: string) => {
    const q = (textToSend ?? input).trim();
    if (!q || loading) return;
    setError(null);
    setInput("");

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      text: q,
    };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await api.post<any>("/assistant/chat", {
        message: q,
        lang,
        district_id: selectedDistrictId,
        last_crop_slug: lastCropSlug,
      });
      const d = res.data;
      if (d.detected_crop_slug) setLastCropSlug(d.detected_crop_slug);

      const botMsg: ChatMessage = {
        id: `a-${Date.now()}`,
        role: "assistant",
        text: d.reply,
        steps: d.steps,
        mode: d.mode,
        sources: d.sources,
        module_links: d.module_links,
        follow_ups: d.follow_up_suggestions,
        uncertainty_note: d.uncertainty_note,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      setError(err.message || t("err_network"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title={t("nav_assistant")}
        subtitle="Ask questions in Gujarati, Hindi, or English — connected directly to live Weather, Economics, Market Prices, Disease Library & Schemes."
        source="VERIFIED_STATIC"
      />

      {/* Safety Notice */}
      <div className="rounded-2xl bg-brand-50 border border-brand-200 px-4 py-3 text-xs sm:text-sm text-brand-900 flex items-start gap-2.5">
        <ShieldCheck className="w-5 h-5 text-brand-700 shrink-0 mt-0.5" />
        <span>
          Grounded answers only: never invents prices, never prescribes unsafe pesticide dosages, and never guarantees crop yield or profit.
        </span>
      </div>

      {/* Chat Container */}
      <div className="card flex flex-col min-h-[480px] max-h-[68vh]">
        <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
          {messages.length === 0 && (
            <div className="py-8 text-center space-y-5">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-700">
                <Bot className="w-8 h-8" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">{t("brand")} — {t("nav_assistant")}</h2>
                <p className="text-sm text-slate-500 mt-1 max-w-md mx-auto">
                  Select a sample question below or type your own farming question.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {STARTERS[lang].map((q) => (
                  <button
                    key={q}
                    onClick={() => sendMessage(q)}
                    className="rounded-xl border border-brand-200 bg-brand-50/70 hover:bg-brand-100 px-3.5 py-2 text-xs sm:text-sm font-semibold text-brand-900 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.role === "assistant" && (
                <div className="h-9 w-9 rounded-xl bg-brand-700 text-white flex items-center justify-center shrink-0">
                  <Bot className="w-5 h-5" />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm space-y-2.5 ${
                  m.role === "user"
                    ? "bg-brand-700 text-white"
                    : "bg-canvas border border-slate-200 text-slate-800"
                }`}
              >
                {m.role === "assistant" && m.steps && m.steps.length > 0 ? (
                  <ol className="list-decimal pl-5 space-y-1.5 leading-relaxed">
                    {m.steps.map((s, i) => <li key={i}>{s}</li>)}
                  </ol>
                ) : (
                  <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
                )}

                {m.uncertainty_note && (
                  <div className="rounded-xl bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-900 flex items-start gap-2">
                    <Info className="w-4 h-4 shrink-0 mt-0.5" />
                    <span>{m.uncertainty_note}</span>
                  </div>
                )}

                {m.sources && m.sources.length > 0 && (
                  <div className="text-[11px] text-slate-500 pt-1 border-t border-slate-200">
                    <strong>Sources:</strong> {m.sources.join(" · ")}
                    {m.mode && (
                      <span className="ml-2 rounded bg-slate-200/80 px-1.5 py-0.5 font-mono text-[10px]">
                        {m.mode}
                      </span>
                    )}
                  </div>
                )}

                {m.module_links && m.module_links.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    {m.module_links.map((lk) => (
                      <Link
                        key={lk.to}
                        to={lk.to}
                        className="inline-flex items-center gap-1 rounded-lg bg-white border border-brand-200 px-2.5 py-1 text-xs font-bold text-brand-800 hover:bg-brand-50"
                      >
                        {lk.label} <ArrowRight className="w-3 h-3" />
                      </Link>
                    ))}
                  </div>
                )}

                {m.follow_ups && m.follow_ups.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {m.follow_ups.map((fq) => (
                      <button
                        key={fq}
                        onClick={() => sendMessage(fq)}
                        className="rounded-full bg-brand-50 border border-brand-200 px-2.5 py-1 text-[11px] font-semibold text-brand-800 hover:bg-brand-100"
                      >
                        + {fq}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {m.role === "user" && (
                <div className="h-9 w-9 rounded-xl bg-slate-200 text-slate-700 flex items-center justify-center shrink-0">
                  <User className="w-5 h-5" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-slate-500 pl-12">
              <span className="animate-pulse">● ● ●</span> {t("loading")}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {error && (
          <div className="mx-4 mb-2 rounded-xl bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700">
            {error}
          </div>
        )}

        {/* Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="border-t border-slate-200 p-3 flex gap-2"
        >
          <input
            className="input-field flex-1"
            placeholder={
              lang === "gu"
                ? "તમારો ખેતી પ્રશ્ન લખો (દા.ત. મગફળીનો ભાવ)..."
                : lang === "hi"
                ? "अपना खेती प्रश्न लिखें (जैसे मूंगफली का भाव)..."
                : "Ask about crops, weather, prices, profit, diseases, or schemes..."
            }
            value={input}
            onChange={(e) => setInput(e.target.value)}
            maxLength={800}
          />
          <button type="submit" disabled={loading || !input.trim()} className="btn-primary px-5">
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
};


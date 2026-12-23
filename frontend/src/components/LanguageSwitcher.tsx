import React from "react";
import { useApp } from "../contexts/AppContext";
import type { Lang } from "../types";

const LANG_OPTS: { code: Lang; label: string }[] = [
  { code: "en", label: "EN" },
  { code: "gu", label: "ગુજરાતી" },
  { code: "hi", label: "हिंदी" },
];

export const LanguageSwitcher: React.FC<{ variant?: "light" | "dark" }> = ({ variant = "light" }) => {
  const { lang, setLang } = useApp();
  const wrapperCls =
    variant === "dark"
      ? "inline-flex rounded-xl border border-white/25 bg-white/10 p-0.5"
      : "inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5";

  return (
    <div className={wrapperCls} role="group" aria-label="Language switcher">
      {LANG_OPTS.map((opt) => (
        <button
          key={opt.code}
          type="button"
          onClick={() => setLang(opt.code)}
          className={`rounded-lg px-2.5 py-1.5 text-xs font-bold transition-colors min-h-[32px] ${
            lang === opt.code
              ? variant === "dark"
                ? "bg-white text-brand-800 shadow-sm"
                : "bg-brand-700 text-white shadow-sm"
              : variant === "dark"
              ? "text-emerald-50 hover:bg-white/15"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
};


import React from "react";
import { CheckCircle2, CloudOff, Database, Info, Radio, Sparkles } from "lucide-react";
import { useApp } from "../contexts/AppContext";
import type { DataSourceType } from "../types";

interface Props {
  source?: DataSourceType;
  asOf?: string;
  modelVersion?: string | null;
  compact?: boolean;
}

export const DataProvenanceBadge: React.FC<Props> = ({ source, asOf, modelVersion, compact }) => {
  const { t } = useApp();
  if (!source) return null;

  const map: Record<DataSourceType, { label: string; cls: string; icon: React.ReactNode }> = {
    LIVE_API: {
      label: t("live_badge"),
      cls: "bg-emerald-50 text-emerald-800 border-emerald-200",
      icon: <Radio className="w-3.5 h-3.5" />,
    },
    CACHED_LIVE: {
      label: t("cached_badge"),
      cls: "bg-teal-50 text-teal-800 border-teal-200",
      icon: <Database className="w-3.5 h-3.5" />,
    },
    VERIFIED_STATIC: {
      label: t("static_badge"),
      cls: "bg-brand-50 text-brand-800 border-brand-200",
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
    },
    DEMO_SNAPSHOT: {
      label: t("demo_badge"),
      cls: "bg-amber-50 text-amber-900 border-amber-300",
      icon: <CloudOff className="w-3.5 h-3.5" />,
    },
    MODEL_ESTIMATE: {
      label: t("model_badge"),
      cls: "bg-indigo-50 text-indigo-800 border-indigo-200",
      icon: <Sparkles className="w-3.5 h-3.5" />,
    },
    USER_INPUT: {
      label: t("user_badge"),
      cls: "bg-slate-100 text-slate-700 border-slate-300",
      icon: <Info className="w-3.5 h-3.5" />,
    },
  };

  const cfg = map[source];
  const dateLabel = asOf ? asOf.slice(0, 10) : null;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold ${cfg.cls}`}
      title={modelVersion ? `Model: ${modelVersion}` : undefined}
    >
      {cfg.icon}
      <span>{cfg.label}</span>
      {!compact && modelVersion && <span className="opacity-75">· {modelVersion}</span>}
      {!compact && dateLabel && <span className="opacity-70">· {dateLabel}</span>}
    </span>
  );
};


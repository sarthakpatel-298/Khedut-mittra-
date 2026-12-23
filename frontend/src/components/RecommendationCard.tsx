import React from "react";
import { AlertCircle, CheckCircle2 } from "lucide-react";
import { formatINR } from "../lib/i18n";

interface RecommendationCardProps {
  rank: number;
  name: string;
  suitabilityScore: number;
  durationDays: string;
  waterTier: string;
  sowingWindow: string;
  costLow: number;
  costHigh: number;
  revenueLow: number;
  revenueHigh: number;
  profitLow: number;
  profitHigh: number;
  advisory: string;
  reasons: string[];
  warnings: string[];
  labels: {
    cost: string;
    revenue: string;
    profit: string;
    duration: string;
    water: string;
    sowing: string;
    reasons: string;
    warnings: string;
  };
}

export const RecommendationCard: React.FC<RecommendationCardProps> = ({
  rank,
  name,
  suitabilityScore,
  durationDays,
  waterTier,
  sowingWindow,
  costLow,
  costHigh,
  revenueLow,
  revenueHigh,
  profitLow,
  profitHigh,
  advisory,
  reasons,
  warnings,
  labels,
}) => (
  <article
    className={`card p-5 border-2 transition-shadow hover:shadow-elevated ${
      rank === 1 ? "border-brand-600" : "border-transparent"
    }`}
  >
    <div className="flex items-start justify-between gap-3">
      <div>
        <div className="flex items-center gap-2 flex-wrap">
          {rank === 1 && (
            <span className="rounded-full bg-brand-700 text-white px-2.5 py-0.5 text-xs font-bold">
              #1 Top Match
            </span>
          )}
          <h3 className="text-xl font-bold text-slate-900">{name}</h3>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          {labels.duration}: {durationDays} days · {labels.water}: {waterTier} · {labels.sowing}: {sowingWindow}
        </p>
      </div>
      <div className="text-right shrink-0">
        <div className="text-2xl font-extrabold text-brand-700">{suitabilityScore}</div>
        <div className="text-[11px] font-semibold text-slate-500">Suitability / 100</div>
      </div>
    </div>

    <div className="mt-3 h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
      <div
        className={`h-full rounded-full ${
          suitabilityScore >= 70
            ? "bg-brand-600"
            : suitabilityScore >= 48
            ? "bg-amber-500"
            : "bg-red-500"
        }`}
        style={{ width: `${Math.min(100, suitabilityScore)}%` }}
      />
    </div>

    <div className="mt-4 grid grid-cols-3 gap-2 text-center">
      <div className="rounded-xl bg-canvas p-2.5">
        <div className="text-[11px] text-slate-500 font-medium">{labels.cost}</div>
        <div className="text-xs sm:text-sm font-bold text-slate-900 mt-0.5">
          {formatINR(costLow)}–{formatINR(costHigh)}
        </div>
      </div>
      <div className="rounded-xl bg-canvas p-2.5">
        <div className="text-[11px] text-slate-500 font-medium">{labels.revenue}</div>
        <div className="text-xs sm:text-sm font-bold text-slate-900 mt-0.5">
          {formatINR(revenueLow)}–{formatINR(revenueHigh)}
        </div>
      </div>
      <div className="rounded-xl bg-brand-50 p-2.5">
        <div className="text-[11px] text-brand-700 font-medium">{labels.profit}</div>
        <div className="text-xs sm:text-sm font-bold text-brand-800 mt-0.5">
          {formatINR(profitLow)}–{formatINR(profitHigh)}
        </div>
      </div>
    </div>

    <p className="mt-3 text-sm text-slate-600">{advisory}</p>

    <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
      {reasons.length > 0 && (
        <div>
          <div className="font-bold text-brand-800 mb-1">{labels.reasons}</div>
          <ul className="space-y-1 text-slate-700">
            {reasons.map((r, i) => (
              <li key={i} className="flex items-start gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-brand-600 shrink-0 mt-0.5" />
                <span>{r}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {warnings.length > 0 && (
        <div>
          <div className="font-bold text-amber-800 mb-1">{labels.warnings}</div>
          <ul className="space-y-1 text-slate-700">
            {warnings.map((w, i) => (
              <li key={i} className="flex items-start gap-1.5">
                <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                <span>{w}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  </article>
);


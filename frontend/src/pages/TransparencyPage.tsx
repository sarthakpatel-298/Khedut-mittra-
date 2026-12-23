import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Database, ShieldCheck } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { api } from "../lib/api";

export const TransparencyPage: React.FC = () => {
  const [status, setStatus] = useState<any>(null);

  useEffect(() => {
    api.get<any>("/meta/data-status").then((r) => setStatus(r.data)).catch(() => {});
  }, []);

  const cropMeta = status?.ml_models?.crop_recommender;
  const priceMeta = status?.ml_models?.price_forecaster;
  const visionMeta = status?.ml_models?.disease_classifier;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Data Sources & Model Transparency"
        subtitle="Audit view for farmers and LJ Innovation Village 2027 judges — exact data provenance, model versions, and honest validation metrics."
        source="VERIFIED_STATIC"
      />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Database className="w-5 h-5 text-brand-700" /> Mandi Prices
          </div>
          <div className="text-sm text-slate-600">
            Agmarknet key configured:{" "}
            <strong>{status?.agmarknet_key_configured ? "Yes (Live)" : "No (Serving Demo Snapshot)"}</strong>
          </div>
          <div className="text-xs text-slate-500">Latest date in DB: {status?.latest_price_date || "—"}</div>
          {(status?.mandi_price_sources || []).map((s: any) => (
            <div key={s.source} className="text-xs font-semibold text-slate-700">
              {s.source}: {s.count.toLocaleString()} rows
            </div>
          ))}
        </div>

        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <ShieldCheck className="w-5 h-5 text-emerald-700" /> Weather & Alerts
          </div>
          <div className="text-sm text-slate-600">
            Provider: <strong>Open-Meteo API</strong> (free, no key required, cached 6h in DB).
          </div>
          <div className="text-xs text-slate-500">Automatic offline fallback is clearly badged as Demo Data.</div>
        </div>

        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Cpu className="w-5 h-5 text-indigo-700" /> Disease Vision Adapter
          </div>
          <div className="text-sm text-slate-600">
            Status: <strong>{visionMeta?.weights_loaded ? "ONNX Model Loaded" : "Preview Mode (No Weights)"}</strong>
          </div>
          <div className="text-xs text-slate-500">
            Version: <code>{visionMeta?.version || "—"}</code>. Never produces fake confidence scores.
          </div>
        </div>
      </div>

      {/* Crop Recommender Model Card */}
      {cropMeta && (
        <section className="card p-5 space-y-3">
          <h2 className="text-lg font-bold text-slate-900">
            1. Smart Crop Recommender — <code>{cropMeta.model_version}</code>
          </h2>
          <p className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-xl p-3">
            {cropMeta.limitations}
          </p>
          {cropMeta.candidate_comparison && (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-xs uppercase text-slate-500 border-b">
                  <tr>
                    <th className="py-2 text-left">Algorithm</th>
                    <th className="py-2 text-right">Accuracy</th>
                    <th className="py-2 text-right">Macro-F1</th>
                    <th className="py-2 text-right">Top-3 Hit Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {Object.entries(cropMeta.candidate_comparison).map(([alg, m]: [string, any]) => (
                    <tr key={alg} className={alg === cropMeta.selected_algorithm ? "bg-brand-50 font-semibold" : ""}>
                      <td className="py-2 flex items-center gap-1.5">
                        {alg === cropMeta.selected_algorithm && <CheckCircle2 className="w-4 h-4 text-brand-700" />}
                        {alg}
                      </td>
                      <td className="py-2 text-right">{(m.accuracy * 100).toFixed(1)}%</td>
                      <td className="py-2 text-right">{m.macro_f1.toFixed(4)}</td>
                      <td className="py-2 text-right">{(m.top3_hit_rate * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Price Forecaster Model Card */}
      {priceMeta?.metrics_by_horizon && (
        <section className="card p-5 space-y-3">
          <h2 className="text-lg font-bold text-slate-900">
            2. Market Price Forecaster — <code>{priceMeta.model_version}</code>
          </h2>
          <p className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-xl p-3">
            {priceMeta.limitations}
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-xs uppercase text-slate-500 border-b">
                <tr>
                  <th className="py-2 text-left">Horizon</th>
                  <th className="py-2 text-left">Selected Model</th>
                  <th className="py-2 text-right">MAE (₹/qtl)</th>
                  <th className="py-2 text-right">sMAPE</th>
                  <th className="py-2 text-right">Naive Baseline MAE</th>
                  <th className="py-2 text-center">Beats Naive?</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {Object.entries(priceMeta.metrics_by_horizon).map(([h, info]: [string, any]) => {
                  const sel = info.comparison[info.selected];
                  const naive = info.comparison.baseline_naive;
                  return (
                    <tr key={h}>
                      <td className="py-2 font-bold">{h}</td>
                      <td className="py-2 font-mono text-xs">{info.selected}</td>
                      <td className="py-2 text-right">₹{sel.mae_inr}</td>
                      <td className="py-2 text-right">{sel.smape_pct}%</td>
                      <td className="py-2 text-right text-slate-500">₹{naive.mae_inr}</td>
                      <td className="py-2 text-center font-semibold">{info.beats_naive ? "Yes" : "No"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
};


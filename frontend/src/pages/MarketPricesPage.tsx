import React, { useEffect, useState } from "react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowDownRight, ArrowUpRight, RefreshCw, Scale } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { ChartCard } from "../components/ChartCard";
import { DataProvenanceBadge } from "../components/DataProvenanceBadge";
import { InputField, SelectField } from "../components/InputField";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import { formatINR } from "../lib/i18n";
import type { MandiItem, ResponseMeta } from "../types";

export const MarketPricesPage: React.FC = () => {
  const { t, lang, crops, districts, selectedDistrictId, priceUnit, setPriceUnit } = useApp();
  const [cropSlug, setCropSlug] = useState("groundnut");
  const [filterDistrictId, setFilterDistrictId] = useState<string>(String(selectedDistrictId || ""));
  const [mandis, setMandis] = useState<MandiItem[]>([]);
  const [mandiId, setMandiId] = useState<number | "">("");
  const [days, setDays] = useState(90);
  const [priceData, setPriceData] = useState<any>(null);
  const [priceMeta, setPriceMeta] = useState<ResponseMeta | null>(null);
  const [forecastData, setForecastData] = useState<any>(null);
  const [forecastMeta, setForecastMeta] = useState<ResponseMeta | null>(null);
  const [compareRows, setCompareRows] = useState<any[]>([]);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);

  // Sell-Now vs Wait state
  const [swQty, setSwQty] = useState("30");
  const [swHorizon, setSwHorizon] = useState("14");
  const [swStorage, setSwStorage] = useState("14");
  const [swResult, setSwResult] = useState<any>(null);
  const [swLoading, setSwLoading] = useState(false);

  useEffect(() => {
    const q = `/market/mandis?lang=${lang}${filterDistrictId ? `&district_id=${filterDistrictId}` : ""}`;
    api.get<MandiItem[]>(q).then((res) => {
      setMandis(res.data);
      if (res.data.length) {
        const keep = res.data.find((m) => m.id === mandiId);
        setMandiId(keep ? keep.id : res.data[0].id);
      } else {
        setMandiId("");
      }
    });
  }, [lang, filterDistrictId]);

  useEffect(() => {
    const q = `/market/prices?crop_slug=${cropSlug}&days=${days}&price_unit=${priceUnit}&lang=${lang}${
      mandiId ? `&mandi_id=${mandiId}` : ""
    }`;
    api.get<any>(q).then((res) => {
      setPriceData(res.data);
      setPriceMeta(res.meta);
    });
    api
      .get<any>(
        `/market/forecasts?crop_slug=${cropSlug}&price_unit=${priceUnit}&lang=${lang}${
          mandiId ? `&mandi_id=${mandiId}` : ""
        }`
      )
      .then((res) => {
        setForecastData(res.data);
        setForecastMeta(res.meta);
      });
    api
      .get<any>(`/market/compare-latest?crop_slug=${cropSlug}&price_unit=${priceUnit}&lang=${lang}`)
      .then((res) => setCompareRows(res.data.mandis || []));
  }, [cropSlug, mandiId, days, priceUnit, lang]);

  const runSellVsWait = async () => {
    setSwLoading(true);
    try {
      const res = await api.post<any>("/market/sell-vs-wait", {
        crop_slug: cropSlug,
        mandi_id: mandiId || undefined,
        quantity_value: Number(swQty),
        quantity_unit: "quintal",
        storage_cost_per_qtl_month_inr: Number(swStorage),
        horizon_days: Number(swHorizon),
        lang,
      });
      setSwResult(res.data);
    } catch {
      setSwResult(null);
    } finally {
      setSwLoading(false);
    }
  };

  useEffect(() => {
    if (mandiId) runSellVsWait();
  }, [cropSlug, mandiId, swHorizon]);

  const handleSync = async () => {
    setSyncMsg("Checking data.gov.in Agmarknet API...");
    try {
      const res = await api.post<any>("/market/sync-live");
      setSyncMsg(res.data.reason || `Synced ${res.data.records_upserted || 0} live records.`);
    } catch (e: any) {
      setSyncMsg(e.message || "Sync failed.");
    }
  };

  const kpis = priceData?.kpis;
  const unitLabel = priceUnit === "man_20kg" ? t("unit_man") : t("unit_qtl");

  // Build combined historical tail + forecast projection series
  const combinedSeries = [
    ...(priceData?.series || []).slice(-25).map((s: any) => ({
      date: s.date.slice(5),
      actual_modal: s.modal_price,
      pred_mid: null as number | null,
      pred_band: null as [number, number] | null,
    })),
    ...(forecastData?.forecasts || []).map((f: any) => ({
      date: `${f.target_date.slice(5)} (+${f.horizon_days}d)`,
      actual_modal: null as number | null,
      pred_mid: f.predicted_modal,
      pred_band: [f.lower_bound, f.upper_bound] as [number, number],
    })),
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_market")}
        subtitle="Min/max/modal historical mandi rates, market arrivals, validated forecast ranges & sell-now vs wait analysis."
        source={priceMeta?.data_source}
        asOf={priceMeta?.as_of}
        right={
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPriceUnit(priceUnit === "man_20kg" ? "quintal" : "man_20kg")}
              className="btn-secondary text-xs"
            >
              {unitLabel}
            </button>
            <button onClick={handleSync} className="btn-secondary text-xs">
              <RefreshCw className="w-4 h-4" /> Sync Live
            </button>
          </div>
        }
      />

      {/* Explicit Data Type Legend */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="font-bold text-slate-600">Legend:</span>
        <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 font-semibold text-emerald-800">Actual / Live API</span>
        <span className="rounded-full bg-slate-100 border border-slate-300 px-2.5 py-0.5 font-semibold text-slate-700">Historical Observed</span>
        <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 font-semibold text-indigo-800">Predicted Range (Not Guaranteed)</span>
        <span className="rounded-full bg-amber-50 border border-amber-300 px-2.5 py-0.5 font-semibold text-amber-900">Demonstration Data Snapshot</span>
      </div>

      {syncMsg && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 px-4 py-2.5 text-sm text-amber-900">
          {syncMsg}
        </div>
      )}

      {/* Filters: Crop + District + Mandi + Window */}
      <div className="card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <SelectField
          label={t("crop")}
          value={cropSlug}
          onChange={(e) => setCropSlug(e.target.value)}
          options={crops.map((c) => ({ value: c.slug, label: c.name }))}
        />
        <SelectField
          label={t("district")}
          value={filterDistrictId}
          onChange={(e) => setFilterDistrictId(e.target.value)}
          options={[
            { value: "", label: "All Saurashtra Districts" },
            ...districts.map((d) => ({ value: String(d.id), label: d.name })),
          ]}
        />
        <SelectField
          label={t("mandi")}
          value={mandiId}
          onChange={(e) => setMandiId(Number(e.target.value))}
          options={mandis.map((m) => ({ value: m.id, label: `${m.name}` }))}
        />
        <SelectField
          label="History Window"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          options={[
            { value: 30, label: "Last 30 days" },
            { value: 90, label: "Last 90 days" },
            { value: 180, label: "Last 6 months" },
            { value: 365, label: "Last 1 year" },
          ]}
        />
      </div>

      {/* KPI Row */}
      {kpis && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="card p-4">
            <div className="text-xs font-semibold text-slate-500">Latest Modal ({unitLabel})</div>
            <div className="text-2xl font-extrabold text-brand-700 mt-1">{formatINR(kpis.latest_modal)}</div>
            <div className="text-xs text-slate-500 mt-0.5">{kpis.latest_date}</div>
          </div>
          <div className="card p-4">
            <div className="text-xs font-semibold text-slate-500">7-Day Change</div>
            <div className={`text-2xl font-extrabold mt-1 flex items-center gap-1 ${kpis.change_7d_pct >= 0 ? "text-emerald-700" : "text-red-600"}`}>
              {kpis.change_7d_pct >= 0 ? <ArrowUpRight className="w-5 h-5" /> : <ArrowDownRight className="w-5 h-5" />}
              {kpis.change_7d_pct}%
            </div>
            <div className="text-xs text-slate-500 mt-0.5">30d: {kpis.change_30d_pct}%</div>
          </div>
          <div className="card p-4">
            <div className="text-xs font-semibold text-slate-500">Period Range</div>
            <div className="text-lg font-bold text-slate-900 mt-1">
              {formatINR(kpis.period_min)} – {formatINR(kpis.period_max)}
            </div>
            <div className="text-xs text-slate-500 mt-0.5">Avg: {formatINR(kpis.period_avg)}</div>
          </div>
          <div className="card p-4">
            <div className="text-xs font-semibold text-slate-500">MSP Benchmark</div>
            <div className="text-2xl font-extrabold text-slate-900 mt-1">
              {kpis.msp_value ? formatINR(kpis.msp_value) : "No MSP"}
            </div>
            <div className="text-xs text-slate-500 mt-0.5">
              {kpis.above_msp_pct !== null ? `${kpis.above_msp_pct >= 0 ? "+" : ""}${kpis.above_msp_pct}% vs MSP` : "Market-determined"}
            </div>
          </div>
        </div>
      )}

      {/* Historical Min / Max / Modal Chart + Arrivals Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2">
          <ChartCard
            title={`Historical Min / Max / Modal Prices (${unitLabel})`}
            subtitle={priceMeta?.note || undefined}
            source={priceMeta?.data_source}
            heightClass="h-[310px]"
          >
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={priceData?.series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={25} />
                <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
                <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                <Legend />
                {kpis?.msp_value && (
                  <ReferenceLine
                    y={kpis.msp_value}
                    stroke="#C97A2B"
                    strokeDasharray="6 4"
                    label={{ value: "MSP", fill: "#C97A2B", fontSize: 11, position: "insideTopRight" }}
                  />
                )}
                <Line type="monotone" dataKey="max_price" stroke="#0284C7" strokeWidth={1.5} dot={false} name="Max" />
                <Line type="monotone" dataKey="modal_price" stroke="#1B5E20" strokeWidth={2.5} dot={false} name="Modal" />
                <Line type="monotone" dataKey="min_price" stroke="#94A3B8" strokeWidth={1.5} dot={false} name="Min" />
              </ComposedChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>

        <ChartCard
          title="Market Arrivals (Tonnes)"
          subtitle="Reported daily arrival volume where available"
          source={priceMeta?.data_source}
          heightClass="h-[310px]"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={(priceData?.series || []).slice(-30)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={16} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="arrivals_tonnes" fill="#8D6E63" radius={[4, 4, 0, 0]} name="Tonnes" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Forecast Projection Chart + Horizon Cards */}
      {forecastData && (
        <section className="card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Predicted Price Range (7 / 14 / 30 Days)</h2>
              <p className="text-xs text-slate-500">Statistical estimates with p10–p90 residual bands — NOT guaranteed prices.</p>
            </div>
            <DataProvenanceBadge source={forecastMeta?.data_source} modelVersion={forecastMeta?.model_version} />
          </div>

          {forecastData.forecasts?.length > 0 ? (
            <>
              <div className="h-[240px]">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={combinedSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={12} />
                    <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
                    <Tooltip formatter={(val: any) => (Array.isArray(val) ? `${formatINR(val[0])}–${formatINR(val[1])}` : formatINR(Number(val)))} />
                    <Legend />
                    <Line type="monotone" dataKey="actual_modal" stroke="#1B5E20" strokeWidth={2.5} name="Historical Modal" dot={false} />
                    <Area type="monotone" dataKey="pred_band" fill="#6366F1" fillOpacity={0.18} stroke="none" name="p10–p90 Forecast Band" />
                    <Line type="monotone" dataKey="pred_mid" stroke="#4F46E5" strokeWidth={2.5} strokeDasharray="5 4" name="Predicted Median" />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {forecastData.forecasts.map((f: any) => (
                  <div key={f.horizon_days} className="rounded-2xl border border-indigo-200/80 bg-indigo-50/40 p-4">
                    <div className="flex items-center justify-between text-xs font-semibold text-indigo-900">
                      <span>+{f.horizon_days} Days ({f.target_date})</span>
                      <span className="uppercase">{f.algorithm.replace("_", " ")}</span>
                    </div>
                    <div className="text-2xl font-extrabold text-brand-900 mt-1.5">
                      {formatINR(f.predicted_modal)}
                    </div>
                    <div className="text-xs text-slate-700 mt-1">
                      Range: <strong>{formatINR(f.lower_bound)}</strong> – <strong>{formatINR(f.upper_bound)}</strong>
                    </div>
                    <div className="mt-2 pt-2 border-t border-indigo-200/70 text-[11px] text-slate-600 flex flex-wrap gap-x-3">
                      <span>MAE: {formatINR(f.validation_mae)}</span>
                      {f.validation_mape_pct !== undefined && <span>MAPE: {f.validation_mape_pct}%</span>}
                      <span>Beats naive: {f.beats_naive_baseline ? "Yes" : "No"}</span>
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-sm text-slate-600">Insufficient history for reliable forecast (min 35 trading days required).</p>
          )}
        </section>
      )}

      {/* Sell-Now vs Wait Analyzer */}
      <section className="card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Scale className="w-5 h-5 text-brand-700" />
            <h2 className="text-lg font-bold text-slate-900">{t("sell_vs_wait")}</h2>
          </div>
          <DataProvenanceBadge source="MODEL_ESTIMATE" compact />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <InputField label="Quantity (Quintals)" type="number" min="1" value={swQty} onChange={(e) => setSwQty(e.target.value)} />
          <SelectField
            label="Wait Horizon"
            value={swHorizon}
            onChange={(e) => setSwHorizon(e.target.value)}
            options={[
              { value: "7", label: "Wait 7 days" },
              { value: "14", label: "Wait 14 days" },
              { value: "30", label: "Wait 30 days" },
            ]}
          />
          <InputField label="Storage Cost (₹/qtl/mo)" type="number" min="0" value={swStorage} onChange={(e) => setSwStorage(e.target.value)} />
          <button onClick={runSellVsWait} disabled={swLoading} className="btn-primary">
            {swLoading ? t("loading") : t("analyze_decision")}
          </button>
        </div>

        {swResult && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="rounded-xl bg-canvas p-3.5 border border-slate-200">
                <div className="text-xs text-slate-500">Sell Now (Observed)</div>
                <div className="text-xl font-extrabold text-slate-900 mt-0.5">{formatINR(swResult.sell_now_inr)}</div>
              </div>
              <div className="rounded-xl bg-indigo-50 p-3.5 border border-indigo-200">
                <div className="text-xs text-indigo-800">Wait Expected (Net)</div>
                <div className="text-xl font-extrabold text-indigo-900 mt-0.5">{formatINR(swResult.wait_expected_net_inr)}</div>
              </div>
              <div className="rounded-xl bg-red-50 p-3.5 border border-red-200">
                <div className="text-xs text-red-700">Downside (p10 Net)</div>
                <div className="text-xl font-extrabold text-red-800 mt-0.5">{formatINR(swResult.wait_downside_net_inr)}</div>
              </div>
              <div className="rounded-xl bg-emerald-50 p-3.5 border border-emerald-200">
                <div className="text-xs text-emerald-700">Upside (p90 Net)</div>
                <div className="text-xl font-extrabold text-emerald-900 mt-0.5">{formatINR(swResult.wait_upside_net_inr)}</div>
              </div>
            </div>
            <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-sm text-amber-900">
              <strong className="uppercase text-xs mr-2 px-2 py-0.5 rounded bg-amber-200/70">
                {swResult.signal.replace(/_/g, " ")}
              </strong>
              {swResult.summary} (Storage deducted: {formatINR(swResult.storage_holding_cost_inr)}. {swResult.disclaimer})
            </div>
          </div>
        )}
      </section>

      {/* All Mandis Comparison Table */}
      <div className="card p-5 overflow-x-auto">
        <h2 className="text-lg font-bold text-slate-900 mb-3">Compare Multiple Saurashtra Mandis</h2>
        <table className="w-full text-sm text-left">
          <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
            <tr>
              <th className="py-2.5 pr-4">Mandi</th>
              <th className="py-2.5 pr-4">District</th>
              <th className="py-2.5 pr-4">Date</th>
              <th className="py-2.5 pr-4 text-right">Min</th>
              <th className="py-2.5 pr-4 text-right">Max</th>
              <th className="py-2.5 text-right">Modal ({unitLabel})</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {compareRows.map((row) => (
              <tr key={row.mandi_id} className="hover:bg-canvas/70">
                <td className="py-3 pr-4 font-semibold text-slate-900">{row.mandi_name}</td>
                <td className="py-3 pr-4 text-slate-600">{row.district_name}</td>
                <td className="py-3 pr-4 text-slate-500">{row.price_date}</td>
                <td className="py-3 pr-4 text-right">{formatINR(row.min_price)}</td>
                <td className="py-3 pr-4 text-right">{formatINR(row.max_price)}</td>
                <td className="py-3 text-right font-bold text-brand-700">{formatINR(row.modal_price)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

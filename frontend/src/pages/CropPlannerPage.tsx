import React, { useEffect, useState } from "react";
import { Sprout } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { RecommendationCard } from "../components/RecommendationCard";
import { InputField, SelectField } from "../components/InputField";
import { LoadingState } from "../components/LoadingState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import type { AreaUnit, ResponseMeta } from "../types";

const SOILS = [
  "medium_black",
  "deep_black",
  "sandy_loam",
  "clay_loam",
  "alluvial",
  "saline",
  "red",
];

export const CropPlannerPage: React.FC = () => {
  const { t, lang, districts, selectedDistrictId, areaUnit, setAreaUnit, activeFarm } = useApp();
  const [districtId, setDistrictId] = useState<number>(activeFarm?.district_id || selectedDistrictId);
  const [soilType, setSoilType] = useState(activeFarm?.soil_type || "medium_black");
  const [season, setSeason] = useState<"kharif" | "rabi" | "zaid">("kharif");
  const [water, setWater] = useState<"low" | "medium" | "high">(activeFarm?.water_availability || "medium");
  const [areaVal, setAreaVal] = useState(
    activeFarm
      ? String(
          areaUnit === "acre"
            ? activeFarm.area_acres
            : areaUnit === "hectare"
            ? activeFarm.area_hectares
            : activeFarm.area_bigha_saurashtra
        )
      : "10"
  );

  // Keep planner inputs aligned whenever user switches district or updates primary farm
  useEffect(() => {
    setDistrictId(activeFarm?.district_id || selectedDistrictId);
    if (activeFarm) {
      setSoilType(activeFarm.soil_type);
      setWater(activeFarm.water_availability);
      setAreaVal(
        String(
          areaUnit === "acre"
            ? activeFarm.area_acres
            : areaUnit === "hectare"
            ? activeFarm.area_hectares
            : activeFarm.area_bigha_saurashtra
        )
      );
    }
  }, [activeFarm?.id, selectedDistrictId, areaUnit]);
  const [budget, setBudget] = useState("70000");
  const [showLab, setShowLab] = useState(false);
  const [soilPh, setSoilPh] = useState("");
  const [nitrogen, setNitrogen] = useState("");
  const [phosphorus, setPhosphorus] = useState("");
  const [potassium, setPotassium] = useState("");
  const [rainfall, setRainfall] = useState("");
  const [tempC, setTempC] = useState("");
  const [humidity, setHumidity] = useState("");
  const [result, setResult] = useState<any>(null);
  const [meta, setMeta] = useState<ResponseMeta | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<any>("/crop-planner/recommend", {
        district_id: districtId || selectedDistrictId,
        soil_type: soilType,
        season,
        water_availability: water,
        area_value: Number(areaVal),
        area_unit: areaUnit,
        budget_inr: Number(budget),
        soil_ph: soilPh ? Number(soilPh) : null,
        nitrogen: nitrogen ? Number(nitrogen) : null,
        phosphorus: phosphorus ? Number(phosphorus) : null,
        potassium: potassium ? Number(potassium) : null,
        rainfall_mm: rainfall ? Number(rainfall) : null,
        temperature_c: tempC ? Number(tempC) : null,
        humidity_pct: humidity ? Number(humidity) : null,
        lang,
      });
      setResult(res.data);
      setMeta(res.meta);
    } catch (err: any) {
      setError(err.message || "Could not compute recommendations.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_planner")}
        subtitle="Hybrid Gujarat agronomic rules + ML suitability ranking based on your land, soil, water & budget."
        source={meta?.data_source}
        modelVersion={meta?.model_version}
      />

      <form onSubmit={submit} className="card p-5 sm:p-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <SelectField
            label={t("district")}
            value={districtId}
            onChange={(e) => setDistrictId(Number(e.target.value))}
            options={districts.map((d) => ({ value: d.id, label: d.name }))}
            helperText="Adjusts rainfall & regional suitability."
          />
          <SelectField
            label={t("soil_type")}
            value={soilType}
            onChange={(e) => setSoilType(e.target.value)}
            options={SOILS.map((s) => ({ value: s, label: t(`soil_${s}`) }))}
            helperText="Rajkot/Saurashtra fields are mostly medium black."
          />
          <SelectField
            label={t("season")}
            value={season}
            onChange={(e) => setSeason(e.target.value as any)}
            options={[
              { value: "kharif", label: t("kharif") },
              { value: "rabi", label: t("rabi") },
              { value: "zaid", label: t("zaid") },
            ]}
          />
          <SelectField
            label={t("water_avail")}
            value={water}
            onChange={(e) => setWater(e.target.value as any)}
            options={[
              { value: "low", label: t("low") },
              { value: "medium", label: t("medium") },
              { value: "high", label: t("high") },
            ]}
            helperText="Low = rainfed; High = assured canal/borewell."
          />
          <div className="grid grid-cols-2 gap-2">
            <InputField
              label={t("land_area")}
              type="number"
              step="0.1"
              min="0.1"
              value={areaVal}
              onChange={(e) => setAreaVal(e.target.value)}
              required
            />
            <SelectField
              label={t("area_unit")}
              value={areaUnit}
              onChange={(e) => setAreaUnit(e.target.value as AreaUnit)}
              options={[
                { value: "bigha_saurashtra", label: t("bigha_saur") },
                { value: "acre", label: t("acre") },
                { value: "hectare", label: t("hectare") },
              ]}
            />
          </div>
          <InputField
            label={t("budget")}
            type="number"
            min="1000"
            step="500"
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
            helperText="Estimated seed, fertilizer, labor & irrigation budget."
            required
          />
        </div>

        {/* Optional Soil Health Card & Climate Lab Inputs */}
        <div className="mt-4 pt-4 border-t border-slate-100">
          <button
            type="button"
            onClick={() => setShowLab((s) => !s)}
            className="text-sm font-bold text-brand-700 hover:underline"
          >
            {showLab ? "− Hide" : "+ Add"} Optional Soil Health Card & Climate Inputs (pH, N, P, K, Rainfall, Temp, Humidity)
          </button>
          {showLab && (
            <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              <InputField label="Soil pH" type="number" step="0.1" min="4" max="10" placeholder="7.2" value={soilPh} onChange={(e) => setSoilPh(e.target.value)} />
              <InputField label="N (kg/ha)" type="number" min="0" max="300" placeholder="60" value={nitrogen} onChange={(e) => setNitrogen(e.target.value)} />
              <InputField label="P (kg/ha)" type="number" min="0" max="200" placeholder="45" value={phosphorus} onChange={(e) => setPhosphorus(e.target.value)} />
              <InputField label="K (kg/ha)" type="number" min="0" max="250" placeholder="35" value={potassium} onChange={(e) => setPotassium(e.target.value)} />
              <InputField label="Rain (mm)" type="number" min="0" max="3000" placeholder="640" value={rainfall} onChange={(e) => setRainfall(e.target.value)} />
              <InputField label="Temp (°C)" type="number" step="0.5" min="5" max="50" placeholder="28" value={tempC} onChange={(e) => setTempC(e.target.value)} />
              <InputField label="Humidity %" type="number" min="5" max="100" placeholder="60" value={humidity} onChange={(e) => setHumidity(e.target.value)} />
            </div>
          )}
        </div>

        {error && (
          <div className="mt-4 rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <button type="submit" disabled={loading} className="btn-primary">
            <Sprout className="w-5 h-5" />
            {loading ? t("loading") : t("get_recommendations")}
          </button>
          <span className="text-xs text-slate-500">
            1 Saurashtra Bigha ≈ 0.1619 ha (16 guntha).
          </span>
        </div>
      </form>

      {loading && <LoadingState message={t("loading")} />}

      {!loading && result && (
        <div className="space-y-4">
          <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-xs sm:text-sm text-amber-900">
            <strong>Transparency Note:</strong> {result.disclaimer}
            {result.model_metrics && (
              <span className="ml-2 font-semibold">
                (5-fold CV Macro-F1: {result.model_metrics.macro_f1}, Top-3 Hit Rate: {Math.round(result.model_metrics.top3_hit_rate * 100)}%)
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {result.recommendations.map((rec: any, idx: number) => (
              <RecommendationCard
                key={rec.slug}
                rank={idx + 1}
                name={rec.name}
                suitabilityScore={rec.suitability_score}
                durationDays={rec.duration_days}
                waterTier={rec.water_tier}
                sowingWindow={rec.sowing_window}
                costLow={rec.est_cost_low_inr}
                costHigh={rec.est_cost_high_inr}
                revenueLow={rec.est_revenue_low_inr}
                revenueHigh={rec.est_revenue_high_inr}
                profitLow={rec.est_profit_low_inr}
                profitHigh={rec.est_profit_high_inr}
                advisory={rec.advisory}
                reasons={rec.reasons}
                warnings={rec.warnings}
                labels={{
                  cost: t("cost"),
                  revenue: t("revenue"),
                  profit: t("profit"),
                  duration: t("duration"),
                  water: t("water_avail"),
                  sowing: t("sowing_window"),
                  reasons: t("reasons"),
                  warnings: t("warnings"),
                }}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

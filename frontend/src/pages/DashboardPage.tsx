import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Calculator,
  Calendar,
  CloudSun,
  Droplets,
  Landmark,
  Leaf,
  MapPin,
  Sprout,
  Store,
  TrendingUp,
  Wallet,
  Wind,
} from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import { formatINR, getCurrentSeasonKey } from "../lib/i18n";
import { DataProvenanceBadge } from "../components/DataProvenanceBadge";
import { DashboardCard } from "../components/DashboardCard";
import { AlertCard } from "../components/AlertCard";
import { LoadingState } from "../components/LoadingState";
import type { DataSourceType } from "../types";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { t, lang, priceUnit, selectedDistrictId, districts, village, user, activeFarm } = useApp();
  const seasonKey = getCurrentSeasonKey();

  const [weather, setWeather] = useState<any>(null);
  const [weatherSrc, setWeatherSrc] = useState<DataSourceType | undefined>();
  const [prices, setPrices] = useState<any[]>([]);
  const [priceSrc, setPriceSrc] = useState<DataSourceType | undefined>();
  const [topCrops, setTopCrops] = useState<any[]>([]);
  const [cropSrc, setCropSrc] = useState<DataSourceType | undefined>();
  const [finSummary, setFinSummary] = useState<{ expense: number; profit: number; isDemo: boolean }>({
    expense: 53000,
    profit: 154000,
    isDemo: true,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.allSettled([
      api.get<any>(`/risk/weather?district_id=${selectedDistrictId}&lang=${lang}`),
      api.get<any>(`/market/compare-latest?crop_slug=groundnut&price_unit=${priceUnit}&lang=${lang}`),
      api.post<any>("/crop-planner/recommend", {
        district_id: activeFarm?.district_id || selectedDistrictId,
        soil_type: activeFarm?.soil_type || "medium_black",
        season: seasonKey,
        water_availability: activeFarm?.water_availability || "medium",
        area_value: activeFarm?.area_bigha_saurashtra || 10,
        area_unit: "bigha_saurashtra",
        budget_inr: 70000,
        lang,
      }),
    ])
      .then(([wRes, pRes, cRes]) => {
        if (wRes.status === "fulfilled") {
          setWeather(wRes.value.data);
          setWeatherSrc(wRes.value.meta.data_source);
        }
        if (pRes.status === "fulfilled") {
          setPrices((pRes.value.data.mandis || []).slice(0, 4));
          setPriceSrc(pRes.value.meta.data_source);
        }
        if (cRes.status === "fulfilled") {
          setTopCrops((cRes.value.data.recommendations || []).slice(0, 3));
          setCropSrc(cRes.value.meta.data_source);
        }
      })
      .finally(() => setLoading(false));
  }, [selectedDistrictId, lang, priceUnit, seasonKey]);

  useEffect(() => {
    if (!user) {
      setFinSummary({ expense: 53000, profit: 154000, isDemo: true });
      return;
    }
    api
      .get<any[]>(`/economics/plans?lang=${lang}`)
      .then((res) => {
        if (res.data.length > 0) {
          const exp = res.data.reduce((s, p) => s + (p.total_expense_inr || 0), 0);
          const prof = res.data.reduce((s, p) => s + (p.net_profit_inr || 0), 0);
          setFinSummary({ expense: exp, profit: prof, isDemo: false });
        } else {
          setFinSummary({ expense: 0, profit: 0, isDemo: false });
        }
      })
      .catch(() => {});
  }, [user, lang]);

  const districtName = districts.find((d) => d.id === selectedDistrictId)?.name || "Rajkot";
  const todayWeather = weather?.daily?.[0];
  const alerts: any[] = weather?.alerts || [];

  const quickActions = [
    { to: "/crop-planner", label: t("nav_planner"), icon: Sprout },
    { to: "/market-prices", label: t("nav_market"), icon: TrendingUp },
    { to: "/crop-health", label: t("nav_health"), icon: Leaf },
    { to: "/smart-selling", label: t("nav_selling"), icon: Store },
    { to: "/economics", label: t("nav_economics"), icon: Calculator },
    { to: "/schemes", label: t("nav_schemes"), icon: Landmark },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Banner with Village, District, Season & Live Weather */}
      <section className="rounded-3xl bg-gradient-to-br from-brand-800 via-brand-700 to-brand-600 text-white p-6 sm:p-8 shadow-elevated">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-emerald-50">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-3 py-1">
                <MapPin className="w-3.5 h-3.5" /> {village}, {districtName}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-3 py-1">
                <Calendar className="w-3.5 h-3.5" /> {t(seasonKey)}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              {t("welcome_back")}{user ? `, ${user.full_name.split(" ")[0]}` : ""}!
            </h1>
            <p className="text-sm sm:text-base text-emerald-50/90 max-w-xl">
              {t("welcome")}
            </p>
            <div className="pt-2 flex flex-wrap gap-2.5">
              <Link
                to="/assistant"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-xs sm:text-sm font-bold text-brand-900 hover:bg-emerald-50 shadow-sm min-h-[40px]"
              >
                <Bot className="w-4 h-4" /> {t("nav_assistant")}
              </Link>
              <Link
                to="/crop-planner"
                className="inline-flex items-center gap-2 rounded-xl bg-white/15 border border-white/25 px-4 py-2 text-xs sm:text-sm font-semibold text-white hover:bg-white/25 min-h-[40px]"
              >
                <Sprout className="w-4 h-4" /> {t("nav_planner")}
              </Link>
            </div>
          </div>

          {todayWeather && (
            <div className="rounded-2xl bg-white/12 border border-white/20 backdrop-blur p-4 min-w-[250px]">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-bold uppercase tracking-wide text-emerald-50">
                  {districtName} Weather
                </span>
                <DataProvenanceBadge source={weatherSrc} compact />
              </div>
              <div className="flex items-center gap-3">
                <CloudSun className="w-10 h-10 text-amber-200 shrink-0" />
                <div>
                  <div className="text-2xl font-extrabold">
                    {todayWeather.temp_max_c}° / {todayWeather.temp_min_c}°C
                  </div>
                  <div className="flex items-center gap-3 text-xs text-emerald-100 mt-0.5">
                    <span className="inline-flex items-center gap-1"><Droplets className="w-3.5 h-3.5" /> {todayWeather.humidity_pct}%</span>
                    <span className="inline-flex items-center gap-1"><Wind className="w-3.5 h-3.5" /> {todayWeather.wind_kmph} km/h</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Quick Action Buttons */}
      <section>
        <h2 className="text-sm font-bold uppercase tracking-wide text-slate-500 mb-2.5">
          {t("quick_actions")}
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          {quickActions.map((qa) => {
            const Icon = qa.icon;
            return (
              <Link
                key={qa.to}
                to={qa.to}
                className="card p-3.5 flex flex-col items-center justify-center gap-1.5 text-center hover:border-brand-400 hover:bg-brand-50/40 transition-colors min-h-[78px]"
              >
                <Icon className="w-5 h-5 text-brand-700" />
                <span className="text-xs font-bold text-slate-800">{qa.label}</span>
              </Link>
            );
          })}
        </div>
      </section>

      {/* KPI Summary Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <DashboardCard
          title={t("season")}
          value={t(seasonKey).split(" ")[0]}
          subtitle={`${village}, ${districtName}`}
          icon={<Calendar className="w-5 h-5" />}
          accent="green"
          onClick={() => navigate("/profile")}
        />
        <DashboardCard
          title={t("total_expenses")}
          value={formatINR(finSummary.expense)}
          subtitle={finSummary.isDemo ? "Demo Snapshot (Sign in for yours)" : "Across saved farm plans"}
          icon={<Wallet className="w-5 h-5" />}
          accent="amber"
          onClick={() => navigate("/economics")}
        />
        <DashboardCard
          title={t("expected_profit")}
          value={formatINR(finSummary.profit)}
          subtitle={finSummary.isDemo ? "Demo Snapshot (Estimated)" : "Estimated net return"}
          icon={<TrendingUp className="w-5 h-5" />}
          accent="light"
          onClick={() => navigate("/economics")}
        />
        <DashboardCard
          title="Groundnut Best Rate"
          value={prices[0] ? formatINR(prices[0].modal_price) : "—"}
          subtitle={prices[0] ? `${prices[0].mandi_name} (${priceUnit === "man_20kg" ? "Man" : "Qtl"})` : t("loading")}
          icon={<Store className="w-5 h-5" />}
          accent="green"
          onClick={() => navigate("/market-prices")}
        />
      </section>

      {loading ? (
        <LoadingState message={t("loading")} />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recommended Crops */}
          <section className="card p-5 space-y-4">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-lg font-bold text-slate-900">{t("recommended_crops")}</h2>
                <DataProvenanceBadge source={cropSrc} compact />
              </div>
              <Link to="/crop-planner" className="text-xs font-bold text-brand-700 hover:underline inline-flex items-center gap-1">
                Customize <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            <div className="space-y-3">
              {topCrops.map((c, idx) => (
                <div key={c.slug} className="rounded-xl border border-slate-200 bg-canvas/60 p-3.5 flex items-center justify-between gap-3">
                  <div>
                    <div className="font-bold text-slate-900">
                      #{idx + 1} {c.name}
                    </div>
                    <div className="text-xs text-slate-600 mt-0.5">
                      {t("profit")}: <strong>{formatINR(c.est_profit_low_inr)}–{formatINR(c.est_profit_high_inr)}</strong> · {c.duration_days}d
                    </div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-lg font-extrabold text-brand-700">{c.suitability_score}</div>
                    <div className="text-[10px] font-semibold text-slate-500">Score</div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Important Alerts */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">{t("important_alerts")}</h2>
              <Link to="/risk-alerts" className="text-xs font-bold text-brand-700 hover:underline inline-flex items-center gap-1">
                7-day forecast <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            {alerts.slice(0, 2).map((a, i) => (
              <AlertCard
                key={i}
                title={a.title}
                message={a.message}
                action={a.action}
                metric={a.metric}
                severity={a.severity}
                onClick={() => navigate("/risk-alerts")}
              />
            ))}
          </section>
        </div>
      )}

      {/* Market Price Summary */}
      <section className="card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="text-lg font-bold text-slate-900">
              {t("market_summary")} — {priceUnit === "man_20kg" ? t("unit_man") : t("unit_qtl")}
            </h2>
            <DataProvenanceBadge source={priceSrc} compact />
          </div>
          <Link to="/market-prices" className="text-sm font-semibold text-brand-700 hover:underline inline-flex items-center gap-1">
            View charts <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {prices.map((m) => (
            <div key={m.mandi_id} className="rounded-xl border border-slate-200 bg-canvas/60 p-3.5">
              <div className="text-sm font-bold text-slate-900 truncate">{m.mandi_name}</div>
              <div className="text-xs text-slate-500">{m.district_name} · {m.price_date}</div>
              <div className="mt-2 text-2xl font-extrabold text-brand-700">{formatINR(m.modal_price)}</div>
              <div className="text-xs text-slate-500 mt-0.5">
                Min {formatINR(m.min_price)} · Max {formatINR(m.max_price)}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};

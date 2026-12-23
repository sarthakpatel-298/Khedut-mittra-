import React, { useEffect, useState } from "react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Bell, Check, CloudRain, ExternalLink, Plus, RefreshCw, Trash2 } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { AlertCard } from "../components/AlertCard";
import { ChartCard } from "../components/ChartCard";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import type { ResponseMeta } from "../types";

const ALERT_CATS = [
  { key: "all", labelKey: "alert_all" },
  { key: "weather", labelKey: "alert_weather" },
  { key: "harvest", labelKey: "alert_harvest" },
  { key: "disease", labelKey: "alert_disease" },
  { key: "market", labelKey: "alert_market" },
];

export const RiskAlertsPage: React.FC = () => {
  const { t, lang, selectedDistrictId, districts, user } = useApp();
  const [districtId, setDistrictId] = useState(selectedDistrictId);
  const [weather, setWeather] = useState<any>(null);
  const [meta, setMeta] = useState<ResponseMeta | null>(null);
  const [catFilter, setCatFilter] = useState("all");
  const [reminders, setReminders] = useState<any[]>([]);
  const [newRem, setNewRem] = useState({ title: "", category: "irrigation", due_date: new Date().toISOString().slice(0, 10) });

  const loadWeather = (refresh = false) => {
    api
      .get<any>(`/risk/weather?district_id=${districtId}&refresh=${refresh}&lang=${lang}`)
      .then((res) => {
        setWeather(res.data);
        setMeta(res.meta);
      });
  };

  useEffect(() => {
    setDistrictId(selectedDistrictId);
  }, [selectedDistrictId]);

  useEffect(() => {
    loadWeather(false);
  }, [districtId, lang]);

  const loadReminders = () => {
    if (!user) return;
    api.get<any[]>("/risk/reminders").then((r) => setReminders(r.data)).catch(() => {});
  };

  useEffect(() => {
    loadReminders();
  }, [user]);

  const addReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRem.title) return;
    await api.post("/risk/reminders", newRem);
    setNewRem({ ...newRem, title: "" });
    loadReminders();
  };

  const toggleDone = async (id: string, cur: string) => {
    await api.patch(`/risk/reminders/${id}`, { status: cur === "done" ? "pending" : "done" });
    loadReminders();
  };

  const delReminder = async (id: string) => {
    await api.del(`/risk/reminders/${id}`);
    loadReminders();
  };

  const allAlerts: any[] = weather?.alerts || [];
  const filteredAlerts =
    catFilter === "all" ? allAlerts : allAlerts.filter((a) => a.category === catFilter);
  const today = weather?.daily?.[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_risk")}
        subtitle="Weather forecast, heavy rain/dry spells, disease watches, harvest risks & market price fluctuation alerts."
        source={meta?.data_source}
        asOf={meta?.as_of}
        right={
          <div className="flex items-center gap-2">
            <select className="input-field py-2 text-sm" value={districtId} onChange={(e) => setDistrictId(Number(e.target.value))}>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
            <button onClick={() => loadWeather(true)} className="btn-secondary text-xs">
              <RefreshCw className="w-4 h-4" /> Refresh
            </button>
          </div>
        }
      />

      {/* Authorized Weather Source Banner + IMD Portal Link */}
      <div className="rounded-2xl bg-brand-50 border border-brand-200 p-4 flex flex-wrap items-center justify-between gap-3 text-xs sm:text-sm text-brand-900">
        <div className="flex items-start gap-2.5">
          <CloudRain className="w-5 h-5 text-brand-700 shrink-0 mt-0.5" />
          <span>
            <strong>Primary Forecast:</strong> Open-Meteo API (free, live, cached 6h). For official statutory severe weather warnings in Gujarat, always cross-check <strong>India Meteorological Department (IMD)</strong>.
          </span>
        </div>
        <a
          href="https://mausam.imd.gov.in/"
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1 rounded-xl bg-white border border-brand-200 px-3 py-1.5 text-xs font-bold text-brand-800 hover:bg-brand-100"
        >
          {t("official_imd")} <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>

      {/* Today Weather Snapshot */}
      {today && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="card p-4">
            <div className="text-xs text-slate-500 font-semibold">Temp (Max / Min)</div>
            <div className="text-2xl font-extrabold text-brand-800 mt-1">{today.temp_max_c}° / {today.temp_min_c}°C</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-slate-500 font-semibold">Rainfall Today</div>
            <div className="text-2xl font-extrabold text-sky-700 mt-1">{today.rainfall_mm} mm</div>
            <div className="text-xs text-slate-500">Probability: {today.rain_probability_pct}%</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-slate-500 font-semibold">Humidity</div>
            <div className="text-2xl font-extrabold text-slate-900 mt-1">{today.humidity_pct}%</div>
          </div>
          <div className="card p-4">
            <div className="text-xs text-slate-500 font-semibold">Max Wind</div>
            <div className="text-2xl font-extrabold text-slate-900 mt-1">{today.wind_kmph} km/h</div>
          </div>
        </div>
      )}

      {/* Alert Category Filters */}
      <div className="flex flex-wrap gap-2">
        {ALERT_CATS.map((c) => (
          <button
            key={c.key}
            onClick={() => setCatFilter(c.key)}
            className={`rounded-xl px-3.5 py-2 text-xs font-bold border transition-colors ${
              catFilter === c.key
                ? "bg-brand-700 text-white border-brand-700"
                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
            }`}
          >
            {t(c.labelKey)}
          </button>
        ))}
      </div>

      {/* Notification Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filteredAlerts.length === 0 ? (
          <div className="card p-5 text-sm text-slate-600 md:col-span-2">
            No active notifications in this category for the next 7 days.
          </div>
        ) : (
          filteredAlerts.map((a: any, i: number) => (
            <AlertCard
              key={i}
              title={a.title}
              message={a.message}
              action={a.action}
              metric={`${a.category?.toUpperCase() || "ALERT"} · ${a.metric}`}
              severity={a.severity}
            />
          ))
        )}
      </div>

      {/* 7-Day Forecast Chart */}
      {weather?.daily && (
        <ChartCard
          title={`7-Day Temperature & Rainfall Forecast — ${weather.district?.name}`}
          source={meta?.data_source}
          heightClass="h-[280px]"
        >
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={weather.daily}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis yAxisId="t" tick={{ fontSize: 11 }} unit="°C" />
              <YAxis yAxisId="r" orientation="right" tick={{ fontSize: 11 }} unit="mm" />
              <Tooltip />
              <Bar yAxisId="r" dataKey="rainfall_mm" name="Rainfall (mm)" fill="#38BDF8" radius={[6, 6, 0, 0]} />
              <Line yAxisId="t" type="monotone" dataKey="temp_max_c" name="Max °C" stroke="#C97A2B" strokeWidth={2.5} />
              <Line yAxisId="t" type="monotone" dataKey="temp_min_c" name="Min °C" stroke="#1B5E20" strokeWidth={2} />
            </ComposedChart>
          </ResponsiveContainer>
        </ChartCard>
      )}

      {/* Farming Reminders */}
      <section className="card p-5 space-y-4">
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <Bell className="w-5 h-5 text-brand-700" /> {t("personal_reminders")}
        </h2>
        {!user ? (
          <div className="rounded-xl bg-canvas border border-slate-200 p-4 text-sm text-slate-700">
            Sign in to create and manage irrigation, spray, soil testing, and scheme deadline reminders. {t("demo_login_hint")}
          </div>
        ) : (
          <>
            <form onSubmit={addReminder} className="grid grid-cols-1 sm:grid-cols-4 gap-2">
              <input className="input-field py-2 text-sm sm:col-span-2" placeholder="Reminder title..." value={newRem.title} onChange={(e) => setNewRem({ ...newRem, title: e.target.value })} required />
              <input type="date" className="input-field py-2 text-sm" value={newRem.due_date} onChange={(e) => setNewRem({ ...newRem, due_date: e.target.value })} required />
              <button type="submit" className="btn-primary py-2 text-xs"><Plus className="w-4 h-4" /> {t("add_reminder")}</button>
            </form>
            <div className="divide-y border rounded-xl overflow-hidden">
              {reminders.map((r) => (
                <div key={r.id} className="flex items-center justify-between px-4 py-3 text-sm">
                  <div className="flex items-center gap-3 min-w-0">
                    <button
                      onClick={() => toggleDone(r.id, r.status)}
                      className={`h-6 w-6 rounded-full border flex items-center justify-center shrink-0 ${
                        r.status === "done" ? "bg-brand-600 border-brand-600 text-white" : "border-slate-300"
                      }`}
                    >
                      {r.status === "done" && <Check className="w-3.5 h-3.5" />}
                    </button>
                    <div className={r.status === "done" ? "line-through text-slate-400" : ""}>
                      <div className="font-semibold text-slate-900">{r.title}</div>
                      <div className="text-xs text-slate-500">Due: {r.due_date} · {r.category}</div>
                    </div>
                  </div>
                  <button onClick={() => delReminder(r.id)} className="text-slate-400 hover:text-red-600 p-1">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </>
        )}
      </section>
    </div>
  );
};

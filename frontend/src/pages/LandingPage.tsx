import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  Calculator,
  CheckCircle2,
  CloudLightning,
  Landmark,
  Leaf,
  ShieldCheck,
  Sprout,
  Store,
  TrendingUp,
} from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { FarmHeroArt, KhedutMark } from "../components/BrandArt";

const GUJARAT_CROPS = [
  "Groundnut · મગફળી",
  "Cotton · કપાસ",
  "Wheat · ઘઉં",
  "Cumin · જીરું",
  "Castor · એરંડા",
  "Bajra · બાજરી",
  "Paddy · ડાંગર",
  "Maize · મકાઈ",
];

export const LandingPage: React.FC = () => {
  const { t, user } = useApp();

  const features = [
    { to: "/crop-planner", icon: Sprout, title: t("nav_planner"), desc: "AI-assisted crop recommendations tailored to Saurashtra soil, water, season & budget." },
    { to: "/market-prices", icon: TrendingUp, title: t("nav_market"), desc: "Historical APMC trends, MSP comparisons, and validated 7/14/30-day price estimates." },
    { to: "/crop-health", icon: Leaf, title: t("nav_health"), desc: "Safe photo checks, verified disease symptoms, organic remedies & KVK referrals." },
    { to: "/economics", icon: Calculator, title: t("nav_economics"), desc: "Track expenses, calculate break-even price, ROI, and compare crop profit scenarios." },
    { to: "/smart-selling", icon: Store, title: t("nav_selling"), desc: "Compare nearby mandis by true net profit after transport, APMC fees & storage." },
    { to: "/risk-alerts", icon: CloudLightning, title: t("nav_risk"), desc: "Live Open-Meteo 7-day forecasts, crop risk alerts, and farming reminders." },
    { to: "/resources", icon: BookOpen, title: t("nav_resources"), desc: "Soil testing labs, KVK Targhadia, JAU, seeds, fertilizers & equipment rentals." },
    { to: "/schemes", icon: Landmark, title: t("nav_schemes"), desc: "Verified Gujarat & central farmer schemes including iKhedut, PM-KISAN & PMFBY." },
  ];

  return (
    <div className="min-h-screen bg-white text-slate-800 flex flex-col">
      {/* Top Marketing Navbar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2.5">
            <KhedutMark className="w-10 h-10 text-brand-700 shrink-0" />
            <div>
              <div className="font-extrabold text-brand-900 leading-tight">{t("brand")}</div>
              <div className="text-[11px] text-slate-500 hidden sm:block">{t("focus_region")}</div>
            </div>
          </Link>

          <div className="flex items-center gap-2.5">
            <LanguageSwitcher />
            {user ? (
              <Link to="/dashboard" className="btn-primary py-2 px-4 text-xs sm:text-sm min-h-[40px]">
                {t("nav_dashboard")}
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary py-2 px-3.5 text-xs sm:text-sm min-h-[40px] hidden sm:inline-flex">
                  {t("sign_in")}
                </Link>
                <Link to="/register" className="btn-primary py-2 px-4 text-xs sm:text-sm min-h-[40px]">
                  {t("register")}
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-brand-900 via-brand-800 to-brand-600 text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 border border-white/20 px-4 py-1.5 text-xs font-semibold text-emerald-50">
              <ShieldCheck className="w-4 h-4 text-emerald-200" />
              <span>{t("hero_badge")}</span>
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              {t("brand")}
              <span className="block text-emerald-200 mt-1 text-2xl sm:text-4xl font-bold">
                {t("tagline")}
              </span>
            </h1>
            <p className="text-base sm:text-lg text-emerald-50/95 max-w-2xl leading-relaxed">
              {t("hero_subtitle")}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3.5 text-sm sm:text-base font-bold text-brand-900 hover:bg-emerald-50 shadow-elevated min-h-[48px]"
              >
                {t("hero_cta_primary")} <ArrowRight className="w-5 h-5" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-xl border border-white/35 bg-white/10 px-6 py-3.5 text-sm sm:text-base font-semibold text-white hover:bg-white/20 min-h-[48px]"
              >
                {t("hero_cta_secondary")}
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-3xl bg-white/10 p-2 border border-white/15 shadow-elevated backdrop-blur">
              <FarmHeroArt />
            </div>
            <div className="rounded-2xl bg-white text-slate-900 p-5 shadow-elevated">
              <div className="grid grid-cols-4 gap-2 text-center">
                <div>
                  <div className="text-xl sm:text-2xl font-extrabold text-brand-800 tabular-nums">8+</div>
                  <div className="text-[11px] font-semibold text-slate-500">Crops</div>
                </div>
                <div>
                  <div className="text-xl sm:text-2xl font-extrabold text-brand-800 tabular-nums">7</div>
                  <div className="text-[11px] font-semibold text-slate-500">Districts</div>
                </div>
                <div>
                  <div className="text-xl sm:text-2xl font-extrabold text-emerald-700 tabular-nums">11</div>
                  <div className="text-[11px] font-semibold text-slate-500">APMCs</div>
                </div>
                <div>
                  <div className="text-xl sm:text-2xl font-extrabold text-earth-700 tabular-nums">3</div>
                  <div className="text-[11px] font-semibold text-slate-500">Languages</div>
                </div>
              </div>
              <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap justify-center gap-x-4 gap-y-1 text-[11px] font-semibold text-slate-600">
                <span className="inline-flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5 text-brand-700" /> Zero Hardware</span>
                <span className="inline-flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5 text-brand-700" /> Bigha & Man Units</span>
                <span className="inline-flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5 text-brand-700" /> Honest Live/Demo Badges</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Supported Crops Ribbon */}
      <section className="bg-brand-50 border-y border-brand-100 py-4 overflow-x-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center gap-3 whitespace-nowrap">
          <span className="text-xs font-bold uppercase tracking-wide text-brand-800 mr-2">
            Core Crops:
          </span>
          {GUJARAT_CROPS.map((crop) => (
            <span
              key={crop}
              className="rounded-full bg-white border border-brand-200 px-3.5 py-1 text-xs font-semibold text-brand-900"
            >
              {crop}
            </span>
          ))}
        </div>
      </section>

      {/* Core Modules Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900">
            One Platform for Every Season & Every Decision
          </h2>
          <p className="mt-2 text-slate-600 text-sm sm:text-base">
            From planning what to sow before monsoon to choosing the most profitable APMC mandi after harvest.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <Link
                key={f.to}
                to={f.to}
                className="card p-5 hover:border-brand-400 hover:shadow-elevated transition-all group flex flex-col justify-between gap-4"
              >
                <div>
                  <div className="inline-flex rounded-2xl bg-brand-50 p-3 text-brand-700 mb-3 group-hover:bg-brand-700 group-hover:text-white transition-colors">
                    <Icon className="w-6 h-6" />
                  </div>
                  <h3 className="font-bold text-slate-900 text-lg">{f.title}</h3>
                  <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{f.desc}</p>
                </div>
                <div className="text-xs font-bold text-brand-700 inline-flex items-center gap-1">
                  Open module <ArrowRight className="w-3.5 h-3.5" />
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto bg-canvas border-t border-slate-200 py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-600">
          <div>
            <strong className="text-slate-900">{t("brand")}</strong> — {t("tagline")} · LJ Innovation Village 2027
          </div>
          <div className="flex items-center gap-4 font-semibold">
            <Link to="/transparency" className="hover:text-brand-700">Data & Model Transparency</Link>
            <Link to="/schemes" className="hover:text-brand-700">{t("nav_schemes")}</Link>
            <Link to="/dashboard" className="hover:text-brand-700">{t("nav_dashboard")}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};


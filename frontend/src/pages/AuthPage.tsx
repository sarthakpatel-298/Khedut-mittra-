import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Sprout } from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { InputField, SelectField } from "../components/InputField";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

export const AuthPage: React.FC<{ initialMode?: "login" | "register" }> = ({
  initialMode = "login",
}) => {
  const navigate = useNavigate();
  const { login, register, t, lang, districts } = useApp();
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState(initialMode === "login" ? "demo@khedutmitra.in" : "");
  const [password, setPassword] = useState(initialMode === "login" ? "Demo@2027" : "");
  const [districtId, setDistrictId] = useState<number>(districts[0]?.id || 1);
  const [village, setVillage] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          full_name: fullName,
          email,
          password,
          preferred_lang: lang,
          district_id: districtId,
          village: village.trim() || undefined,
        });
      }
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Authentication failed. Please verify your details.");
    } finally {
      setBusy(false);
    }
  };

  const fillDemo = () => {
    setMode("login");
    setEmail("demo@khedutmitra.in");
    setPassword("Demo@2027");
    setError(null);
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col lg:flex-row">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex lg:w-5/12 bg-gradient-to-br from-brand-900 via-brand-800 to-brand-700 text-white p-12 flex-col justify-between">
        <Link to="/" className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/15">
            <Sprout className="w-6 h-6" />
          </div>
          <div>
            <div className="font-extrabold text-xl">{t("brand")}</div>
            <div className="text-xs text-emerald-200">{t("focus_region")}</div>
          </div>
        </Link>

        <div className="space-y-4">
          <h1 className="text-3xl font-extrabold leading-tight">{t("tagline")}</h1>
          <p className="text-emerald-100 leading-relaxed text-sm">{t("hero_subtitle")}</p>
          <ul className="space-y-2.5 text-sm text-emerald-50 pt-2">
            <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-200" /> Save farms, plans & expense ledgers</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-200" /> Personal irrigation & spray reminders</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-200" /> Crop health scan history & preferences</li>
          </ul>
        </div>

        <div className="text-xs text-emerald-200">LJ Innovation Village 2027</div>
      </div>

      {/* Right Form Panel */}
      <div className="flex-1 flex flex-col p-6 sm:p-10 justify-center">
        <div className="max-w-md w-full mx-auto space-y-6">
          <div className="flex items-center justify-between">
            <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-brand-700">
              <ArrowLeft className="w-4 h-4" /> Home
            </Link>
            <LanguageSwitcher />
          </div>

          <div className="card p-6 sm:p-8 space-y-5">
            <div className="flex rounded-xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => { setMode("login"); setError(null); }}
                className={`flex-1 rounded-lg py-2 text-sm font-bold transition-colors ${
                  mode === "login" ? "bg-white text-brand-800 shadow-sm" : "text-slate-600"
                }`}
              >
                {t("sign_in")}
              </button>
              <button
                type="button"
                onClick={() => { setMode("register"); setError(null); }}
                className={`flex-1 rounded-lg py-2 text-sm font-bold transition-colors ${
                  mode === "register" ? "bg-white text-brand-800 shadow-sm" : "text-slate-600"
                }`}
              >
                {t("register")}
              </button>
            </div>

            <div>
              <h2 className="text-2xl font-extrabold text-slate-900">
                {mode === "login" ? t("sign_in") : "Create Farmer Account"}
              </h2>
              <p className="text-xs text-slate-500 mt-1">{t("demo_login_hint")}</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <InputField
                  label="Full Name"
                  placeholder="e.g. Rameshbhai Patel"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  minLength={2}
                />
              )}
              <InputField
                label="Email Address"
                type="email"
                placeholder="farmer@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <InputField
                label="Password"
                type="password"
                helperText={mode === "register" ? "Minimum 6 characters." : undefined}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={6}
              />
              {mode === "register" && districts.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <SelectField
                    label={t("district")}
                    value={districtId}
                    onChange={(e) => setDistrictId(Number(e.target.value))}
                    options={districts.map((d) => ({ value: d.id, label: d.name }))}
                  />
                  <InputField
                    label={t("village")}
                    placeholder="e.g. Lodhika"
                    value={village}
                    onChange={(e) => setVillage(e.target.value)}
                  />
                </div>
              )}

              {error && (
                <div className="rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-sm text-red-700">
                  {error}
                </div>
              )}

              <button type="submit" disabled={busy} className="btn-primary w-full">
                {busy ? t("loading") : mode === "login" ? t("sign_in") : "Create Account"}
              </button>
            </form>

            {mode === "login" && (
              <button type="button" onClick={fillDemo} className="btn-secondary w-full text-xs">
                Use Demo Farmer Credentials
              </button>
            )}

            <div className="text-center text-xs text-slate-500">
              Want to explore first?{" "}
              <Link to="/dashboard" className="font-bold text-brand-700 hover:underline">
                Continue as Guest
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};


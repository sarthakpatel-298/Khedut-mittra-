import React, { useState } from "react";
import { X } from "lucide-react";
import { useApp } from "../contexts/AppContext";

interface Props {
  open: boolean;
  onClose: () => void;
}

export const AuthModal: React.FC<Props> = ({ open, onClose }) => {
  const { login, register, t, lang, districts } = useApp();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("demo@khedutmitra.in");
  const [password, setPassword] = useState("Demo@2027");
  const [districtId, setDistrictId] = useState<number>(districts[0]?.id || 1);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!open) return null;

  const submit = async (e: React.FormEvent) => {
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
        });
      }
      onClose();
    } catch (err: any) {
      setError(err.message || "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="card w-full max-w-md p-6 relative">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-2 text-slate-500 hover:bg-slate-100"
          aria-label="Close"
        >
          <X className="w-5 h-5" />
        </button>

        <h2 className="text-xl font-bold text-slate-900">
          {mode === "login" ? t("sign_in") : "Create Farmer Account"}
        </h2>
        <p className="text-xs text-slate-500 mt-1">{t("demo_login_hint")}</p>

        <form onSubmit={submit} className="mt-4 space-y-4">
          {mode === "register" && (
            <div>
              <label className="label-text">Full Name</label>
              <input
                className="input-field"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                minLength={2}
                placeholder="e.g. Sureshbhai Patel"
              />
            </div>
          )}
          <div>
            <label className="label-text">Email</label>
            <input
              type="email"
              className="input-field"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="label-text">Password</label>
            <input
              type="password"
              className="input-field"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
            />
          </div>
          {mode === "register" && districts.length > 0 && (
            <div>
              <label className="label-text">{t("district")}</label>
              <select
                className="input-field"
                value={districtId}
                onChange={(e) => setDistrictId(Number(e.target.value))}
              >
                {districts.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          {error && (
            <div className="rounded-xl bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <button type="submit" disabled={busy} className="btn-primary w-full">
            {busy ? "Please wait..." : mode === "login" ? t("sign_in") : "Create Account"}
          </button>
        </form>

        <button
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError(null);
            if (mode === "login") {
              setEmail("");
              setPassword("");
            } else {
              setEmail("demo@khedutmitra.in");
              setPassword("Demo@2027");
            }
          }}
          className="mt-4 w-full text-center text-sm font-semibold text-brand-700 hover:underline"
        >
          {mode === "login" ? "New farmer? Create an account" : "Already have an account? Sign in"}
        </button>
      </div>
    </div>
  );
};


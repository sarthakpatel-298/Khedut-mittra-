import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, Trash2 } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { InputField, SelectField } from "../components/InputField";
import { EmptyState } from "../components/EmptyState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import type { AreaUnit, Lang, PriceUnit } from "../types";

export const ProfilePage: React.FC = () => {
  const {
    t,
    lang,
    setLang,
    areaUnit,
    setAreaUnit,
    priceUnit,
    setPriceUnit,
    districts,
    selectedDistrictId,
    setSelectedDistrictId,
    village,
    setVillage,
    user,
    setUser,
    farms,
    refreshFarms,
  } = useApp();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [newFarm, setNewFarm] = useState({
    name: "",
    taluka: "",
    area_value: "10",
    soil_type: "medium_black",
    water_availability: "medium",
  });

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhone(user.phone || "");
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    setError(null);
    try {
      if (user) {
        const res = await api.patch<any>("/profile", {
          full_name: fullName,
          phone: phone || null,
          village: village || null,
          preferred_lang: lang,
          preferred_area_unit: areaUnit,
          preferred_price_unit: priceUnit,
          district_id: selectedDistrictId,
        });
        setUser(res.data);
      }
      setSavedMsg(t("saved_ok"));
    } catch (err: any) {
      setError(err.message || "Could not save profile.");
    }
  };

  const handleAddFarm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user || !newFarm.name) return;
    await api.post("/farms", {
      name: newFarm.name,
      district_id: selectedDistrictId,
      taluka: newFarm.taluka || undefined,
      village: village || undefined,
      area_value: Number(newFarm.area_value),
      area_unit: areaUnit,
      soil_type: newFarm.soil_type,
      water_availability: newFarm.water_availability,
    });
    setNewFarm({ ...newFarm, name: "", taluka: "" });
    await refreshFarms();
  };

  const handleDeleteFarm = async (id: string) => {
    await api.del(`/farm-plots/${id}`);
    await refreshFarms();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_profile")}
        subtitle="Set your default village, district, language, and regional Gujarat land & price units."
        source="USER_INPUT"
      />

      <form onSubmit={handleSave} className="card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <InputField
            label="Full Name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder={user ? "" : "Sign in to sync account name"}
            disabled={!user}
          />
          <InputField
            label="Phone Number"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="98XXXXXXXX"
            disabled={!user}
          />
          <SelectField
            label={t("district")}
            value={selectedDistrictId}
            onChange={(e) => setSelectedDistrictId(Number(e.target.value))}
            options={districts.map((d) => ({ value: d.id, label: d.name }))}
            helperText="Used for default weather alerts and nearby APMC rankings."
          />
          <InputField
            label={t("village")}
            value={village}
            onChange={(e) => setVillage(e.target.value)}
            helperText="Shown on your Farmer Dashboard header."
          />
          <SelectField
            label="Preferred Language"
            value={lang}
            onChange={(e) => setLang(e.target.value as Lang)}
            options={[
              { value: "en", label: "English" },
              { value: "gu", label: "ગુજરાતી (Gujarati)" },
              { value: "hi", label: "हिंदी (Hindi)" },
            ]}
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
          <SelectField
            label="Preferred Price Display Unit"
            value={priceUnit}
            onChange={(e) => setPriceUnit(e.target.value as PriceUnit)}
            options={[
              { value: "man_20kg", label: t("unit_man") },
              { value: "quintal", label: t("unit_qtl") },
            ]}
            helperText="Saurashtra APMCs commonly quote rates per 20 kg Man (મણ)."
          />
        </div>

        {savedMsg && (
          <div className="rounded-xl bg-brand-50 border border-brand-200 px-4 py-2.5 text-sm font-semibold text-brand-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" /> {savedMsg}
          </div>
        )}
        {error && (
          <div className="rounded-xl bg-red-50 border border-red-200 px-4 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        <button type="submit" className="btn-primary">
          {t("save_changes")}
        </button>
      </form>

      {/* Saved Farms */}
      <section className="card p-6 space-y-4">
        <h2 className="text-lg font-bold text-slate-900">Saved Farms</h2>
        {!user ? (
          <EmptyState
            title="Sign in to manage saved farms"
            description={`Location and unit preferences above are saved locally even without an account. ${t("demo_login_hint")}`}
          />
        ) : (
          <>
            <form onSubmit={handleAddFarm} className="grid grid-cols-1 sm:grid-cols-5 gap-2.5 p-4 rounded-xl bg-canvas">
              <input className="input-field py-2 text-sm sm:col-span-2" placeholder="Farm name (e.g. East Borewell Plot)" value={newFarm.name} onChange={(e) => setNewFarm({ ...newFarm, name: e.target.value })} required />
              <input type="number" step="0.1" className="input-field py-2 text-sm" placeholder="Area" value={newFarm.area_value} onChange={(e) => setNewFarm({ ...newFarm, area_value: e.target.value })} required />
              <select className="input-field py-2 text-sm" value={newFarm.soil_type} onChange={(e) => setNewFarm({ ...newFarm, soil_type: e.target.value })}>
                <option value="medium_black">{t("soil_medium_black")}</option>
                <option value="deep_black">{t("soil_deep_black")}</option>
                <option value="sandy_loam">{t("soil_sandy_loam")}</option>
              </select>
              <button type="submit" className="btn-primary py-2 text-xs"><Plus className="w-4 h-4" /> Add Farm</button>
            </form>

            {farms.length === 0 ? (
              <EmptyState title="No farms added yet" description="Add your field details above for faster planning." />
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {farms.map((f) => (
                  <div key={f.id} className="rounded-xl border border-slate-200 p-4 flex items-start justify-between gap-2">
                    <div>
                      <div className="font-bold text-slate-900">{f.name}</div>
                      <div className="text-xs text-slate-600 mt-0.5">
                        {f.area_bigha_saurashtra} bigha ({f.area_acres} acres) · {f.soil_type.replace("_", " ")} · water: {f.water_availability}
                      </div>
                    </div>
                    <button onClick={() => handleDeleteFarm(f.id)} className="text-slate-400 hover:text-red-600 p-1" aria-label="Delete farm">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
};


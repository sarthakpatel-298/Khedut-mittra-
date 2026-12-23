import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getToken, setToken } from "../lib/api";
import { TRANSLATIONS } from "../lib/i18n";
import type { AreaUnit, CropItem, District, Lang, PriceUnit, UserProfile } from "../types";

export interface FarmPlot {
  id: string;
  name: string;
  district_id: number;
  taluka?: string | null;
  village?: string | null;
  area_hectares: number;
  area_acres: number;
  area_bigha_saurashtra: number;
  soil_type: string;
  water_source: string;
  water_availability: "low" | "medium" | "high";
}

interface AppContextValue {
  lang: Lang;
  setLang: (l: Lang) => void;
  areaUnit: AreaUnit;
  setAreaUnit: (u: AreaUnit) => void;
  priceUnit: PriceUnit;
  setPriceUnit: (u: PriceUnit) => void;
  t: (key: string) => string;
  districts: District[];
  crops: CropItem[];
  selectedDistrictId: number;
  setSelectedDistrictId: (id: number) => void;
  village: string;
  setVillage: (v: string) => void;
  user: UserProfile | null;
  setUser: (u: UserProfile | null) => void;
  farms: FarmPlot[];
  activeFarm: FarmPlot | null;
  refreshFarms: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_lang: Lang;
    district_id?: number;
    village?: string;
  }) => Promise<void>;
  logout: () => void;
  metaReady: boolean;
}

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Lang>(() => {
    const saved = localStorage.getItem("km_lang");
    return saved === "gu" || saved === "hi" || saved === "en" ? saved : "en";
  });
  const [areaUnit, setAreaUnitState] = useState<AreaUnit>(
    () => (localStorage.getItem("km_area_unit") as AreaUnit) || "bigha_saurashtra"
  );
  const [priceUnit, setPriceUnitState] = useState<PriceUnit>(
    () => (localStorage.getItem("km_price_unit") as PriceUnit) || "man_20kg"
  );
  const [village, setVillageState] = useState<string>(
    () => localStorage.getItem("km_village") || "Veraval (Shapar)"
  );
  const [districts, setDistricts] = useState<District[]>([]);
  const [crops, setCrops] = useState<CropItem[]>([]);
  const [selectedDistrictId, setSelectedDistrictIdState] = useState<number>(() => {
    const s = Number(localStorage.getItem("km_district_id"));
    return Number.isFinite(s) && s > 0 ? s : 1;
  });
  const [user, setUser] = useState<UserProfile | null>(null);
  const [farms, setFarms] = useState<FarmPlot[]>([]);
  const [metaReady, setMetaReady] = useState(false);

  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("km_lang", l);
    document.documentElement.lang = l;
  };
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setAreaUnit = (u: AreaUnit) => {
    setAreaUnitState(u);
    localStorage.setItem("km_area_unit", u);
  };
  const setPriceUnit = (u: PriceUnit) => {
    setPriceUnitState(u);
    localStorage.setItem("km_price_unit", u);
  };
  const setVillage = (v: string) => {
    setVillageState(v);
    localStorage.setItem("km_village", v);
  };
  const setSelectedDistrictId = (id: number) => {
    setSelectedDistrictIdState(id);
    localStorage.setItem("km_district_id", String(id));
  };

  const t = useCallback(
    (key: string) => TRANSLATIONS[lang][key] || TRANSLATIONS.en[key] || key,
    [lang]
  );

  const hydrateUserPrefs = (u: UserProfile) => {
    if (u.district_id) setSelectedDistrictId(u.district_id);
    if ((u as any).village) setVillage((u as any).village);
    if (u.preferred_area_unit) setAreaUnit(u.preferred_area_unit);
    if (u.preferred_price_unit) setPriceUnit(u.preferred_price_unit);
  };

  const refreshFarms = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setFarms([]);
      return;
    }
    try {
      const res = await api.get<FarmPlot[]>("/farm-plots");
      setFarms(res.data || []);
    } catch {
      setFarms([]);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<District[]>(`/meta/districts?lang=${lang}`),
      api.get<CropItem[]>(`/meta/crops?lang=${lang}`),
    ])
      .then(([dRes, cRes]) => {
        if (!active) return;
        setDistricts(dRes.data);
        setCrops(cRes.data);
        const rajkot = dRes.data.find((d) => d.slug === "rajkot");
        if (rajkot && !dRes.data.some((d) => d.id === selectedDistrictId)) {
          setSelectedDistrictId(rajkot.id);
        }
        setMetaReady(true);
      })
      .catch(() => {
        if (active) setMetaReady(true);
      });
    return () => {
      active = false;
    };
  }, [lang]);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    api
      .get<UserProfile>("/profile")
      .then((res) => {
        setUser(res.data);
        hydrateUserPrefs(res.data);
        refreshFarms();
      })
      .catch(() => {
        setToken(null);
        setUser(null);
        setFarms([]);
      });
  }, [refreshFarms]);

  const login = async (email: string, password: string) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>("/auth/login", {
      email,
      password,
    });
    setToken(res.data.access_token);
    setUser(res.data.user);
    hydrateUserPrefs(res.data.user);
    await refreshFarms();
  };

  const register = async (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_lang: Lang;
    district_id?: number;
    village?: string;
  }) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>("/auth/register", payload);
    setToken(res.data.access_token);
    setUser(res.data.user);
    hydrateUserPrefs(res.data.user);
    await refreshFarms();
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setFarms([]);
  };

  const activeFarm = farms.length > 0 ? farms[0] : null;

  return (
    <AppContext.Provider
      value={{
        lang,
        setLang,
        areaUnit,
        setAreaUnit,
        priceUnit,
        setPriceUnit,
        t,
        districts,
        crops,
        selectedDistrictId,
        setSelectedDistrictId,
        village,
        setVillage,
        user,
        setUser,
        farms,
        activeFarm,
        refreshFarms,
        login,
        register,
        logout,
        metaReady,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}

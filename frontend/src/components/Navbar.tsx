import React from "react";
import { Link } from "react-router-dom";
import { LogIn, LogOut, Menu, User } from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { LanguageSwitcher } from "./LanguageSwitcher";

interface NavbarProps {
  onOpenMobileMenu: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenMobileMenu }) => {
  const {
    t,
    priceUnit,
    setPriceUnit,
    user,
    logout,
    districts,
    selectedDistrictId,
    setSelectedDistrictId,
  } = useApp();

  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="flex items-center justify-between gap-2 px-4 sm:px-6 h-16">
        <div className="flex items-center gap-2 min-w-0">
          <button
            onClick={onOpenMobileMenu}
            className="lg:hidden rounded-xl p-2 text-slate-700 hover:bg-slate-100"
            aria-label="Open menu"
          >
            <Menu className="w-6 h-6" />
          </button>
          <Link to="/dashboard" className="lg:hidden font-bold text-brand-800 text-lg truncate">
            {t("brand")}
          </Link>
          {districts.length > 0 && (
            <select
              value={selectedDistrictId}
              onChange={(e) => setSelectedDistrictId(Number(e.target.value))}
              aria-label={t("district")}
              className="hidden sm:block rounded-xl border border-slate-200 bg-canvas px-3 py-1.5 text-sm font-semibold text-slate-700 focus:border-brand-600 focus:outline-none min-h-[38px]"
            >
              {districts.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          )}
          <button
            type="button"
            onClick={() => setPriceUnit(priceUnit === "man_20kg" ? "quintal" : "man_20kg")}
            className="hidden md:inline-flex items-center rounded-xl border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-800 hover:bg-brand-100 min-h-[36px]"
            title="Switch price display unit"
          >
            {priceUnit === "man_20kg" ? t("unit_man") : t("unit_qtl")}
          </button>
        </div>

        <div className="flex items-center gap-2">
          <LanguageSwitcher />
          {user ? (
            <div className="flex items-center gap-1.5">
              <Link
                to="/profile"
                className="hidden sm:inline-flex items-center gap-1.5 rounded-xl bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-800 hover:bg-brand-100 min-h-[38px]"
              >
                <User className="w-3.5 h-3.5" />
                {user.full_name.split(" ")[0]}
              </Link>
              <button
                onClick={logout}
                className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 min-h-[38px] min-w-[38px] flex items-center justify-center"
                title={t("sign_out")}
                aria-label={t("sign_out")}
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 rounded-xl bg-brand-700 px-3.5 py-2 text-xs sm:text-sm font-semibold text-white hover:bg-brand-800 min-h-[40px]"
            >
              <LogIn className="w-4 h-4" />
              <span className="hidden sm:inline">{t("sign_in")}</span>
            </Link>
          )}
        </div>
      </div>
    </header>
  );
};


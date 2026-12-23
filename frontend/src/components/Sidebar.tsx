import React from "react";
import { NavLink } from "react-router-dom";
import {
  BookOpen,
  Bot,
  Calculator,
  ChevronLeft,
  ChevronRight,
  CloudLightning,
  Landmark,
  LayoutDashboard,
  Leaf,
  Settings,
  ShieldCheck,
  Sprout,
  Store,
  TrendingUp,
  X,
} from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { KhedutMark } from "./BrandArt";

export const NAV_ITEMS = [
  { to: "/dashboard", key: "nav_dashboard", icon: LayoutDashboard },
  { to: "/assistant", key: "nav_assistant", icon: Bot },
  { to: "/crop-planner", key: "nav_planner", icon: Sprout },
  { to: "/market-prices", key: "nav_market", icon: TrendingUp },
  { to: "/crop-health", key: "nav_health", icon: Leaf },
  { to: "/economics", key: "nav_economics", icon: Calculator },
  { to: "/smart-selling", key: "nav_selling", icon: Store },
  { to: "/risk-alerts", key: "nav_risk", icon: CloudLightning },
  { to: "/resources", key: "nav_resources", icon: BookOpen },
  { to: "/schemes", key: "nav_schemes", icon: Landmark },
  { to: "/profile", key: "nav_profile", icon: Settings },
  { to: "/transparency", key: "nav_transparency", icon: ShieldCheck },
];

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) => {
  const { t } = useApp();

  const renderLinks = (isCollapsed: boolean, onClickLink?: () => void) => (
    <nav className="flex-1 overflow-y-auto px-2.5 py-4 space-y-1">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onClickLink}
            title={isCollapsed ? t(item.key) : undefined}
            className={({ isActive }) =>
              `flex items-center ${isCollapsed ? "justify-center px-2" : "gap-3 px-3.5"} rounded-xl py-2.5 text-sm font-medium transition-colors min-h-[44px] ${
                isActive
                  ? "bg-white text-brand-800 shadow-sm font-semibold"
                  : "text-emerald-50 hover:bg-white/10"
              }`
            }
          >
            <Icon className="w-5 h-5 shrink-0" />
            {!isCollapsed && <span className="truncate">{t(item.key)}</span>}
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden lg:flex lg:flex-col lg:fixed lg:inset-y-0 bg-brand-800 text-white shadow-elevated transition-all duration-200 z-40 ${
          collapsed ? "lg:w-20" : "lg:w-64"
        }`}
      >
        <div className={`flex items-center ${collapsed ? "justify-center px-2" : "justify-between px-4"} py-4 border-b border-white/10 h-16`}>
          <NavLink to="/" className="flex items-center gap-2.5 min-w-0">
            <KhedutMark className="w-10 h-10 text-emerald-100 shrink-0" />
            {!collapsed && (
              <div className="truncate">
                <div className="font-bold text-base leading-tight">{t("brand")}</div>
                <div className="text-[11px] text-emerald-200 truncate">Saurashtra, Gujarat</div>
              </div>
            )}
          </NavLink>
        </div>

        {renderLinks(collapsed)}

        <button
          type="button"
          onClick={onToggleCollapse}
          className="m-2.5 flex items-center justify-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 px-3 py-2.5 text-xs font-semibold text-emerald-50 min-h-[40px]"
          aria-label={collapsed ? t("expand_sidebar") : t("collapse_sidebar")}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <><ChevronLeft className="w-4 h-4" /><span>{t("collapse_sidebar")}</span></>}
        </button>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/50" onClick={onCloseMobile} />
          <div className="relative w-72 max-w-[84vw] bg-brand-800 text-white h-full flex flex-col shadow-xl z-10">
            <div className="flex items-center justify-between px-4 h-16 border-b border-white/10">
              <NavLink to="/" onClick={onCloseMobile} className="flex items-center gap-2.5">
                <Sprout className="w-6 h-6 text-emerald-200" />
                <span className="font-bold text-lg">{t("brand")}</span>
              </NavLink>
              <button onClick={onCloseMobile} className="p-2 rounded-lg hover:bg-white/10" aria-label="Close menu">
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderLinks(false, onCloseMobile)}
          </div>
        </div>
      )}
    </>
  );
};


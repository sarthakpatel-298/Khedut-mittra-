import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import { LayoutDashboard, Leaf, Sprout, Store, TrendingUp } from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { Navbar } from "./Navbar";
import { Sidebar } from "./Sidebar";

const MOBILE_TABS = [
  { to: "/dashboard", key: "nav_dashboard", icon: LayoutDashboard },
  { to: "/crop-planner", key: "nav_planner", icon: Sprout },
  { to: "/market-prices", key: "nav_market", icon: TrendingUp },
  { to: "/crop-health", key: "nav_health", icon: Leaf },
  { to: "/smart-selling", key: "nav_selling", icon: Store },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { t } = useApp();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-canvas">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-xl focus:bg-brand-800 focus:px-4 focus:py-2.5 focus:text-sm focus:font-bold focus:text-white focus:shadow-lg"
      >
        Skip to main content
      </a>
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((c) => !c)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div
        className={`flex-1 flex flex-col min-w-0 transition-all duration-200 ${
          collapsed ? "lg:pl-20" : "lg:pl-64"
        }`}
      >
        <Navbar onOpenMobileMenu={() => setMobileOpen(true)} />
        <main
          id="main-content"
          className="flex-1 px-4 sm:px-6 lg:px-8 py-6 pb-24 lg:pb-10 max-w-7xl w-full mx-auto"
        >
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-slate-200 grid grid-cols-5 h-16">
        {MOBILE_TABS.map((tab) => {
          const Icon = tab.icon;
          return (
            <NavLink
              key={tab.to}
              to={tab.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center gap-0.5 text-[11px] font-semibold ${
                  isActive ? "text-brand-700" : "text-slate-500"
                }`
              }
            >
              <Icon className="w-5 h-5" />
              <span className="truncate max-w-[68px]">{t(tab.key)}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
};

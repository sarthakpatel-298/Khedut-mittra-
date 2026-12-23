import React from "react";

interface DashboardCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: React.ReactNode;
  accent?: "green" | "light" | "amber" | "neutral" | "red";
  onClick?: () => void;
}

const ACCENT_MAP = {
  green: "bg-brand-50 text-brand-700",
  light: "bg-emerald-50 text-emerald-700",
  amber: "bg-harvest-100 text-earth-700",
  neutral: "bg-slate-100 text-slate-700",
  red: "bg-red-50 text-red-700",
};

export const DashboardCard: React.FC<DashboardCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accent = "green",
  onClick,
}) => {
  const Tag = onClick ? "button" : "div";
  return (
    <Tag
      onClick={onClick}
      className={`card p-4 sm:p-5 text-left w-full ${
        onClick ? "hover:border-brand-300 hover:shadow-elevated transition-all cursor-pointer" : ""
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 truncate">
            {title}
          </div>
          <div className="mt-1.5 text-2xl font-extrabold text-slate-900 truncate tabular-nums">
            {value}
          </div>
          {subtitle && (
            <div className="mt-1 text-xs text-slate-600 truncate">{subtitle}</div>
          )}
        </div>
        {icon && (
          <div className={`rounded-xl p-2.5 shrink-0 ${ACCENT_MAP[accent]}`}>
            {icon}
          </div>
        )}
      </div>
    </Tag>
  );
};


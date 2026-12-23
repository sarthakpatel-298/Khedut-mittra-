import React from "react";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";

interface AlertCardProps {
  title: string;
  message: string;
  action?: string;
  metric?: string;
  severity: "info" | "advisory" | "warning" | "critical";
  onClick?: () => void;
}

export const AlertCard: React.FC<AlertCardProps> = ({
  title,
  message,
  action,
  metric,
  severity,
  onClick,
}) => {
  const styleMap = {
    critical: { border: "border-l-red-600", icon: <AlertTriangle className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />, pill: "bg-red-50 text-red-800" },
    warning: { border: "border-l-red-500", icon: <AlertTriangle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />, pill: "bg-red-50 text-red-700" },
    advisory: { border: "border-l-amber-500", icon: <Info className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />, pill: "bg-amber-50 text-amber-800" },
    info: { border: "border-l-brand-600", icon: <CheckCircle2 className="w-5 h-5 text-brand-600 shrink-0 mt-0.5" />, pill: "bg-brand-50 text-brand-800" },
  };
  const cfg = styleMap[severity] || styleMap.info;

  return (
    <div
      onClick={onClick}
      className={`card p-4 border-l-4 ${cfg.border} ${onClick ? "cursor-pointer hover:shadow-elevated transition-shadow" : ""}`}
    >
      <div className="flex items-start gap-3">
        {cfg.icon}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-bold text-slate-900">{title}</h3>
            {metric && (
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${cfg.pill}`}>
                {metric}
              </span>
            )}
          </div>
          <p className="text-sm text-slate-600 mt-1">{message}</p>
          {action && (
            <p className="text-xs font-semibold text-brand-800 mt-2">Action: {action}</p>
          )}
        </div>
      </div>
    </div>
  );
};


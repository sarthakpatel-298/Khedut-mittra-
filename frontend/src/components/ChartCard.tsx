import React from "react";
import { DataProvenanceBadge } from "./DataProvenanceBadge";
import type { DataSourceType } from "../types";

interface ChartCardProps {
  title: string;
  subtitle?: string;
  source?: DataSourceType;
  modelVersion?: string | null;
  action?: React.ReactNode;
  children: React.ReactNode;
  heightClass?: string;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  source,
  modelVersion,
  action,
  children,
  heightClass = "h-[280px]",
}) => (
  <section className="card p-5">
    <div className="flex flex-wrap items-start justify-between gap-2 mb-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-bold text-slate-900">{title}</h2>
          {source && <DataProvenanceBadge source={source} modelVersion={modelVersion} compact />}
        </div>
        {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
      </div>
      {action}
    </div>
    <div className={`w-full ${heightClass}`}>{children}</div>
  </section>
);


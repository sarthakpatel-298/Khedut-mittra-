import React from "react";
import { DataProvenanceBadge } from "./DataProvenanceBadge";
import type { DataSourceType } from "../types";

interface Props {
  title: string;
  subtitle?: string;
  source?: DataSourceType;
  asOf?: string;
  modelVersion?: string | null;
  right?: React.ReactNode;
}

export const PageHeader: React.FC<Props> = ({
  title,
  subtitle,
  source,
  asOf,
  modelVersion,
  right,
}) => (
  <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 mb-6">
    <div>
      <div className="flex flex-wrap items-center gap-2.5">
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
          {title}
        </h1>
        {source && (
          <DataProvenanceBadge source={source} asOf={asOf} modelVersion={modelVersion} />
        )}
      </div>
      {subtitle && <p className="mt-1 text-sm sm:text-base text-slate-600">{subtitle}</p>}
    </div>
    {right && <div className="flex items-center gap-2 flex-wrap">{right}</div>}
  </div>
);


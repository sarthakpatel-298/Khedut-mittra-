import React from "react";
import { Loader2 } from "lucide-react";

export const LoadingState: React.FC<{ message?: string; rows?: number }> = ({
  message = "Loading...",
  rows = 3,
}) => (
  <div className="space-y-4" aria-busy="true" aria-live="polite">
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="card p-5 space-y-3 animate-pulse">
          <div className="flex items-center justify-between">
            <div className="h-3 w-24 rounded-full bg-slate-200" />
            <div className="h-8 w-8 rounded-xl bg-brand-100" />
          </div>
          <div className="h-7 w-32 rounded-lg bg-slate-200" />
          <div className="h-3 w-40 rounded-full bg-slate-100" />
        </div>
      ))}
    </div>
    <div className="flex items-center justify-center gap-2 text-xs font-semibold text-slate-500">
      <Loader2 className="w-4 h-4 text-brand-700 animate-spin" />
      <span>{message}</span>
    </div>
  </div>
);

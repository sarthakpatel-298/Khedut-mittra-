import React from "react";
import { Inbox } from "lucide-react";

interface EmptyStateProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ title, description, action }) => (
  <div className="card p-8 flex flex-col items-center justify-center text-center gap-2">
    <div className="rounded-2xl bg-brand-50 p-3 text-brand-700 mb-1">
      <Inbox className="w-6 h-6" />
    </div>
    <h3 className="font-bold text-slate-900">{title}</h3>
    {description && <p className="text-sm text-slate-500 max-w-md">{description}</p>}
    {action && <div className="mt-2">{action}</div>}
  </div>
);


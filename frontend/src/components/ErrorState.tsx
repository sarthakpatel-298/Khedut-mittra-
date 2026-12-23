import React from "react";
import { AlertCircle, RotateCcw } from "lucide-react";

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = "Unable to load information",
  message,
  onRetry,
  retryLabel = "Retry",
}) => (
  <div
    role="alert"
    className="card p-6 border border-red-200 bg-red-50/60 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
  >
    <div className="flex items-start gap-3">
      <div className="rounded-xl bg-red-100 p-2.5 text-red-700 shrink-0">
        <AlertCircle className="w-5 h-5" />
      </div>
      <div>
        <h3 className="font-bold text-red-900">{title}</h3>
        <p className="text-sm text-red-800/90 mt-0.5">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button onClick={onRetry} className="btn-secondary border-red-200 text-red-800 hover:bg-red-100 shrink-0">
        <RotateCcw className="w-4 h-4" /> {retryLabel}
      </button>
    )}
  </div>
);


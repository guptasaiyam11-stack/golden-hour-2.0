import React from 'react';
import { AlertCircle } from 'lucide-react';

export default function ErrorAlert({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 p-4 flex items-start justify-between gap-3 text-sm text-red-800">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
        <div>
          <p className="font-semibold">Operation Error</p>
          <p className="mt-0.5 text-red-700">{message}</p>
        </div>
      </div>
      {onRetry && <button type="button" onClick={onRetry} className="gh-btn-secondary text-xs shrink-0">Retry</button>}
    </div>
  );
}

import React from 'react';
import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ label = 'Loading live coordination data...' }) {
  return (
    <div className="flex items-center justify-center gap-3 py-10 text-slate-500 text-sm">
      <Loader2 className="w-5 h-5 animate-spin text-blue-700" />
      <span>{label}</span>
    </div>
  );
}

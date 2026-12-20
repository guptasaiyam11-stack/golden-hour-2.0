import React from 'react';

export default function AnalyticsCard({ title, value, subtitle, icon: Icon, tone = 'navy' }) {
  const tones = { navy: 'bg-blue-50 text-blue-700', red: 'bg-red-50 text-red-700', green: 'bg-emerald-50 text-emerald-700', orange: 'bg-orange-50 text-orange-700' };
  return (
    <div className="gh-panel p-5 flex items-start justify-between gap-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</p>
        <p className="mt-2 text-3xl font-bold text-slate-900">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {Icon && <div className={`p-3 rounded-xl ${tones[tone] || tones.navy}`}><Icon className="w-5 h-5" /></div>}
    </div>
  );
}

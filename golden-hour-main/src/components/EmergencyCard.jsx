import React from 'react';
import { Link } from 'react-router-dom';
import { Ambulance, ArrowRight, Clock, MapPin } from 'lucide-react';
import StatusBadge from './StatusBadge';
import { CATEGORY_LABELS, formatDateTime } from '../utils/formatters';

export default function EmergencyCard({ emergency }) {
  const counts = emergency.referral_counts || {};
  return (
    <div className="gh-panel p-4 hover:border-blue-300 transition flex flex-col justify-between gap-3">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs font-bold text-blue-800 bg-blue-50 px-2 py-0.5 rounded">{emergency.emergency_id}</span>
            <StatusBadge status={emergency.priority} />
          </div>
          <StatusBadge status={emergency.status} />
        </div>
        <h3 className="mt-2 font-bold text-slate-900 text-sm">
          {emergency.patient_name}{' '}
          {emergency.age !== null && emergency.age !== undefined ? <span className="text-slate-500 font-normal">({emergency.age} yrs)</span> : null}
        </h3>
        <p className="text-xs font-medium text-blue-700 mt-0.5">{CATEGORY_LABELS[emergency.category] || emergency.category}</p>
        <p className="mt-1.5 text-xs text-slate-600 line-clamp-2">{emergency.description}</p>
      </div>
      <div className="space-y-2 pt-2 border-t border-slate-100 text-xs text-slate-500">
        <div className="flex items-center gap-1.5">
          <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          <span className="truncate">{emergency.ambulance_location}</span>
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1"><Ambulance className="w-3.5 h-3.5 text-slate-400" />{emergency.ambulance_unit || 'AMB-01'}</span>
          <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5 text-slate-400" />{formatDateTime(emergency.created_at)}</span>
        </div>
        {counts.total > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold">{counts.accepted || 0} Accepted</span>
            <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-700 font-semibold">{counts.pending || 0} Pending</span>
            <span className="px-2 py-0.5 rounded bg-red-50 text-red-700 font-semibold">{counts.rejected || 0} Rejected</span>
            {counts.timed_out > 0 && <span className="px-2 py-0.5 rounded bg-orange-50 text-orange-800 font-semibold">{counts.timed_out} Timed Out</span>}
          </div>
        )}
        <div className="pt-1 flex justify-end">
          <Link to={`/emergencies/${emergency.emergency_id}`} className="inline-flex items-center gap-1 text-blue-700 hover:text-blue-900 font-semibold">
            Inspect Case <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}

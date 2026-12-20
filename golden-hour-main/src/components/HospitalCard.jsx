import React from 'react';
import { Link } from 'react-router-dom';
import { BedDouble, Clock, MapPin, Navigation } from 'lucide-react';
import StatusBadge from './StatusBadge';
import { FACILITY_LABELS } from '../utils/formatters';

export default function HospitalCard({ hospital, selected, onToggleSelect, actionButton }) {
  return (
    <div className={`gh-panel p-4 transition ${selected ? 'ring-2 ring-blue-600 border-blue-500 bg-blue-50/30' : 'hover:border-slate-300'}`}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <Link to={`/hospitals/${hospital.hospital_id}`} className="font-bold text-slate-900 text-sm hover:text-blue-700">{hospital.name}</Link>
            <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">Simulated</span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5 flex items-center gap-1"><MapPin className="w-3.5 h-3.5 shrink-0" />{hospital.address}</p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <StatusBadge status={hospital.status} />
          {hospital.referral_status && <StatusBadge status={hospital.referral_status} />}
        </div>
      </div>
      <div className="mt-3 grid grid-cols-3 gap-2 text-xs bg-slate-50 rounded-lg p-2.5 border border-slate-100">
        <div className="flex items-center gap-1.5"><Navigation className="w-3.5 h-3.5 text-blue-600" /><span><strong>{hospital.distance_km ?? '—'}</strong> km</span></div>
        <div className="flex items-center gap-1.5"><Clock className="w-3.5 h-3.5 text-orange-600" /><span>~<strong>{hospital.eta_minutes ?? '—'}</strong> min</span></div>
        <div className="flex items-center gap-1.5"><BedDouble className="w-3.5 h-3.5 text-emerald-600" /><span>ER: <strong>{hospital.emergency_beds}</strong> / ICU: <strong>{hospital.icu_beds}</strong></span></div>
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1">
        {(hospital.facilities || []).map((fac) => (
          <span key={fac} className="text-[11px] px-2 py-0.5 rounded bg-blue-50 text-blue-800 border border-blue-100 font-medium">
            {FACILITY_LABELS[fac] || fac}
          </span>
        ))}
      </div>
      {(onToggleSelect || actionButton) && (
        <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2">
          {onToggleSelect ? (
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
              <input type="checkbox" checked={Boolean(selected)} onChange={() => onToggleSelect(hospital.hospital_id)} className="rounded border-slate-300 text-blue-700 focus:ring-blue-600" />
              Include in Parallel Referral
            </label>
          ) : <span className="text-[11px] text-slate-400">Hospital-reported demo data</span>}
          {actionButton}
        </div>
      )}
    </div>
  );
}

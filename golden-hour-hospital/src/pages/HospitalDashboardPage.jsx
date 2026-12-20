import React from 'react';
import { Link } from 'react-router-dom';
import { Ambulance, BedDouble, CheckCircle2, Clock, CloudFog, Inbox, RefreshCw, XCircle } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import StatCard from '../components/StatCard';
import StatusBadge from '../components/StatusBadge';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';
import { formatDateTime } from '../utils/formatters';

export default function HospitalDashboardPage() {
  const { user } = useHospitalAuth();
  const hid = user?.hospital_id;

  const { data: profile, error: err1, refresh: ref1 } = usePolling(() => hospitalApi.getHospitalProfile(hid), 6000, [hid]);
  const { data: analytics, error: err2, refresh: ref2 } = usePolling(() => hospitalApi.getMyAnalytics(), 6000, [hid]);
  const { data: weather } = usePolling(() => hospitalApi.getWeather().catch(() => null), 0, []);

  const hospital = profile?.hospital;
  const summary = analytics?.summary || {};

  const refreshAll = () => { ref1(); ref2(); };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900">{hospital?.name || 'Hospital Dashboard'}</h1>
            {hospital && <StatusBadge status={hospital.status} />}
          </div>
          <p className="text-sm text-slate-600 mt-0.5">{hospital?.address}</p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={refreshAll} className="hp-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
          <Link to="/inbox" className="hp-btn-danger"><Inbox className="w-4 h-4" /> Referral Inbox ({summary.pending_referrals ?? 0} Pending)</Link>
        </div>
      </div>

      {weather && (weather.fog_reported_by_source || weather.cold_wave_advisory) && (
        <div className="rounded-xl bg-orange-50 border border-orange-300 p-3.5 text-xs text-orange-950 flex items-start gap-2.5">
          <CloudFog className="w-5 h-5 text-orange-600 shrink-0 mt-0.5" />
          <div>
            <strong>Winter Fog &amp; Cold-Wave Intake Advisory ({weather.is_demo_data ? 'Simulated Sample Weather' : 'Open-Meteo Live'}):</strong>{' '}
            {weather.condition} ({weather.temperature_c}°C, visibility ~{Math.round(weather.visibility_meters)}m). Prepare warming bays &amp; expect delayed ambulance arrivals ({weather.suggested_eta_factor}x ETA factor).
          </div>
        </div>
      )}
      <ErrorAlert message={err1 || err2} onRetry={refreshAll} />

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Incoming Referrals" value={summary.total_referrals ?? 0} subtitle={`${summary.pending_referrals ?? 0} pending action`} icon={Inbox} tone="teal" />
        <StatCard title="Accepted Referrals" value={summary.accepted_referrals ?? 0} subtitle="Confirmed by this desk" icon={CheckCircle2} tone="green" />
        <StatCard title="Rejected / Timed Out" value={`${summary.rejected_referrals ?? 0} / ${summary.timed_out_referrals ?? 0}`} subtitle="Escalated to backups" icon={XCircle} tone="red" />
        <StatCard title="Avg Response Time" value={`${summary.average_response_seconds ?? 0}s`} subtitle="From arrival to decision" icon={Clock} tone="orange" />
      </div>

      {hospital && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="hp-panel p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-slate-900 flex items-center gap-2"><BedDouble className="w-5 h-5 text-teal-700" /> Current Reported Availability</h2>
              <Link to="/availability" className="text-xs font-bold text-teal-700 hover:underline">Edit Capacity →</Link>
            </div>
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-3 rounded-lg bg-teal-50 border border-teal-100"><p className="text-xs text-slate-600">ER Beds</p><p className="text-2xl font-bold text-teal-900">{hospital.emergency_beds}</p></div>
              <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-100"><p className="text-xs text-slate-600">ICU Beds</p><p className="text-2xl font-bold text-emerald-900">{hospital.icu_beds}</p></div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-600">Prep State</p><p className="text-sm font-bold text-slate-900 mt-1">{hospital.preparation_status}</p></div>
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-600 mb-2">Specialist Availability (Hospital-Reported Demo)</p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {Object.entries(hospital.specialist_availability || {}).map(([spec, ok]) => (
                  <div key={spec} className="flex justify-between p-2 rounded bg-slate-50 border border-slate-100">
                    <span>{spec.replace(/_/g, ' ')}</span>
                    <span className={ok ? 'text-emerald-700 font-bold' : 'text-slate-400'}>{ok ? 'On Duty' : 'Off'}</span>
                  </div>
                ))}
              </div>
            </div>
            <p className="text-[11px] text-slate-400">Last updated: {formatDateTime(hospital.last_updated)}</p>
          </div>

          <div className="hp-panel p-5 space-y-4">
            <h2 className="font-bold text-slate-900 flex items-center gap-2"><Ambulance className="w-5 h-5 text-red-600" /> Quick Operational Actions</h2>
            <p className="text-xs text-slate-600">
              All actions update the shared backend immediately and are reflected live on Website 1 (Main Emergency Platform).
            </p>
            <div className="grid sm:grid-cols-2 gap-3">
              <Link to="/inbox" className="p-4 rounded-xl border border-slate-200 hover:border-teal-600 bg-slate-50 space-y-1">
                <p className="font-bold text-sm text-slate-900">Manage Referrals</p>
                <p className="text-xs text-slate-600">Accept, reject, or clarify incoming emergencies.</p>
              </Link>
              <Link to="/availability" className="p-4 rounded-xl border border-slate-200 hover:border-teal-600 bg-slate-50 space-y-1">
                <p className="font-bold text-sm text-slate-900">Update Beds &amp; Services</p>
                <p className="text-xs text-slate-600">Adjust ER, ICU, specialists &amp; status.</p>
              </Link>
              <Link to="/ambulances" className="p-4 rounded-xl border border-slate-200 hover:border-teal-600 bg-slate-50 space-y-1">
                <p className="font-bold text-sm text-slate-900">Track Ambulances</p>
                <p className="text-xs text-slate-600">Monitor incoming ambulance locations &amp; ETA.</p>
              </Link>
              <Link to="/handovers" className="p-4 rounded-xl border border-slate-200 hover:border-teal-600 bg-slate-50 space-y-1">
                <p className="font-bold text-sm text-slate-900">Confirm Handovers</p>
                <p className="text-xs text-slate-600">Prepare bay &amp; mark patients received.</p>
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

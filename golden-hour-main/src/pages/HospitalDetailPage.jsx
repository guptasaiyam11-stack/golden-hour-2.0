import React from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, BedDouble, MapPin, Phone } from 'lucide-react';
import DataTable from '../components/DataTable';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import MapPanel from '../components/MapPanel';
import StatusBadge from '../components/StatusBadge';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';
import { FACILITY_LABELS, formatDateTime } from '../utils/formatters';

export default function HospitalDetailPage() {
  const { hospitalId } = useParams();
  const { data, loading, error, refresh } = usePolling(() => api.getHospital(hospitalId), 10000, [hospitalId]);
  if (loading && !data) return <LoadingSpinner />;
  if (error) return <ErrorAlert message={error} onRetry={refresh} />;
  const h = data?.hospital;
  const referrals = data?.referrals || [];
  if (!h) return <ErrorAlert message="Hospital not found." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/map" className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:underline"><ArrowLeft className="w-3.5 h-3.5" /> Back to Map & Hospitals</Link>
          <div className="flex items-center gap-2 mt-1"><h1 className="text-2xl font-bold text-slate-900">{h.name}</h1><StatusBadge status={h.status} /></div>
          <p className="text-sm text-slate-600 flex items-center gap-1.5 mt-1"><MapPin className="w-4 h-4 text-slate-400" /> {h.address} &bull; <Phone className="w-4 h-4 text-slate-400" /> {h.phone}</p>
        </div>
        <span className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900">Simulated Hospital Demonstration Data</span>
      </div>
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="gh-panel p-5 space-y-4">
          <h2 className="font-bold text-slate-900 flex items-center gap-2"><BedDouble className="w-4 h-4 text-blue-700" /> Reported Capacity & Facilities</h2>
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="p-3 rounded-lg bg-blue-50 border border-blue-100"><p className="text-xs text-slate-600">Emergency Beds</p><p className="text-2xl font-bold text-blue-900">{h.emergency_beds}</p></div>
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-100"><p className="text-xs text-slate-600">ICU Beds</p><p className="text-2xl font-bold text-emerald-900">{h.icu_beds}</p></div>
          </div>
          <div className="flex flex-wrap gap-1.5">{(h.facilities || []).map((f) => <span key={f} className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">{FACILITY_LABELS[f] || f}</span>)}</div>
          <p className="text-[11px] text-slate-500">Last updated: {formatDateTime(h.last_updated)}</p>
        </div>
        <div className="lg:col-span-2 gh-panel p-4 space-y-2"><h2 className="font-bold text-slate-900">Hospital Location</h2><MapPanel center={[h.latitude, h.longitude]} zoom={13} hospitals={[h]} heightClass="h-80" /></div>
      </div>
      <DataTable
        rows={referrals}
        emptyMessage="No referral history visible for this hospital under your current role."
        columns={[
          { key: 'referral_id', header: 'Referral ID', render: (r) => <span className="font-mono text-xs font-bold">{r.referral_id}</span> },
          { key: 'emergency_id', header: 'Emergency', render: (r) => <Link to={`/emergencies/${r.emergency_id}`} className="text-blue-700 font-semibold hover:underline">{r.emergency_id}</Link> },
          { key: 'referral_status', header: 'Status', render: (r) => <StatusBadge status={r.referral_status} /> },
          { key: 'created_at', header: 'Received', render: (r) => formatDateTime(r.created_at) },
          { key: 'response_at', header: 'Responded', render: (r) => formatDateTime(r.response_at) },
        ]}
      />
    </div>
  );
}

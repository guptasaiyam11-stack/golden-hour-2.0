import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Building2, Clock, HeartHandshake, Lock, Search } from 'lucide-react';
import DemoBanner from '../components/DemoBanner';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import MapPanel from '../components/MapPanel';
import StatusBadge from '../components/StatusBadge';
import { api } from '../services/api';
import { extractApiError, formatDateTime } from '../utils/formatters';

export default function FamilyTrackingPage() {
  const { token: urlToken } = useParams();
  const navigate = useNavigate();
  const [inputToken, setInputToken] = useState(urlToken || '');
  const [tracking, setTracking] = useState(null);
  const [loading, setLoading] = useState(Boolean(urlToken));
  const [error, setError] = useState('');

  const fetchToken = async (tok) => {
    if (!tok) return;
    setLoading(true); setError('');
    try { setTracking(await api.getTrackingStatus(tok)); } catch (err) { setTracking(null); setError(extractApiError(err)); } finally { setLoading(false); }
  };

  useEffect(() => {
    if (urlToken) {
      setInputToken(urlToken);
      fetchToken(urlToken);
      const id = setInterval(() => fetchToken(urlToken), 8000);
      return () => clearInterval(id);
    }
    return undefined;
  }, [urlToken]);

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <DemoBanner />
      <header className="bg-navy-900 text-white px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2.5"><HeartHandshake className="w-6 h-6 text-red-400" /><div><h1 className="font-bold">Golden Hour 2.0 – Family Status Tracker</h1><p className="text-xs text-sky-300">Secure, time-limited emergency coordination status</p></div></div>
        <Link to="/" className="text-xs font-semibold text-sky-300 hover:text-white">Home</Link>
      </header>
      <main className="max-w-4xl w-full mx-auto p-6 space-y-6 flex-1">
        <form onSubmit={(e) => { e.preventDefault(); if (inputToken.trim()) navigate(`/track/${encodeURIComponent(inputToken.trim())}`); }} className="gh-panel p-4 flex flex-wrap gap-3 items-center">
          <Lock className="w-5 h-5 text-blue-700 shrink-0" />
          <input type="text" className="gh-input flex-1 font-mono text-xs" placeholder="Paste secure family tracking token..." value={inputToken} onChange={(e) => setInputToken(e.target.value)} />
          <button type="submit" className="gh-btn-primary"><Search className="w-4 h-4" /> Track Status</button>
        </form>
        <ErrorAlert message={error} />
        {loading && <LoadingSpinner label="Validating secure tracking token..." />}
        {tracking && (
          <div className="gh-panel p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2"><StatusBadge status={tracking.emergency_status} /><StatusBadge status={tracking.priority} /></div>
              <span className="text-xs text-slate-500">Link expires: {formatDateTime(tracking.expires_at_iso)}</span>
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <p className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5"><Building2 className="w-4 h-4 text-blue-700" /> Destination Hospital</p>
                {tracking.selected_hospital ? (<><p className="font-bold text-slate-900">{tracking.selected_hospital.name}</p><p className="text-xs text-slate-600">{tracking.selected_hospital.address}</p></>) : <p className="text-sm font-medium text-amber-800">Coordinating with hospitals...</p>}
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <p className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5"><Clock className="w-4 h-4 text-orange-600" /> Arrival & Handover</p>
                <p className="text-2xl font-bold text-slate-900">{tracking.estimated_arrival_minutes ? `~${tracking.estimated_arrival_minutes} min` : 'Pending Selection'}</p>
                <p className="text-xs text-slate-600">Handover: <strong>{tracking.handover_status}</strong></p>
              </div>
            </div>
            {(tracking.ambulance || tracking.selected_hospital) && (
              <MapPanel ambulances={tracking.ambulance ? [tracking.ambulance] : []} hospitals={tracking.selected_hospital ? [tracking.selected_hospital] : []} selectedHospitalId={tracking.selected_hospital?.hospital_id} heightClass="h-64" />
            )}
            <div className="space-y-2">{(tracking.family_updates || []).map((u, i) => <div key={i} className="flex items-start gap-3 text-xs p-2.5 rounded-lg bg-slate-50 border border-slate-100"><span className="font-mono text-slate-400 shrink-0">{formatDateTime(u.timestamp)}</span><span>{u.message}</span></div>)}</div>
            <p className="text-[11px] text-slate-500 border-t border-slate-100 pt-3">{tracking.privacy_notice}</p>
          </div>
        )}
      </main>
    </div>
  );
}

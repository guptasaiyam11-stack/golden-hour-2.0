import React, { useState } from 'react';
import { Ambulance, CheckCircle2, Clock, MapPin, Navigation, RefreshCw } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import StatusBadge from '../components/StatusBadge';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';
import { extractApiError } from '../utils/formatters';

export default function IncomingAmbulancesPage() {
  const { user, pushToast } = useHospitalAuth();
  const { data, loading, error, refresh } = usePolling(() => hospitalApi.getMyReferrals(), 5000, [user?.hospital_id]);
  const { data: fleetData, refresh: refreshFleet } = usePolling(() => hospitalApi.listAmbulances().catch(() => ({ ambulances: [] })), 10000, []);
  const [busyId, setBusyId] = useState('');
  const [actionErr, setActionErr] = useState('');

  const active = (data?.referrals || []).filter((r) => ['ACCEPTED', 'SELECTED'].includes(r.referral_status));
  const fleet = fleetData?.ambulances || [];

  const handleAssign = async (emergencyId) => {
    setBusyId(`assign-${emergencyId}`); setActionErr('');
    try {
      const res = await hospitalApi.assignAmbulance(emergencyId, {});
      pushToast(`Simulated ambulance ${res.ambulance.ambulance_id} dispatched (ETA ~${res.ambulance.eta_minutes}m).`, 'success');
      refresh(); refreshFleet();
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  const handleStatus = async (emergencyId, status) => {
    setBusyId(`st-${emergencyId}-${status}`); setActionErr('');
    try {
      await hospitalApi.updateEmergencyStatus(emergencyId, { status });
      pushToast(`Emergency ${emergencyId} marked ${status} (synced to Main Website).`, 'success');
      refresh(); refreshFleet();
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Incoming Ambulance Tracking &amp; Dispatch</h1>
          <p className="text-sm text-slate-600">Assign simulated winter rescue ambulances and update arrival status live for Website 1.</p>
        </div>
        <button type="button" onClick={() => { refresh(); refreshFleet(); }} className="hp-btn-primary"><RefreshCw className="w-4 h-4" /> Refresh</button>
      </div>

      <ErrorAlert message={error || actionErr} onRetry={refresh} />

      {loading && active.length === 0 ? (
        <div className="hp-panel p-10 text-center text-sm text-slate-500">Checking incoming ambulances...</div>
      ) : active.length === 0 ? (
        <div className="hp-panel p-10 text-center text-sm text-slate-500">No accepted or selected emergencies currently assigned to {user?.hospital_id}.</div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {active.map((r) => (
            <div key={r.referral_id} className="hp-panel p-5 space-y-3 border-l-4 border-l-teal-600">
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <div className="flex items-center gap-2">
                  <Ambulance className="w-5 h-5 text-red-600" />
                  <span className="font-bold text-slate-900">{r.ambulance_unit || 'AMB-WINTER'}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <StatusBadge status={r.emergency_status} />
                  <StatusBadge status={r.selected_hospital_id === user?.hospital_id ? 'SELECTED' : 'ACCEPTED'} />
                </div>
              </div>
              <p className="text-sm font-semibold text-slate-800">{r.patient_snapshot?.patient_name} &bull; {r.patient_snapshot?.category}</p>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 text-xs space-y-1.5">
                <p className="flex items-center gap-1.5"><MapPin className="w-4 h-4 text-teal-700 shrink-0" /> <span><strong>Location:</strong> {r.ambulance_location || r.patient_snapshot?.ambulance_location}</span></p>
                <p className="flex items-center gap-1.5"><Clock className="w-4 h-4 text-orange-600 shrink-0" /> <span><strong>Winter-Adjusted ETA:</strong> ~{r.eta_minutes} minutes ({r.distance_km} km)</span></p>
              </div>
              <div className="flex flex-wrap gap-2 pt-1">
                {!['AMBULANCE_DISPATCHED', 'EN_ROUTE', 'ARRIVED', 'HANDOVER_RECEIVED', 'CLOSED'].includes(r.emergency_status) && (
                  <button type="button" disabled={Boolean(busyId)} onClick={() => handleAssign(r.emergency_id)} className="hp-btn-primary text-xs">
                    <Ambulance className="w-3.5 h-3.5" /> Assign Simulated Ambulance
                  </button>
                )}
                {r.emergency_status === 'AMBULANCE_DISPATCHED' && (
                  <button type="button" disabled={Boolean(busyId)} onClick={() => handleStatus(r.emergency_id, 'EN_ROUTE')} className="hp-btn-secondary text-xs">
                    <Navigation className="w-3.5 h-3.5" /> Mark En Route
                  </button>
                )}
                {['AMBULANCE_DISPATCHED', 'EN_ROUTE', 'HANDOVER_SENT'].includes(r.emergency_status) && (
                  <button type="button" disabled={Boolean(busyId)} onClick={() => handleStatus(r.emergency_id, 'ARRIVED')} className="hp-btn-success text-xs">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Mark Patient Arrived
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {fleet.length > 0 && (
        <div className="hp-panel p-5 space-y-3">
          <h2 className="font-bold text-slate-900 text-sm">Simulated Winter Rescue Fleet Status ({fleet.filter((a) => a.status === 'AVAILABLE').length}/{fleet.length} Available)</h2>
          <div className="grid sm:grid-cols-2 gap-2 text-xs">
            {fleet.map((a) => (
              <div key={a.ambulance_id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                <div><p className="font-bold text-slate-900">{a.ambulance_id} — {a.unit_name}</p><p className="text-slate-500">{a.current_location}</p></div>
                <StatusBadge status={a.status} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

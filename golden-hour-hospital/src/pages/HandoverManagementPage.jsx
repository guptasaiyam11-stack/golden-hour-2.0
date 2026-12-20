import React, { useState } from 'react';
import { CheckCircle2, ClipboardCheck, RefreshCw, UserCheck } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import StatusBadge from '../components/StatusBadge';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';
import { extractApiError, formatDateTime } from '../utils/formatters';

export default function HandoverManagementPage() {
  const { user, pushToast } = useHospitalAuth();
  const hid = user?.hospital_id;
  const { data, loading, error, refresh } = usePolling(() => hospitalApi.getMyHandovers(), 5000, [hid]);
  const [prepNotes, setPrepNotes] = useState({});
  const [busyId, setBusyId] = useState('');
  const [actionErr, setActionErr] = useState('');

  const handovers = data?.handovers || [];

  const handleConfirm = async (handoverId) => {
    setBusyId(`confirm-${handoverId}`); setActionErr('');
    try {
      await hospitalApi.confirmHandover(handoverId, { preparation_notes: prepNotes[handoverId] || 'Trauma bay & warming unit ready.' });
      pushToast('Handover receipt confirmed & bay marked TEAM READY.', 'success');
      refresh();
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  const handleMarkArrived = async (emergencyId) => {
    setBusyId(`arr-${emergencyId}`); setActionErr('');
    try {
      await hospitalApi.updateEmergencyStatus(emergencyId, { status: 'ARRIVED' });
      pushToast(`Marked patient arrived for ${emergencyId} (synced to Main Website).`, 'success');
      refresh();
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  const handleMarkReceived = async (handoverId) => {
    setBusyId(`recv-${handoverId}`); setActionErr('');
    try {
      await hospitalApi.markPatientReceived(handoverId, { preparation_notes: prepNotes[handoverId] || 'Patient physically received into ER bay.' });
      pushToast('Patient marked RECEIVED! Main Platform updated.', 'success');
      refresh();
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  const handleSetPrepStatus = async (status) => {
    setBusyId(`prep-${status}`); setActionErr('');
    try {
      await hospitalApi.updateAvailability(hid, { preparation_status: status });
      pushToast(`Hospital preparation status updated to ${status}.`, 'info');
    } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyId(''); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Patient Preparation &amp; Digital Handover</h1>
          <p className="text-sm text-slate-600">Review incoming patient handovers, update preparation status, confirm receipt, and mark patient arrival.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => handleSetPrepStatus('PREPARING_BAY')} className="hp-btn-secondary text-xs">Set: Preparing Bay</button>
          <button type="button" onClick={() => handleSetPrepStatus('TEAM_READY')} className="hp-btn-secondary text-xs">Set: Team Ready</button>
          <button type="button" onClick={refresh} className="hp-btn-primary"><RefreshCw className="w-4 h-4" /> Refresh</button>
        </div>
      </div>

      <ErrorAlert message={error || actionErr} onRetry={refresh} />

      {loading && handovers.length === 0 ? (
        <div className="hp-panel p-10 text-center text-sm text-slate-500">Loading digital handovers...</div>
      ) : handovers.length === 0 ? (
        <div className="hp-panel p-10 text-center text-sm text-slate-500">
          No digital patient handovers sent to {hid} yet. Once a dispatcher selects your hospital on Website 1 and submits handover, it appears here.
        </div>
      ) : (
        <div className="space-y-4">
          {handovers.map((h) => {
            const pt = h.patient_information || {};
            return (
              <div key={h.handover_id} className="hp-panel p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <ClipboardCheck className="w-5 h-5 text-teal-700" />
                    <span className="font-mono text-xs font-bold bg-teal-50 text-teal-800 px-2 py-0.5 rounded">{h.handover_id}</span>
                    <StatusBadge status={pt.priority} />
                    <StatusBadge status={h.handover_status} />
                  </div>
                  <span className="text-xs text-slate-500">ETA: ~<strong>{h.estimated_arrival_minutes} min</strong> &bull; Sent {formatDateTime(h.created_at)}</span>
                </div>

                <div className="grid md:grid-cols-2 gap-4 text-xs bg-slate-50 p-4 rounded-xl border border-slate-200">
                  <div className="space-y-1">
                    <p className="text-sm font-bold text-slate-900">{pt.patient_name} ({pt.age ?? '?'} yrs)</p>
                    <p className="text-slate-700">{pt.description}</p>
                    <p><strong>Category:</strong> {pt.category}</p>
                    <p><strong>Additional Notes:</strong> {pt.additional_handover_notes || 'None'}</p>
                  </div>
                  <div className="space-y-1">
                    <p><strong>Allergies:</strong> {pt.allergies}</p>
                    <p><strong>Medical History:</strong> {pt.medical_history}</p>
                    <p><strong>First Aid Given:</strong> {pt.first_aid_given}</p>
                    <p><strong>Ambulance:</strong> {pt.ambulance_unit} ({pt.ambulance_location})</p>
                  </div>
                </div>

                {h.handover_status !== 'PATIENT_RECEIVED' ? (
                  <div className="space-y-3 pt-2 border-t border-slate-100">
                    <input
                      type="text"
                      className="hp-input"
                      placeholder="Optional bay preparation / admission notes..."
                      value={prepNotes[h.handover_id] || ''}
                      onChange={(e) => setPrepNotes({ ...prepNotes, [h.handover_id]: e.target.value })}
                    />
                    <div className="flex flex-wrap gap-2">
                      {h.emergency_status !== 'ARRIVED' && h.emergency_status !== 'HANDOVER_RECEIVED' && (
                        <button type="button" disabled={Boolean(busyId)} onClick={() => handleMarkArrived(h.emergency_id)} className="hp-btn-secondary">Mark Patient Arrived</button>
                      )}
                      {h.handover_status === 'SENT' && (
                        <button type="button" disabled={Boolean(busyId)} onClick={() => handleConfirm(h.handover_id)} className="hp-btn-primary">
                          <CheckCircle2 className="w-4 h-4" /> Confirm Handover Receipt
                        </button>
                      )}
                      <button type="button" disabled={Boolean(busyId)} onClick={() => handleMarkReceived(h.handover_id)} className="hp-btn-success">
                        <UserCheck className="w-4 h-4" /> Mark Patient Received
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs font-bold text-emerald-700">
                    Patient physically received at {formatDateTime(h.patient_arrived_at || h.received_at)} by {h.received_by} ({h.hospital_preparation_notes})
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

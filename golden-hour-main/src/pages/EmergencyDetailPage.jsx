import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertTriangle, Ambulance, ArrowLeft, CheckCircle2, ClipboardList, Clock, Copy, ExternalLink, HeartHandshake, RefreshCw, Send, ShieldAlert, Timer, XCircle } from 'lucide-react';
import ConfirmDialog from '../components/ConfirmDialog';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import MapPanel from '../components/MapPanel';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';
import { CATEGORY_LABELS, extractApiError, FACILITY_LABELS, formatDateTime, secondsUntil } from '../utils/formatters';

export default function EmergencyDetailPage() {
  const { emergencyId } = useParams();
  const { user } = useAuth();
  const { pushToast, refreshNotifications } = useNotifications();
  const [, setTick] = useState(0);
  const { data, loading, error, refresh } = usePolling(() => api.getEmergency(emergencyId), 4000, [emergencyId]);
  const [busyAction, setBusyAction] = useState('');
  const [actionErr, setActionErr] = useState('');
  const [handoverNotes, setHandoverNotes] = useState('');
  const [trackingInfo, setTrackingInfo] = useState(null);
  const [overrideTarget, setOverrideTarget] = useState(null);
  const [overrideReason, setOverrideReason] = useState('');
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState('');

  useEffect(() => { const id = setInterval(() => setTick((t) => t + 1), 1000); return () => clearInterval(id); }, []);

  if (loading && !data) return <LoadingSpinner />;
  if (error && !data) return <ErrorAlert message={error} onRetry={refresh} />;

  const emergency = data?.emergency;
  const referrals = data?.referrals || [];
  const ranked = data?.ranked_hospitals || [];
  const handover = data?.handover;
  const assignedAmbulance = data?.assigned_ambulance || emergency?.assigned_ambulance;
  if (!emergency) return <ErrorAlert message="Emergency record not found." />;

  const acceptedRefs = referrals.filter((r) => ['ACCEPTED', 'SELECTED'].includes(r.referral_status));
  const pendingRefs = referrals.filter((r) => ['PENDING', 'CLARIFICATION_REQUESTED'].includes(r.referral_status));
  const closedRefs = referrals.filter((r) => ['REJECTED', 'TIMED_OUT', 'WITHDRAWN'].includes(r.referral_status));
  const isDispatcherOrAdmin = ['ADMIN', 'DISPATCHER'].includes(user?.role);
  const canAssignAmbulance = ['ADMIN', 'DISPATCHER', 'HOSPITAL'].includes(user?.role) && !['CANCELLED', 'CLOSED'].includes(emergency.status);
  const canCancel = ['ADMIN', 'DISPATCHER', 'PARAMEDIC', 'PATIENT'].includes(user?.role) && ['REGISTERED', 'REFERRALS_SENT', 'ESCALATING', 'HOSPITAL_ACCEPTED', 'HOSPITAL_SELECTED', 'MANUAL_ESCALATION_REQUIRED'].includes(emergency.status);

  const runAction = async (label, fn) => {
    setActionErr('');
    setBusyAction(label);
    try { await fn(); await refresh(); refreshNotifications(); } catch (err) { setActionErr(extractApiError(err)); } finally { setBusyAction(''); }
  };

  const handleDispatchMore = () => runAction('dispatch', async () => {
    const res = await api.createReferrals({ emergency_id: emergencyId, max_hospitals: 3, timeout_seconds: 45 });
    pushToast(`Dispatched ${res.created?.length || 0} new parallel referral(s).`, 'success');
  });

  const handleSelectHospital = (hospitalId, manualOverride = false, reason = '') => runAction(`select-${hospitalId}`, async () => {
    const res = await api.selectHospital(emergencyId, { hospital_id: hospitalId, manual_override: manualOverride, override_reason: reason });
    setOverrideTarget(null); setOverrideReason('');
    pushToast(`Destination confirmed: ${res.selected_hospital.name}. Closed ${res.withdrawn_referrals.length} other referral(s).`, 'success');
  });

  const handleCloseReferrals = () => runAction('close-refs', async () => {
    const res = await api.closeReferrals(emergencyId, { reason: 'Closed manually by dispatcher' });
    pushToast(`Closed ${res.closed_referral_ids.length} active referral(s).`, 'info');
  });

  const handleTriggerTimeout = (referralId) => runAction(`timeout-${referralId}`, async () => {
    const res = await api.triggerTimeoutNow(referralId);
    pushToast(`Timeout check processed: ${res.status}`, 'info');
  });

  const handleSubmitHandover = () => runAction('handover', async () => {
    await api.submitHandover({ emergency_id: emergencyId, notes: handoverNotes });
    setHandoverNotes('');
    pushToast('Digital patient handover transmitted.', 'success');
  });

  const handleAssignAmbulance = () => runAction('assign-amb', async () => {
    const res = await api.assignAmbulance(emergencyId, {});
    pushToast(`Simulated ambulance ${res.ambulance.ambulance_id} dispatched (ETA ~${res.ambulance.eta_minutes} min).`, 'success');
  });

  const handleAdvanceStatus = (nextStatus) => runAction(`status-${nextStatus}`, async () => {
    await api.updateEmergencyStatus(emergencyId, { status: nextStatus });
    pushToast(`Emergency status updated to ${nextStatus}.`, 'success');
  });

  const handleCancelEmergency = () => runAction('cancel-emg', async () => {
    await api.cancelEmergency(emergencyId, { reason: cancelReason || 'Cancelled by requester' });
    setCancelOpen(false);
    setCancelReason('');
    pushToast('Emergency request cancelled and open referrals withdrawn.', 'info');
  });

  const handleGenerateTracking = () => runAction('tracking', async () => {
    setTrackingInfo(await api.createTrackingLink({ emergency_id: emergencyId, ttl_minutes: 180, share_ambulance_location: true }));
    pushToast('Secure time-limited family tracking link generated.', 'success');
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/dispatcher" className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:underline"><ArrowLeft className="w-3.5 h-3.5" /> Back to Queue</Link>
          <div className="flex flex-wrap items-center gap-2 mt-1">
            <h1 className="text-2xl font-bold text-slate-900">{emergency.patient_name}</h1>
            <span className="font-mono text-xs font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">{emergency.emergency_id}</span>
            <StatusBadge status={emergency.priority} /><StatusBadge status={emergency.status} />
          </div>
          <p className="text-sm text-slate-600 mt-1">{CATEGORY_LABELS[emergency.category] || emergency.category} &bull; Age {emergency.age ?? 'N/A'} &bull; {emergency.ambulance_unit} at {emergency.ambulance_location}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={refresh} className="gh-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
          {isDispatcherOrAdmin && !emergency.selected_hospital_id && <button type="button" disabled={Boolean(busyAction)} onClick={handleDispatchMore} className="gh-btn-primary"><Send className="w-4 h-4" /> Send Parallel Referrals</button>}
          {isDispatcherOrAdmin && pendingRefs.length > 0 && <button type="button" disabled={Boolean(busyAction)} onClick={handleCloseReferrals} className="gh-btn-secondary"><XCircle className="w-4 h-4" /> Close Open Referrals</button>}
          {canAssignAmbulance && !assignedAmbulance && <button type="button" disabled={Boolean(busyAction)} onClick={handleAssignAmbulance} className="gh-btn-primary"><Ambulance className="w-4 h-4" /> Assign Simulated Ambulance</button>}
          {canCancel && <button type="button" disabled={Boolean(busyAction)} onClick={() => setCancelOpen(true)} className="gh-btn-danger"><XCircle className="w-4 h-4" /> Cancel Request</button>}
        </div>
      </div>

      <ErrorAlert message={actionErr || error} onRetry={refresh} />

      {emergency.status === 'MANUAL_ESCALATION_REQUIRED' && (
        <div className="rounded-xl bg-red-600 text-white p-4 flex items-start gap-3 shadow-md">
          <ShieldAlert className="w-6 h-6 shrink-0 mt-0.5" /><div className="text-sm"><p className="font-bold">MANUAL ESCALATION REQUIRED</p><p>{emergency.escalation_message}</p></div>
        </div>
      )}

      {/* Simulated Ambulance Tracking & Status Progression */}
      {(assignedAmbulance || ['AMBULANCE_DISPATCHED', 'EN_ROUTE', 'ARRIVED'].includes(emergency.status)) && (
        <div className="gh-panel p-4 bg-sky-50/70 border-sky-200 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="p-2.5 rounded-xl bg-sky-700 text-white"><Ambulance className="w-5 h-5" /></div>
            <div className="text-xs space-y-0.5">
              <p className="text-sm font-bold text-slate-900">
                Simulated Ambulance Assigned: {assignedAmbulance?.ambulance_id || emergency.assigned_ambulance_id}
                <span className="ml-2 text-[10px] font-semibold px-2 py-0.5 rounded bg-sky-100 text-sky-900">SIMULATED TRACKING</span>
              </p>
              <p className="text-slate-700">{assignedAmbulance?.unit_name || 'Winter Rescue Unit'} &bull; {assignedAmbulance?.current_location || emergency.ambulance_location}</p>
              <p className="text-orange-800 font-semibold">Winter Fog-Adjusted ETA: ~{assignedAmbulance?.eta_minutes || emergency.estimated_arrival_minutes || 12} min (Delayed winter visibility factor applied)</p>
            </div>
          </div>
          {['ADMIN', 'DISPATCHER', 'PARAMEDIC', 'HOSPITAL'].includes(user?.role) && (
            <div className="flex flex-wrap gap-2">
              {emergency.status === 'AMBULANCE_DISPATCHED' && (
                <button type="button" disabled={Boolean(busyAction)} onClick={() => handleAdvanceStatus('EN_ROUTE')} className="gh-btn-primary text-xs">Mark En Route</button>
              )}
              {['AMBULANCE_DISPATCHED', 'EN_ROUTE'].includes(emergency.status) && (
                <button type="button" disabled={Boolean(busyAction)} onClick={() => handleAdvanceStatus('ARRIVED')} className="gh-btn-success text-xs">Mark Arrived at Hospital</button>
              )}
            </div>
          )}
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="gh-panel p-5 space-y-3 text-sm">
          <h2 className="font-bold text-slate-900">Patient & Clinical Notes (Fictional Demo)</h2>
          <p className="text-slate-700">{emergency.description}</p>
          <div className="space-y-1.5 text-xs text-slate-600 pt-2 border-t border-slate-100">
            <p><strong>Allergies:</strong> {emergency.allergies}</p>
            <p><strong>Medical History:</strong> {emergency.medical_history}</p>
            <p><strong>First Aid Given:</strong> {emergency.first_aid_given}</p>
            <p><strong>Registered:</strong> {formatDateTime(emergency.created_at)}</p>
          </div>
          <div className="flex flex-wrap gap-1 pt-2">{(emergency.required_facilities || []).map((f) => <span key={f} className="text-[11px] px-2 py-0.5 rounded bg-blue-50 text-blue-800 border border-blue-200 font-semibold">{FACILITY_LABELS[f] || f}</span>)}</div>
        </div>
        <div className="lg:col-span-2 gh-panel p-4 space-y-2">
          <div className="flex items-center justify-between"><h2 className="font-bold text-slate-900">Ambulance & Candidate Hospitals Map</h2>{emergency.selected_hospital_name && <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-200">Destination: {emergency.selected_hospital_name}</span>}</div>
          <MapPanel ambulances={[emergency]} hospitals={ranked} selectedHospitalId={emergency.selected_hospital_id} heightClass="h-72" />
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        <div className="gh-panel p-4 space-y-3 border-t-4 border-t-emerald-600">
          <h3 className="font-bold text-emerald-800 flex items-center justify-between text-sm"><span>Accepted Hospitals</span><span className="px-2 py-0.5 rounded-full bg-emerald-100 text-xs">{acceptedRefs.length}</span></h3>
          {acceptedRefs.length === 0 ? <p className="text-xs text-slate-500">No hospital has confirmed acceptance yet.</p> : acceptedRefs.map((r) => (
            <div key={r.referral_id} className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 space-y-2 text-xs">
              <div className="flex items-center justify-between gap-2"><span className="font-bold text-slate-900">{r.hospital_name}</span><StatusBadge status={r.referral_status} /></div>
              <p className="text-slate-600">ETA ~{r.eta_minutes} min ({r.distance_km} km)</p>
              {isDispatcherOrAdmin && emergency.selected_hospital_id !== r.hospital_id && (
                <button type="button" disabled={Boolean(busyAction)} onClick={() => handleSelectHospital(r.hospital_id, false)} className="gh-btn-success w-full text-xs py-1.5"><CheckCircle2 className="w-3.5 h-3.5" /> Confirm & Select Hospital</button>
              )}
            </div>
          ))}
        </div>

        <div className="gh-panel p-4 space-y-3 border-t-4 border-t-amber-500">
          <h3 className="font-bold text-amber-800 flex items-center justify-between text-sm"><span>Pending / Awaiting Response</span><span className="px-2 py-0.5 rounded-full bg-amber-100 text-xs">{pendingRefs.length}</span></h3>
          {pendingRefs.length === 0 ? <p className="text-xs text-slate-500">No pending referrals.</p> : pendingRefs.map((r) => (
            <div key={r.referral_id} className="p-3 rounded-lg bg-amber-50 border border-amber-200 space-y-2 text-xs">
              <div className="flex items-center justify-between gap-2"><span className="font-bold text-slate-900">{r.hospital_name}</span><StatusBadge status={r.referral_status} /></div>
              <div className="flex items-center justify-between text-slate-600"><span>ETA ~{r.eta_minutes} min</span><span className="font-mono font-bold text-orange-800 flex items-center gap-1"><Timer className="w-3.5 h-3.5" /> {secondsUntil(r.timeout_at)}s left</span></div>
              {isDispatcherOrAdmin && r.referral_status === 'PENDING' && (
                <button type="button" disabled={Boolean(busyAction)} onClick={() => handleTriggerTimeout(r.referral_id)} className="gh-btn-secondary w-full text-xs py-1"><Clock className="w-3.5 h-3.5" /> Process Timeout & Fallback Now</button>
              )}
            </div>
          ))}
        </div>

        <div className="gh-panel p-4 space-y-3 border-t-4 border-t-red-500">
          <h3 className="font-bold text-red-800 flex items-center justify-between text-sm"><span>Rejected / Timed Out / Closed</span><span className="px-2 py-0.5 rounded-full bg-red-100 text-xs">{closedRefs.length}</span></h3>
          {closedRefs.length === 0 ? <p className="text-xs text-slate-500">No rejected or timed-out referrals.</p> : closedRefs.map((r) => (
            <div key={r.referral_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1 text-xs">
              <div className="flex items-center justify-between gap-2"><span className="font-bold text-slate-900">{r.hospital_name}</span><StatusBadge status={r.referral_status} /></div>
              {r.rejection_reason && <p className="text-red-700">{r.rejection_reason}</p>}
            </div>
          ))}
        </div>
      </div>

      {ranked.length > 0 && (
        <div className="gh-panel p-5 space-y-4">
          <div><h2 className="font-bold text-slate-900">Transparent Hospital Ranking Engine (Rule-Based)</h2><p className="text-xs text-slate-500">Hospitals missing mandatory facilities are marked NOT SUITABLE. Final selection always remains with the dispatcher.</p></div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50"><tr><th className="px-3 py-2 text-left">Rank</th><th className="px-3 py-2 text-left">Hospital (Simulated)</th><th className="px-3 py-2 text-left">Confirmation</th><th className="px-3 py-2 text-left">Distance / ETA</th><th className="px-3 py-2 text-left">Score & Reasons</th>{isDispatcherOrAdmin && <th className="px-3 py-2 text-right">Action</th>}</tr></thead>
              <tbody className="divide-y divide-slate-100">
                {ranked.map((row) => (
                  <tr key={row.hospital_id} className={row.is_confirmed ? 'bg-emerald-50/40' : ''}>
                    <td className="px-3 py-3 font-bold">#{row.rank}</td>
                    <td className="px-3 py-3"><Link to={`/hospitals/${row.hospital_id}`} className="font-bold text-blue-800 hover:underline">{row.hospital_name}</Link><p className="text-[11px] text-slate-500">ER: {row.emergency_beds} | ICU: {row.icu_beds}</p></td>
                    <td className="px-3 py-3"><StatusBadge status={row.referral_status} /><p className={`text-[10px] font-bold mt-1 ${row.is_confirmed ? 'text-emerald-700' : 'text-slate-500'}`}>{row.confirmation_label}</p></td>
                    <td className="px-3 py-3"><strong>{row.distance_km} km</strong><p className="text-slate-500">~{row.eta_minutes} min</p></td>
                    <td className="px-3 py-3 max-w-md"><span className="font-bold">Score: {row.score}</span>{!row.suitable && <span className="ml-2 text-[10px] font-bold px-1.5 py-0.5 rounded bg-red-100 text-red-700">NOT SUITABLE</span>}<ul className="mt-1 list-disc list-inside text-[11px] text-slate-600">{row.ranking_reasons.map((reason, i) => <li key={i}>{reason}</li>)}</ul></td>
                    {isDispatcherOrAdmin && (
                      <td className="px-3 py-3 text-right">
                        {emergency.selected_hospital_id === row.hospital_id ? <StatusBadge status="SELECTED" label="SELECTED" /> : row.is_confirmed ? (
                          <button type="button" disabled={Boolean(busyAction)} onClick={() => handleSelectHospital(row.hospital_id, false)} className="gh-btn-success text-xs py-1.5">Select Confirmed</button>
                        ) : <button type="button" disabled={Boolean(busyAction)} onClick={() => setOverrideTarget(row)} className="gh-btn-secondary text-xs py-1.5">Manual Override</button>}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="gh-panel p-5 space-y-4">
          <h2 className="font-bold text-slate-900 flex items-center gap-2"><ClipboardList className="w-5 h-5 text-blue-700" /> Digital Patient Handover</h2>
          {handover ? (
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between"><span className="font-mono font-bold text-blue-800">{handover.handover_id}</span><StatusBadge status={handover.handover_status} /></div>
              <p><strong>Destination:</strong> {handover.hospital_name}</p>
              <p><strong>Sent:</strong> {formatDateTime(handover.created_at)} | <strong>ETA:</strong> ~{handover.estimated_arrival_minutes} min</p>
              {handover.received_at && <p className="text-emerald-700 font-semibold">Receipt Confirmed: {formatDateTime(handover.received_at)}</p>}
            </div>
          ) : emergency.selected_hospital_id ? (
            <div className="space-y-3">
              <textarea rows={2} className="gh-input" placeholder="Optional pre-arrival handover notes..." value={handoverNotes} onChange={(e) => setHandoverNotes(e.target.value)} />
              <button type="button" disabled={Boolean(busyAction)} onClick={handleSubmitHandover} className="gh-btn-primary"><Send className="w-4 h-4" /> Submit Digital Handover</button>
            </div>
          ) : <p className="text-xs text-slate-500">Select a destination hospital first to submit Digital Patient Handover.</p>}
        </div>

        <div className="gh-panel p-5 space-y-4">
          <h2 className="font-bold text-slate-900 flex items-center gap-2"><HeartHandshake className="w-5 h-5 text-red-600" /> Secure Family Tracking Link</h2>
          <p className="text-xs text-slate-600">Generates an opaque, time-limited family tracking token (hides sensitive clinical records).</p>
          <button type="button" disabled={Boolean(busyAction)} onClick={handleGenerateTracking} className="gh-btn-secondary">Generate Time-Limited Tracking Link</button>
          {trackingInfo && (
            <div className="rounded-lg bg-blue-50 border border-blue-200 p-3 space-y-2 text-xs">
              <p className="font-semibold text-blue-900">Expires: {formatDateTime(trackingInfo.expires_at_iso)}</p>
              <div className="flex items-center gap-2">
                <input readOnly className="gh-input font-mono text-xs bg-white" value={`${window.location.origin}${trackingInfo.tracking_path}`} />
                <button type="button" onClick={() => { navigator.clipboard?.writeText(`${window.location.origin}${trackingInfo.tracking_path}`); pushToast('Copied!', 'success'); }} className="gh-btn-secondary shrink-0 px-2.5"><Copy className="w-4 h-4" /></button>
              </div>
              <Link to={trackingInfo.tracking_path} className="inline-flex items-center gap-1 text-blue-800 font-bold hover:underline">Open Family Tracking View <ExternalLink className="w-3.5 h-3.5" /></Link>
            </div>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={cancelOpen}
        danger
        title="Cancel Emergency Request"
        message="This will mark the emergency CANCELLED, withdraw any pending hospital referrals, and release any assigned simulated ambulance."
        confirmLabel="Confirm Cancellation"
        onCancel={() => { setCancelOpen(false); setCancelReason(''); }}
        onConfirm={handleCancelEmergency}
      >
        <input type="text" className="gh-input" placeholder="Optional cancellation reason..." value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} />
      </ConfirmDialog>

      <ConfirmDialog open={Boolean(overrideTarget)} danger title="Confirm Manual Hospital Override" message={`Hospital "${overrideTarget?.hospital_name}" has NOT confirmed acceptance. Provide an audit reason to override.`} confirmLabel="Confirm Override" onCancel={() => { setOverrideTarget(null); setOverrideReason(''); }} onConfirm={() => handleSelectHospital(overrideTarget.hospital_id, true, overrideReason)}>
        <input type="text" className="gh-input" placeholder="Audit reason (min 5 chars)..." value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} />
        {overrideTarget?.missing_facilities?.length > 0 && <p className="text-xs text-red-700 flex items-center gap-1"><AlertTriangle className="w-4 h-4" /> Missing facilities: {overrideTarget.missing_facilities.join(', ')}</p>}
      </ConfirmDialog>
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { Check, Clock, HelpCircle, RefreshCw, Timer, X } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import StatusBadge from '../components/StatusBadge';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';
import { extractApiError, FACILITY_LABELS, formatDateTime, secondsUntil } from '../utils/formatters';

export default function ReferralInboxPage() {
  const { user, pushToast } = useHospitalAuth();
  const [, setTick] = useState(0);
  const { data, loading, error, refresh } = usePolling(() => hospitalApi.getMyReferrals(), 4000, [user?.hospital_id]);
  const [notes, setNotes] = useState({});
  const [busyId, setBusyId] = useState('');
  const [actionErr, setActionErr] = useState('');

  useEffect(() => {
    const id = setInterval(() => setTick((t) => t + 1), 1000);
    return () => clearInterval(id);
  }, []);

  const referrals = data?.referrals || [];

  const respond = async (referralId, action) => {
    setActionErr('');
    const text = (notes[referralId] || '').trim();
    if (action === 'REJECT' && text.length < 3) {
      setActionErr('Enter a rejection reason (at least 3 characters) before rejecting.');
      return;
    }
    if (action === 'CLARIFICATION_REQUESTED' && text.length < 3) {
      setActionErr('Enter your clarification question in the text box first.');
      return;
    }
    setBusyId(`${referralId}-${action}`);
    try {
      await hospitalApi.respondToReferral(referralId, {
        action,
        rejection_reason: action === 'REJECT' ? text : undefined,
        clarification_note: action === 'CLARIFICATION_REQUESTED' ? text : undefined,
        preparation_notes: action === 'ACCEPT' ? text || 'Trauma bay ready' : undefined,
      });
      pushToast(`Referral updated: ${action}. Dispatcher notified on Website 1.`, action === 'ACCEPT' ? 'success' : 'info');
      refresh();
    } catch (err) {
      setActionErr(extractApiError(err));
    } finally {
      setBusyId('');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Emergency Referral Inbox ({user?.hospital_id})</h1>
          <p className="text-sm text-slate-600">
            Live incoming referrals from Website 1. Accepting or rejecting updates the dispatcher dashboard immediately.
          </p>
        </div>
        <button type="button" onClick={refresh} className="hp-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
      </div>

      <ErrorAlert message={error || actionErr} onRetry={refresh} />

      {loading && referrals.length === 0 ? (
        <div className="hp-panel p-10 text-center text-sm text-slate-500">Loading hospital inbox...</div>
      ) : referrals.length === 0 ? (
        <div className="hp-panel p-10 text-center space-y-2">
          <p className="font-semibold text-slate-700">No incoming referrals for {user?.hospital_id} yet.</p>
          <p className="text-xs text-slate-500">Register an emergency on Website 1 (http://localhost:5173) and dispatch referrals to see them appear here automatically.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {referrals.map((r) => {
            const snap = r.patient_snapshot || {};
            const canRespond = ['PENDING', 'CLARIFICATION_REQUESTED'].includes(r.referral_status);
            return (
              <div key={r.referral_id} className="hp-panel p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">{r.referral_id}</span>
                    <StatusBadge status={snap.priority || 'HIGH'} />
                    <StatusBadge status={r.referral_status} />
                    {r.is_escalation && <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-orange-100 text-orange-800">FALLBACK ESCALATION</span>}
                  </div>
                  <div className="text-xs text-slate-600 flex items-center gap-3">
                    <span>ETA ~<strong>{r.eta_minutes}</strong> min ({r.distance_km} km)</span>
                    {r.referral_status === 'PENDING' && (
                      <span className="font-mono font-bold text-orange-700 flex items-center gap-1">
                        <Timer className="w-3.5 h-3.5" /> {secondsUntil(r.timeout_at)}s left
                      </span>
                    )}
                  </div>
                </div>

                <div className="grid md:grid-cols-2 gap-4 text-sm">
                  <div className="space-y-1">
                    <p className="font-bold text-slate-900">{snap.patient_name} ({snap.age ?? '?'} yrs) &bull; {snap.category}</p>
                    <p className="text-xs text-slate-700">{snap.description}</p>
                    <div className="flex flex-wrap gap-1 pt-1">
                      {(snap.required_facilities || []).map((f) => (
                        <span key={f} className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">{FACILITY_LABELS[f] || f}</span>
                      ))}
                    </div>
                  </div>
                  <div className="text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-1">
                    <p><strong>Ambulance:</strong> {r.ambulance_unit || snap.ambulance_unit} — {r.ambulance_location || snap.ambulance_location}</p>
                    <p><strong>Created:</strong> {formatDateTime(r.created_at)}</p>
                    <p><strong>Responded:</strong> {formatDateTime(r.response_at)}</p>
                    {r.rejection_reason && <p className="text-red-700"><strong>Reason / Closure:</strong> {r.rejection_reason}</p>}
                  </div>
                </div>

                {canRespond && (
                  <div className="pt-3 border-t border-slate-100 space-y-3">
                    <input
                      type="text"
                      className="hp-input"
                      placeholder="Enter prep note (Accept), rejection reason (required for Reject), or clarification question..."
                      value={notes[r.referral_id] || ''}
                      onChange={(e) => setNotes({ ...notes, [r.referral_id]: e.target.value })}
                    />
                    <div className="flex flex-wrap gap-2">
                      <button type="button" disabled={Boolean(busyId)} onClick={() => respond(r.referral_id, 'ACCEPT')} className="hp-btn-success"><Check className="w-4 h-4" /> Accept Referral</button>
                      <button type="button" disabled={Boolean(busyId)} onClick={() => respond(r.referral_id, 'REJECT')} className="hp-btn-danger"><X className="w-4 h-4" /> Reject (with Reason)</button>
                      <button type="button" disabled={Boolean(busyId)} onClick={() => respond(r.referral_id, 'PENDING')} className="hp-btn-secondary"><Clock className="w-4 h-4" /> Keep Pending</button>
                      <button type="button" disabled={Boolean(busyId)} onClick={() => respond(r.referral_id, 'CLARIFICATION_REQUESTED')} className="hp-btn-secondary"><HelpCircle className="w-4 h-4" /> Request Clarification</button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

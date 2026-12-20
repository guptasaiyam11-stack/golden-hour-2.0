import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Ambulance, Building2, ExternalLink, HeartPulse, LayoutDashboard, Shield, Sparkles } from 'lucide-react';
import DemoBanner from '../components/DemoBanner';
import ErrorAlert from '../components/ErrorAlert';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import { HOSPITAL_PORTAL_URL } from '../services/api';
import { extractApiError } from '../utils/formatters';

export default function RoleSelectPage() {
  const { loginDemo } = useAuth();
  const { pushToast } = useNotifications();
  const navigate = useNavigate();
  const [busyRole, setBusyRole] = useState('');
  const [error, setError] = useState('');

  const enterAs = async (role, targetRoute) => {
    setError('');
    setBusyRole(role);
    try {
      const user = await loginDemo(role);
      pushToast(`Signed in as ${user.name} (DEMO MODE)`, 'success');
      navigate(targetRoute);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setBusyRole('');
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <DemoBanner />
      <div className="max-w-6xl mx-auto w-full p-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase text-amber-700 bg-amber-100 px-2.5 py-1 rounded-full">
              <Sparkles className="w-3.5 h-3.5" /> Website 1 – Emergency Response Demo Access
            </span>
            <h1 className="mt-2 text-2xl font-bold text-slate-900">Select an Emergency Operations Role</h1>
            <p className="text-sm text-slate-600">
              Sign in as a Patient, Paramedic, Emergency Dispatcher, or System Administrator on Website 1.
            </p>
          </div>
          <Link to="/" className="gh-btn-secondary">Back to Home</Link>
        </div>

        <ErrorAlert message={error} />

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <button type="button" disabled={Boolean(busyRole)} onClick={() => enterAs('PATIENT', '/paramedic')} className="gh-panel p-5 text-left hover:border-rose-500 hover:shadow-md transition space-y-3">
            <div className="w-11 h-11 rounded-xl bg-rose-100 text-rose-700 flex items-center justify-center"><HeartPulse className="w-6 h-6" /></div>
            <div><h2 className="font-bold text-slate-900">Patient / Requester</h2><p className="text-xs text-slate-600 mt-1">Submit emergency request, track assigned hospital &amp; simulated ambulance ETA, or cancel request.</p></div>
            <span className="inline-block text-xs font-bold text-rose-700">{busyRole === 'PATIENT' ? 'Signing in...' : 'Open Patient Dashboard →'}</span>
          </button>

          <button type="button" disabled={Boolean(busyRole)} onClick={() => enterAs('PARAMEDIC', '/paramedic')} className="gh-panel p-5 text-left hover:border-red-500 hover:shadow-md transition space-y-3">
            <div className="w-11 h-11 rounded-xl bg-red-100 text-red-700 flex items-center justify-center"><Ambulance className="w-6 h-6" /></div>
            <div><h2 className="font-bold text-slate-900">Ambulance / Paramedic</h2><p className="text-xs text-slate-600 mt-1">Register emergency once with voice or GPS input, pick mandatory facilities, send parallel referrals, and transmit handover.</p></div>
            <span className="inline-block text-xs font-bold text-red-700">{busyRole === 'PARAMEDIC' ? 'Signing in...' : 'Open Paramedic Desk →'}</span>
          </button>

          <button type="button" disabled={Boolean(busyRole)} onClick={() => enterAs('DISPATCHER', '/dispatcher')} className="gh-panel p-5 text-left hover:border-blue-500 hover:shadow-md transition space-y-3">
            <div className="w-11 h-11 rounded-xl bg-blue-100 text-blue-700 flex items-center justify-center"><LayoutDashboard className="w-6 h-6" /></div>
            <div><h2 className="font-bold text-slate-900">Emergency Dispatcher</h2><p className="text-xs text-slate-600 mt-1">Command center: monitor live responses from Website 2, inspect rankings, confirm destination, and assign winter ambulances.</p></div>
            <span className="inline-block text-xs font-bold text-blue-700">{busyRole === 'DISPATCHER' ? 'Signing in...' : 'Enter Command Center →'}</span>
          </button>

          <button type="button" disabled={Boolean(busyRole)} onClick={() => enterAs('ADMIN', '/dispatcher')} className="gh-panel p-5 text-left hover:border-slate-500 hover:shadow-md transition space-y-3">
            <div className="w-11 h-11 rounded-xl bg-slate-200 text-slate-800 flex items-center justify-center"><Shield className="w-6 h-6" /></div>
            <div><h2 className="font-bold text-slate-900">System Administrator</h2><p className="text-xs text-slate-600 mt-1">Full system oversight: emergencies, simulated ambulance fleet, audit history, and analytics.</p></div>
            <span className="inline-block text-xs font-bold text-slate-800">{busyRole === 'ADMIN' ? 'Signing in...' : 'Enter Admin Mode →'}</span>
          </button>
        </div>

        <div className="gh-panel p-5 bg-teal-50/60 border-teal-200 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-lg bg-teal-700 text-white flex items-center justify-center shrink-0"><Building2 className="w-5 h-5" /></div>
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Hospital Staff? Open Website 2 (Hospital Portal)</h3>
              <p className="text-xs text-slate-600 mt-0.5">Hospital desks run as a completely separate website connected to the same shared backend API.</p>
            </div>
          </div>
          <a href={HOSPITAL_PORTAL_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-700 text-white text-xs font-semibold hover:bg-teal-800">
            Open Hospital Portal ({HOSPITAL_PORTAL_URL}) <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>
    </div>
  );
}

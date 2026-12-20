import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, AlertTriangle, Ambulance, Building2, CheckCircle2, Clock, CloudFog, History, PlayCircle, PlusCircle, RefreshCw } from 'lucide-react';
import AnalyticsCard from '../components/AnalyticsCard';
import EmergencyCard from '../components/EmergencyCard';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import MapPanel from '../components/MapPanel';
import { useNotifications } from '../context/NotificationContext';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';
import { extractApiError } from '../utils/formatters';

export default function DispatcherDashboard() {
  const navigate = useNavigate();
  const { pushToast, refreshNotifications } = useNotifications();
  const [launchingDemo, setLaunchingDemo] = useState(false);
  const [actionErr, setActionErr] = useState('');

  const { data: emgData, loading, error, refresh } = usePolling(() => api.listEmergencies(), 5000, []);
  const { data: hospData } = usePolling(() => api.discoverHospitals(), 12000, []);
  const { data: analyticsData } = usePolling(() => api.getAnalytics(), 8000, []);
  const { data: ambData } = usePolling(() => api.listAmbulances().catch(() => ({ ambulances: [] })), 8000, []);
  const { data: auditData } = usePolling(() => api.getAuditLogs().catch(() => ({ audit_logs: [] })), 10000, []);
  const { data: weather } = usePolling(() => api.getWeather().catch(() => null), 0, []);
  const ambulances = ambData?.ambulances || [];
  const auditLogs = (auditData?.audit_logs || []).slice(0, 8);
  const emergencies = emgData?.emergencies || [];
  const hospitals = hospData?.hospitals || [];
  const summary = analyticsData?.summary || {};

  const handleLaunchWinterDemo = async () => {
    setActionErr('');
    setLaunchingDemo(true);
    try {
      const res = await api.launchWinterFogDemo({ timeout_seconds: 45 });
      pushToast(`Winter Fog Demo Scenario launched (${res.emergency.emergency_id})!`, 'success');
      refresh();
      refreshNotifications();
      navigate(`/emergencies/${res.emergency.emergency_id}`);
    } catch (err) {
      setActionErr(extractApiError(err));
    } finally {
      setLaunchingDemo(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dispatcher Command Center</h1>
          <p className="text-sm text-slate-600">Monitor live emergencies, parallel hospital referrals, automatic fallback escalations, and ambulance positions.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={refresh} className="gh-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
          <button type="button" disabled={launchingDemo} onClick={handleLaunchWinterDemo} className="gh-btn-primary"><PlayCircle className="w-4 h-4" />{launchingDemo ? 'Launching...' : 'Run Winter Fog Demo Scenario'}</button>
          <Link to="/emergencies/new" className="gh-btn-danger"><PlusCircle className="w-4 h-4" /> New Emergency</Link>
        </div>
      </div>
      {weather && (weather.fog_reported_by_source || weather.cold_wave_advisory) && (
        <div className="rounded-xl bg-orange-50 border border-orange-300 p-3.5 text-xs text-orange-950 flex items-start gap-2.5">
          <CloudFog className="w-5 h-5 text-orange-600 shrink-0 mt-0.5" />
          <div>
            <strong>Winter Fog &amp; Delayed Ambulance Response Warning ({weather.is_demo_data ? 'Simulated Sample Weather' : 'Open-Meteo Live'}):</strong>{' '}
            {weather.condition} &bull; {weather.temperature_c}°C &bull; Visibility ~{Math.round(weather.visibility_meters)}m &bull; Risk: <strong>{weather.route_risk_indicator}</strong>.
          </div>
        </div>
      )}
      <ErrorAlert message={error || actionErr} onRetry={refresh} />
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <AnalyticsCard title="Active Emergencies" value={summary.active_emergencies ?? 0} subtitle={`${summary.total_emergencies ?? emergencies.length} total`} icon={Activity} tone="red" />
        <AnalyticsCard title="Accepted Referrals" value={summary.accepted_referrals ?? 0} subtitle={`${summary.pending_referrals ?? 0} pending`} icon={CheckCircle2} tone="green" />
        <AnalyticsCard title="Avg Response Time" value={`${summary.average_response_seconds ?? 0}s`} subtitle={`${summary.timed_out_referrals ?? 0} timed out / ${summary.rejected_referrals ?? 0} rejected`} icon={Clock} tone="orange" />
        <AnalyticsCard title="Available Hospitals" value={`${summary.available_hospitals ?? 0} / ${summary.total_hospitals ?? hospitals.length}`} subtitle="Simulated demo network" icon={Building2} tone="navy" />
      </div>
      <div className="gh-panel p-4 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-slate-900">Live Ambulance & Simulated Hospital Map</h2>
          <Link to="/map" className="text-xs font-semibold text-blue-700 hover:underline">Open Full Map & Filters →</Link>
        </div>
        <MapPanel ambulances={emergencies.slice(0, 10)} hospitals={hospitals} heightClass="h-80" onHospitalClick={(h) => navigate(`/hospitals/${h.hospital_id}`)} />
      </div>
      {emergencies.some((e) => e.status === 'MANUAL_ESCALATION_REQUIRED') && (
        <div className="rounded-xl bg-red-600 text-white p-4 flex items-center gap-3 shadow">
          <AlertTriangle className="w-6 h-6 shrink-0" />
          <div className="text-sm"><strong>Manual Escalation Required:</strong> One or more emergencies exhausted automatic referrals.</div>
        </div>
      )}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">Live Emergency Queue ({emergencies.length})</h2>
          <Link to="/analytics" className="text-xs font-semibold text-blue-700 hover:underline">View Full Analytics →</Link>
        </div>
        {loading ? <LoadingSpinner /> : emergencies.length === 0 ? (
          <div className="gh-panel p-10 text-center space-y-3">
            <p className="text-slate-700 font-semibold">No active emergencies yet.</p>
            <button type="button" onClick={handleLaunchWinterDemo} className="gh-btn-primary"><PlayCircle className="w-4 h-4" /> Launch Winter Fog Scenario</button>
          </div>
        ) : <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">{emergencies.map((emg) => <EmergencyCard key={emg.emergency_id} emergency={emg} />)}</div>}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="gh-panel p-5 space-y-3">
          <h2 className="font-bold text-slate-900 flex items-center gap-2 text-sm">
            <Ambulance className="w-4 h-4 text-blue-700" /> Simulated Winter Ambulance Fleet ({ambulances.filter((a) => a.status === 'AVAILABLE').length}/{ambulances.length} Available)
          </h2>
          <div className="space-y-2 text-xs">
            {ambulances.map((a) => (
              <div key={a.ambulance_id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-slate-900">{a.ambulance_id} — {a.unit_name}</p>
                  <p className="text-slate-500">{a.current_location}{a.assigned_emergency_id ? ` • Assigned: ${a.assigned_emergency_id}` : ''}</p>
                </div>
                <span className={`px-2 py-0.5 rounded-full font-bold text-[11px] ${a.status === 'AVAILABLE' ? 'bg-emerald-100 text-emerald-800' : 'bg-sky-100 text-sky-900'}`}>{a.status}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="gh-panel p-5 space-y-3">
          <h2 className="font-bold text-slate-900 flex items-center gap-2 text-sm">
            <History className="w-4 h-4 text-blue-700" /> Recent System Activity History (Audit Log)
          </h2>
          {auditLogs.length === 0 ? (
            <p className="text-xs text-slate-500">No audit events recorded yet.</p>
          ) : (
            <div className="space-y-1.5 text-xs max-h-60 overflow-y-auto">
              {auditLogs.map((log) => (
                <div key={log.audit_id} className="p-2 rounded bg-slate-50 border border-slate-100 flex items-center justify-between gap-2">
                  <div>
                    <span className="font-bold text-slate-800">{log.action}</span>{' '}
                    <span className="font-mono text-[11px] text-blue-700">({log.entity_id})</span>
                    <p className="text-[11px] text-slate-500">By {log.actor_role}</p>
                  </div>
                  <span className="font-mono text-[10px] text-slate-400 shrink-0">{(log.timestamp || '').slice(11, 19)}Z</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

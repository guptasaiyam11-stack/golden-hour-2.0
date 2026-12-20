import React, { useState } from 'react';
import { Cloud, Cpu, RotateCcw, Save, ShieldCheck } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import { api, getApiBaseUrl, setApiBaseUrl } from '../services/api';
import { extractApiError } from '../utils/formatters';

export default function SettingsPage() {
  const { health, isDemoMode, runtimeMode, refreshHealth } = useAuth();
  const { pushToast } = useNotifications();
  const [apiUrl, setApiUrl] = useState(getApiBaseUrl());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const handleSaveEndpoint = async (e) => {
    e.preventDefault();
    setApiBaseUrl(apiUrl);
    await refreshHealth();
    pushToast(`API Base URL saved: ${getApiBaseUrl()}`, 'success');
  };

  const handleResetDemo = async () => {
    setError(''); setBusy(true);
    try {
      await api.launchWinterFogDemo({ reset: true, timeout_seconds: 45 });
      pushToast('Local demo reset & Winter Fog Scenario re-seeded!', 'success');
      await refreshHealth();
    } catch (err) { setError(extractApiError(err)); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div><h1 className="text-2xl font-bold text-slate-900">System Settings & Runtime Mode</h1><p className="text-sm text-slate-600">Inspect active backend mode, API endpoint, and demo reset controls.</p></div>
      <ErrorAlert message={error} />
      <div className="gh-panel p-5 space-y-3">
        <h2 className="font-bold text-slate-900 flex items-center gap-2">{isDemoMode ? <Cpu className="w-5 h-5 text-amber-600" /> : <Cloud className="w-5 h-5 text-blue-700" />} Backend Connection Status</h2>
        <div className="grid sm:grid-cols-2 gap-3 text-sm">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Runtime Mode</p><p className="font-bold">{runtimeMode}</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Hospitals Loaded</p><p className="font-bold">{health?.hospitals_loaded ?? '—'}</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Default Timeout</p><p className="font-bold">{health?.default_timeout_seconds ?? 45}s</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Cognito Configured</p><p className="font-bold">{health?.cognito_configured ? 'Yes' : 'No (Local Demo)'}</p></div>
        </div>
      </div>
      <form onSubmit={handleSaveEndpoint} className="gh-panel p-5 space-y-4">
        <h2 className="font-bold text-slate-900">Backend API Endpoint Override</h2>
        <input type="url" className="gh-input font-mono text-xs" value={apiUrl} onChange={(e) => setApiUrl(e.target.value)} />
        <button type="submit" className="gh-btn-primary"><Save className="w-4 h-4" /> Save & Test Connection</button>
      </form>
      {isDemoMode && (
        <div className="gh-panel p-5 space-y-3 border-amber-200 bg-amber-50/40">
          <h2 className="font-bold text-slate-900 flex items-center gap-2"><ShieldCheck className="w-5 h-5 text-amber-700" /> Local Demo Data Controls</h2>
          <button type="button" disabled={busy} onClick={handleResetDemo} className="gh-btn-danger"><RotateCcw className="w-4 h-4" />{busy ? 'Resetting...' : 'Reset Local Demo & Seed Winter Fog Scenario'}</button>
        </div>
      )}
    </div>
  );
}

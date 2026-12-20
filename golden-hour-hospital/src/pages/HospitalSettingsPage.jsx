import React, { useState } from 'react';
import { Cloud, Cpu, Save } from 'lucide-react';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { getApiBaseUrl, setApiBaseUrl } from '../services/api';

export default function HospitalSettingsPage() {
  const { user, isCloudMode, runtimeMode, health, refreshHealth, pushToast } = useHospitalAuth();
  const [url, setUrl] = useState(getApiBaseUrl());

  const handleSave = async (e) => {
    e.preventDefault();
    setApiBaseUrl(url);
    await refreshHealth();
    pushToast(`Shared backend URL updated to ${getApiBaseUrl()}`, 'success');
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div><h1 className="text-2xl font-bold text-slate-900">Hospital Portal Settings</h1><p className="text-sm text-slate-600">Inspect shared backend connection and runtime mode.</p></div>
      <div className="hp-panel p-5 space-y-3">
        <h2 className="font-bold text-slate-900 flex items-center gap-2">{isCloudMode ? <Cloud className="w-5 h-5 text-teal-700" /> : <Cpu className="w-5 h-5 text-amber-600" />} Runtime Status</h2>
        <div className="grid sm:grid-cols-2 gap-3 text-sm">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Mode</p><p className="font-bold">{runtimeMode}</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Authenticated Hospital</p><p className="font-bold">{user?.hospital_id}</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Cognito Configured</p><p className="font-bold">{health?.cognito_configured ? 'Yes' : 'No (Local Demo)'}</p></div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200"><p className="text-xs text-slate-500">Default Timeout</p><p className="font-bold">{health?.default_timeout_seconds ?? 45}s</p></div>
        </div>
      </div>
      <form onSubmit={handleSave} className="hp-panel p-5 space-y-3">
        <h2 className="font-bold text-slate-900">Shared Backend API URL</h2>
        <p className="text-xs text-slate-600">Must point to the exact same backend URL as Website 1 (`http://localhost:8000` locally, or AWS API Gateway URL in Cloud Mode).</p>
        <input type="url" className="hp-input font-mono text-xs" value={url} onChange={(e) => setUrl(e.target.value)} />
        <button type="submit" className="hp-btn-primary"><Save className="w-4 h-4" /> Save &amp; Test Connection</button>
      </form>
    </div>
  );
}

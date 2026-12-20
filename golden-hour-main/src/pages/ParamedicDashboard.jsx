import React from 'react';
import { Link } from 'react-router-dom';
import { Ambulance, Building2, CloudFog, PlusCircle, RefreshCw } from 'lucide-react';
import AnalyticsCard from '../components/AnalyticsCard';
import EmergencyCard from '../components/EmergencyCard';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';

export default function ParamedicDashboard() {
  const { user } = useAuth();
  const isPatient = user?.role === 'PATIENT';
  const { data: emgData, loading, error, refresh } = usePolling(() => api.listEmergencies(), 6000, []);
  const { data: hospData } = usePolling(() => api.discoverHospitals(), 15000, []);
  const { data: ambData } = usePolling(() => api.listAmbulances().catch(() => ({ ambulances: [] })), 12000, []);
  const { data: weather } = usePolling(() => api.getWeather().catch(() => null), 0, []);

  const emergencies = emgData?.emergencies || [];
  const hospitals = hospData?.hospitals || [];
  const ambulances = ambData?.ambulances || [];
  const availAmbulances = ambulances.filter((a) => a.status === 'AVAILABLE').length;
  const activeCount = emergencies.filter((e) => !['CLOSED', 'CANCELLED', 'HANDOVER_RECEIVED'].includes(e.status)).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {isPatient ? 'Patient Emergency Dashboard' : 'Paramedic / Ambulance Dashboard'}
          </h1>
          <p className="text-sm text-slate-600">
            {isPatient
              ? 'Request emergency assistance, view assigned hospital, track simulated ambulance ETA, or cancel when needed.'
              : 'Register an emergency once, track parallel hospital responses, and send pre-arrival handover.'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button type="button" onClick={refresh} className="gh-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
          <Link to="/emergencies/new" className="gh-btn-danger"><PlusCircle className="w-4 h-4" /> {isPatient ? 'Request Emergency Assistance' : 'Register New Emergency'}</Link>
        </div>
      </div>

      {weather && (weather.fog_reported_by_source || weather.cold_wave_advisory) && (
        <div className="rounded-xl bg-orange-50 border border-orange-300 p-3.5 text-xs text-orange-950 flex items-start gap-2.5">
          <CloudFog className="w-5 h-5 text-orange-600 shrink-0 mt-0.5" />
          <div>
            <strong>Winter Fog &amp; Delayed Ambulance Warning:</strong> {weather.condition} ({weather.temperature_c}°C, visibility ~{Math.round(weather.visibility_meters)}m). Expect winter transit delays ({weather.is_demo_data ? 'Simulated Sample Weather' : 'Open-Meteo Live'}).
          </div>
        </div>
      )}

      <ErrorAlert message={error} onRetry={refresh} />

      <div className="grid sm:grid-cols-3 gap-4">
        <AnalyticsCard title={isPatient ? 'Your Active Requests' : 'Active Ambulance Cases'} value={activeCount} subtitle={`${emergencies.length} total registered`} icon={Ambulance} tone="red" />
        <AnalyticsCard title="Simulated Ambulances Ready" value={`${availAmbulances} / ${ambulances.length}`} subtitle="Winter-equipped demo units" icon={Ambulance} tone="navy" />
        <AnalyticsCard title="Nearby Simulated Hospitals" value={hospitals.length} subtitle="Demo facilities in network" icon={Building2} tone="green" />
      </div>

      <div className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900">{isPatient ? 'Your Emergency Requests & Tracking' : 'Emergency Case History & Live Status'}</h2>
        {loading ? <LoadingSpinner /> : emergencies.length === 0 ? (
          <div className="gh-panel p-10 text-center space-y-3">
            <p className="text-slate-600 font-medium">No emergencies registered yet.</p>
            <Link to="/emergencies/new" className="gh-btn-primary">{isPatient ? 'Submit Emergency Request' : 'Register First Emergency'}</Link>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">{emergencies.map((emg) => <EmergencyCard key={emg.emergency_id} emergency={emg} />)}</div>
        )}
      </div>
    </div>
  );
}

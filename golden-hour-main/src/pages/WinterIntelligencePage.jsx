import React, { useState } from 'react';
import { AlertTriangle, CloudFog, CloudSnow, Eye, RefreshCw, ThermometerSnowflake, Wind } from 'lucide-react';
import AnalyticsCard from '../components/AnalyticsCard';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';

export default function WinterIntelligencePage() {
  const [forceDemo, setForceDemo] = useState(false);
  const [coords, setCoords] = useState({ lat: '30.3420', lon: '78.0620' });
  const { data: weather, loading, error, refresh } = usePolling(() => api.getWeather({ lat: coords.lat, lon: coords.lon, demo: forceDemo }), 0, [coords.lat, coords.lon, forceDemo]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-slate-900">Winter Emergency Intelligence</h1><p className="text-sm text-slate-600">Live Open-Meteo feed with automatic DEMO fallback for fog, visibility, and cold-wave awareness.</p></div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex items-center gap-2 text-xs font-semibold bg-white border border-slate-300 px-3 py-2 rounded-lg cursor-pointer"><input type="checkbox" checked={forceDemo} onChange={(e) => setForceDemo(e.target.checked)} /> Simulate Dense Fog Demo Weather</label>
          <button type="button" onClick={refresh} className="gh-btn-primary"><RefreshCw className="w-4 h-4" /> Refresh Weather</button>
        </div>
      </div>
      <div className="gh-panel p-4 flex flex-wrap items-end gap-3">
        <div><label className="block text-xs font-semibold text-slate-700 mb-1">Latitude</label><input type="text" className="gh-input w-36" value={coords.lat} onChange={(e) => setCoords({ ...coords, lat: e.target.value })} /></div>
        <div><label className="block text-xs font-semibold text-slate-700 mb-1">Longitude</label><input type="text" className="gh-input w-36" value={coords.lon} onChange={(e) => setCoords({ ...coords, lon: e.target.value })} /></div>
        <button type="button" onClick={() => setCoords({ lat: '30.3420', lon: '78.0620' })} className="gh-btn-secondary text-xs">Dehradun</button>
        <button type="button" onClick={() => setCoords({ lat: '28.6139', lon: '77.2090' })} className="gh-btn-secondary text-xs">New Delhi</button>
        <button type="button" onClick={() => setCoords({ lat: '31.1048', lon: '77.1734' })} className="gh-btn-secondary text-xs">Shimla</button>
      </div>
      <ErrorAlert message={error} onRetry={refresh} />
      {loading && !weather ? <LoadingSpinner label="Fetching weather..." /> : weather ? (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 rounded-lg bg-navy-900 text-white text-xs">
            <span className="font-bold">Data Source: {weather.is_demo_data ? 'DEMO SAMPLE WEATHER DATA' : 'LIVE OPEN-METEO API'}</span>
            <span>Route Caution Indicator: <strong>{weather.route_risk_indicator}</strong></span>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <AnalyticsCard title="Temperature" value={`${weather.temperature_c}°C`} subtitle={`Feels like ${weather.feels_like_c}°C`} icon={ThermometerSnowflake} tone={weather.cold_wave_advisory ? 'red' : 'navy'} />
            <AnalyticsCard title="Conditions" value={weather.condition} subtitle={`Humidity ${weather.humidity_pct}%`} icon={CloudSnow} tone="navy" />
            <AnalyticsCard title="Visibility" value={`${Math.round(weather.visibility_meters)} m`} subtitle={weather.fog_reported_by_source ? 'Low visibility / fog' : 'Normal'} icon={Eye} tone={weather.fog_reported_by_source ? 'orange' : 'green'} />
            <AnalyticsCard title="Wind Speed" value={`${weather.wind_speed_kmh} km/h`} subtitle={`ETA factor: ${weather.suggested_eta_factor}x`} icon={Wind} tone="navy" />
          </div>
          <div className="space-y-3">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2"><CloudFog className="w-5 h-5 text-blue-700" /> Dispatcher Winter Advisories</h2>
            {(weather.alerts || []).map((a, idx) => (
              <div key={idx} className={`rounded-xl p-4 border flex items-start gap-3 ${a.severity === 'HIGH' ? 'bg-orange-50 border-orange-300 text-orange-950' : 'bg-blue-50 border-blue-200 text-blue-950'}`}>
                <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-orange-600" /><div><p className="font-bold text-sm">{a.title}</p><p className="text-xs mt-1">{a.message}</p></div>
              </div>
            ))}
          </div>
          <div className="rounded-lg bg-slate-200/70 border border-slate-300 p-4 text-xs text-slate-700"><strong>Disclaimer:</strong> {weather.disclaimer}</div>
        </>
      ) : null}
    </div>
  );
}

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Filter, RefreshCw } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import HospitalCard from '../components/HospitalCard';
import LoadingSpinner from '../components/LoadingSpinner';
import MapPanel from '../components/MapPanel';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';
import { FACILITY_LABELS } from '../utils/formatters';

const FILTER_FACILITIES = ['EMERGENCY', 'ICU', 'TRAUMA_CARE', 'CARDIOLOGY', 'NEUROLOGY', 'PEDIATRIC_EMERGENCY', 'COLD_TRAUMA_WARMING'];

export default function MapPage() {
  const navigate = useNavigate();
  const [activeFacilities, setActiveFacilities] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const { data: hospData, loading, error, refresh } = usePolling(() => api.discoverHospitals({ lat: 30.342, lon: 78.062, facilities: activeFacilities.join(','), status: statusFilter || undefined }), 15000, [activeFacilities.join(','), statusFilter]);
  const { data: emgData } = usePolling(() => api.listEmergencies().catch(() => ({ emergencies: [] })), 10000, []);
  const hospitals = hospData?.hospitals || [];
  const emergencies = emgData?.emergencies || [];

  const toggleFacility = (fac) => setActiveFacilities((prev) => (prev.includes(fac) ? prev.filter((f) => f !== fac) : [...prev, fac]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold text-slate-900">Smart Hospital Discovery & Interactive Map</h1><p className="text-sm text-slate-600">Filter simulated hospitals by ICU, trauma, cardiology, neurology, or pediatric emergency.</p></div>
        <button type="button" onClick={refresh} className="gh-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
      </div>
      <div className="gh-panel p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="text-xs font-bold uppercase text-slate-600 flex items-center gap-1.5"><Filter className="w-4 h-4 text-blue-700" /> Facility Filters</span>
          <select className="gh-input w-auto text-xs py-1.5" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}><option value="">All Statuses</option><option value="AVAILABLE">AVAILABLE</option><option value="LIMITED">LIMITED</option><option value="FULL">FULL</option></select>
        </div>
        <div className="flex flex-wrap gap-2">
          {FILTER_FACILITIES.map((fac) => (
            <button key={fac} type="button" onClick={() => toggleFacility(fac)} className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${activeFacilities.includes(fac) ? 'bg-blue-700 text-white border-blue-800' : 'bg-slate-50 text-slate-700 border-slate-300'}`}>{FACILITY_LABELS[fac]}</button>
          ))}
        </div>
      </div>
      <ErrorAlert message={error} onRetry={refresh} />
      <div className="gh-panel p-3"><MapPanel ambulances={emergencies} hospitals={hospitals} heightClass="h-[420px]" onHospitalClick={(h) => navigate(`/hospitals/${h.hospital_id}`)} /></div>
      {loading ? <LoadingSpinner /> : <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">{hospitals.map((h) => <HospitalCard key={h.hospital_id} hospital={h} />)}</div>}
    </div>
  );
}

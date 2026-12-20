import React, { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import StatusBadge from '../components/StatusBadge';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';
import { extractApiError, FACILITY_LABELS, formatDateTime } from '../utils/formatters';

const ALL_FACILITIES = Object.keys(FACILITY_LABELS);

export default function AvailabilityManagementPage() {
  const { user, pushToast } = useHospitalAuth();
  const hid = user?.hospital_id;
  const { data, error, refresh } = usePolling(() => hospitalApi.getHospitalProfile(hid), 15000, [hid]);

  const [form, setForm] = useState({
    emergency_beds: 0,
    icu_beds: 0,
    status: 'AVAILABLE',
    preparation_status: 'STANDBY',
    specialist_availability: {},
    facilities: ['EMERGENCY'],
  });
  const [saving, setSaving] = useState(false);
  const [saveErr, setSaveErr] = useState('');

  useEffect(() => {
    if (data?.hospital) {
      setForm({
        emergency_beds: data.hospital.emergency_beds ?? 0,
        icu_beds: data.hospital.icu_beds ?? 0,
        status: data.hospital.status || 'AVAILABLE',
        preparation_status: data.hospital.preparation_status || 'STANDBY',
        specialist_availability: data.hospital.specialist_availability || {},
        facilities: data.hospital.facilities || ['EMERGENCY'],
      });
    }
  }, [data?.hospital?.hospital_id, data?.hospital?.last_updated]);

  const toggleFacility = (fac) => {
    setForm((prev) => {
      const next = prev.facilities.includes(fac)
        ? prev.facilities.filter((f) => f !== fac)
        : [...prev.facilities, fac];
      return { ...prev, facilities: next.length ? next : ['EMERGENCY'] };
    });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaveErr('');
    try {
      await hospitalApi.updateAvailability(hid, {
        ...form,
        emergency_beds: Number(form.emergency_beds),
        icu_beds: Number(form.icu_beds),
      });
      pushToast('Hospital capacity & services saved to shared backend!', 'success');
      refresh();
    } catch (err) {
      setSaveErr(extractApiError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Hospital Capacity &amp; Services Management</h1>
          <p className="text-sm text-slate-600">Changes update the Hospital Ranking Engine on Website 1 immediately.</p>
        </div>
        <StatusBadge status={form.status} />
      </div>

      <ErrorAlert message={error || saveErr} onRetry={refresh} />

      <form onSubmit={handleSave} className="hp-panel p-6 space-y-5">
        <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
          <strong>Disclaimer:</strong> Values below represent hospital-reported demonstration capacity, not certified live bed telemetry.
          {data?.hospital?.last_updated && ` Last updated: ${formatDateTime(data.hospital.last_updated)}`}
        </p>

        <div className="grid sm:grid-cols-2 gap-4">
          <div><label className="block text-xs font-semibold text-slate-700 mb-1">Emergency Bed Count</label><input type="number" min="0" max="500" className="hp-input" value={form.emergency_beds} onChange={(e) => setForm({ ...form, emergency_beds: e.target.value })} /></div>
          <div><label className="block text-xs font-semibold text-slate-700 mb-1">ICU Bed Count</label><input type="number" min="0" max="500" className="hp-input" value={form.icu_beds} onChange={(e) => setForm({ ...form, icu_beds: e.target.value })} /></div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Hospital Operational Status</label>
            <select className="hp-input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="AVAILABLE">AVAILABLE</option>
              <option value="LIMITED">LIMITED</option>
              <option value="FULL">FULL</option>
              <option value="DIVERTING">DIVERTING</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Bay Preparation Status</label>
            <select className="hp-input" value={form.preparation_status} onChange={(e) => setForm({ ...form, preparation_status: e.target.value })}>
              <option value="STANDBY">STANDBY</option>
              <option value="PREPARING_BAY">PREPARING BAY</option>
              <option value="TEAM_READY">TEAM READY</option>
              <option value="RECEIVING_PATIENT">RECEIVING PATIENT</option>
            </select>
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold text-slate-700 mb-2">Emergency Services Offered</p>
          <div className="flex flex-wrap gap-2">
            {ALL_FACILITIES.map((fac) => (
              <button
                key={fac}
                type="button"
                onClick={() => toggleFacility(fac)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                  form.facilities.includes(fac) ? 'bg-teal-700 text-white border-teal-800' : 'bg-slate-50 text-slate-700 border-slate-300'
                }`}
              >
                {FACILITY_LABELS[fac]}
              </button>
            ))}
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold text-slate-700 mb-2">Specialist Availability</p>
          <div className="grid sm:grid-cols-2 gap-2">
            {Object.entries(form.specialist_availability).map(([spec, ok]) => (
              <label key={spec} className="flex items-center gap-2 text-xs p-2.5 rounded-lg bg-slate-50 border border-slate-200 cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(ok)}
                  onChange={(e) => setForm({ ...form, specialist_availability: { ...form.specialist_availability, [spec]: e.target.checked } })}
                />
                <span>{spec.replace(/_/g, ' ')}</span>
              </label>
            ))}
          </div>
        </div>

        <button type="submit" disabled={saving} className="hp-btn-primary">
          <Save className="w-4 h-4" /> {saving ? 'Saving...' : 'Save Availability & Services'}
        </button>
      </form>
    </div>
  );
}

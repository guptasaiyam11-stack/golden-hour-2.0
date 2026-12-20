import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, CheckCircle2, CloudFog, Crosshair, Loader2, Mic, MicOff, Send, Sparkles, UserCheck } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import HospitalCard from '../components/HospitalCard';
import { useNotifications } from '../context/NotificationContext';
import { useSpeechInput } from '../hooks/useSpeechInput';
import { api } from '../services/api';
import { CATEGORY_LABELS, extractApiError, FACILITY_LABELS } from '../utils/formatters';

const ALL_FACILITIES = Object.keys(FACILITY_LABELS);
const makeIdempotencyKey = () => `emg-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;

export default function EmergencyRegistrationPage() {
  const navigate = useNavigate();
  const { pushToast } = useNotifications();
  const topRef = useRef(null);
  const [idempotencyKey, setIdempotencyKey] = useState(makeIdempotencyKey);

  const [form, setForm] = useState({
    patient_name: '', patient_id: '', age: '', category: 'TRAUMA_ACCIDENT', priority: 'CRITICAL',
    description: '', allergies: 'None reported', medical_history: 'None reported',
    first_aid_given: 'Thermal blanket applied, vitals monitored', ambulance_unit: 'AMB-WINTER-108',
    ambulance_location: 'Rajpur Fog Corridor, Dehradun (Manual Entry)', latitude: '30.3420', longitude: '78.0620',
    required_facilities: ['EMERGENCY', 'TRAUMA_CARE', 'ICU'], timeout_seconds: 45, auto_dispatch_referrals: true,
  });

  const [nearbyHospitals, setNearbyHospitals] = useState([]);
  const [selectedHospitals, setSelectedHospitals] = useState([]);
  const [weather, setWeather] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [extractResult, setExtractResult] = useState(null);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [successMsg, setSuccessMsg] = useState('');
  const [gpsStatus, setGpsStatus] = useState('');

  const { supported: speechSupported, listening, speechError, start: startVoice, stop: stopVoice } = useSpeechInput({
    lang: 'en-IN',
    onTranscript: (text) => {
      setForm((prev) => ({ ...prev, description: prev.description ? `${prev.description} ${text}` : text }));
      pushToast('Voice transcript added to emergency description.', 'success');
    },
  });

  useEffect(() => {
    api.getWeather({ lat: form.latitude, lon: form.longitude }).then(setWeather).catch(() => {});
  }, [form.latitude, form.longitude]);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.discoverHospitals({ lat: form.latitude, lon: form.longitude, facilities: form.required_facilities.join(',') });
        const list = res.hospitals || [];
        setNearbyHospitals(list);
        setSelectedHospitals(list.filter((h) => h.status !== 'FULL').slice(0, 3).map((h) => h.hospital_id));
      } catch { /* wait for valid coordinates */ }
    })();
  }, [form.latitude, form.longitude, form.required_facilities]);

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    setFieldErrors((prev) => ({ ...prev, [key]: '' }));
    setIdempotencyKey(makeIdempotencyKey());
  };

  const toggleFacility = (fac) => {
    setForm((prev) => {
      const next = prev.required_facilities.includes(fac) ? prev.required_facilities.filter((f) => f !== fac) : [...prev.required_facilities, fac];
      return { ...prev, required_facilities: next.length ? next : ['EMERGENCY'] };
    });
  };

  const toggleHospital = (hid) => setSelectedHospitals((prev) => (prev.includes(hid) ? prev.filter((id) => id !== hid) : [...prev, hid].slice(0, 5)));

  const detectGPS = () => {
    if (!navigator.geolocation) { setGpsStatus('Browser Geolocation unavailable. Enter coordinates manually.'); return; }
    setGpsStatus('Fetching GPS coordinates...');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = pos.coords.latitude.toFixed(6);
        const lon = pos.coords.longitude.toFixed(6);
        setForm((prev) => ({ ...prev, latitude: lat, longitude: lon, ambulance_location: `Browser GPS (${lat}, ${lon})` }));
        setGpsStatus('GPS location captured.');
      },
      () => setGpsStatus('GPS permission denied or unavailable. Using manual entry.'),
      { timeout: 6000 }
    );
  };

  const runTextExtract = async () => {
    if (!form.description || form.description.trim().length < 5) { setError('Enter or dictate at least 5 characters first.'); return; }
    setError('');
    setExtracting(true);
    try {
      const res = await api.extractEmergencyText(form.description);
      setExtractResult(res);
      setForm((prev) => ({
        ...prev,
        age: res.extracted_fields.age ?? prev.age,
        category: res.extracted_fields.suggested_category || prev.category,
        allergies: res.extracted_fields.allergies_detected && res.extracted_fields.allergies_detected !== 'None mentioned' ? res.extracted_fields.allergies_detected : prev.allergies,
        required_facilities: res.extracted_fields.suggested_facilities?.length ? res.extracted_fields.suggested_facilities : prev.required_facilities,
      }));
      pushToast('Structured fields suggested for review (rule-based non-clinical helper).', 'info');
    } catch (err) { setError(extractApiError(err)); } finally { setExtracting(false); }
  };

  const fillWinterSample = () => {
    setFieldErrors({}); setError(''); setIdempotencyKey(makeIdempotencyKey());
    setForm({
      patient_name: 'Aarav Sharma (Fictional)', patient_id: 'DEMO-PT-WIN-01', age: '34', category: 'TRAUMA_ACCIDENT', priority: 'CRITICAL',
      description: 'Dense fog road skidding accident near Rajpur junction. 34 year old male with suspected right leg fracture and mild hypothermia. Allergic to Penicillin.',
      allergies: 'Penicillin (Fictional)', medical_history: 'Mild asthma (Fictional)', first_aid_given: 'Cervical collar, warming blanket, right leg splint, O2 4L/min',
      ambulance_unit: 'AMB-WINTER-108', ambulance_location: 'Rajpur-Sahastradhara Fog Corridor, Dehradun (Demo)',
      latitude: '30.3420', longitude: '78.0620', required_facilities: ['EMERGENCY', 'TRAUMA_CARE', 'ICU'], timeout_seconds: 45, auto_dispatch_referrals: true,
    });
  };

  const validateClientForm = () => {
    const errs = {};
    if (!form.patient_name.trim() && !form.patient_id.trim()) errs.patient_name = 'Enter a fictional Patient Name or an Anonymous Patient ID.';
    if (!form.description.trim() || form.description.trim().length < 5) errs.description = 'Enter an emergency description (at least 5 characters).';
    const lat = Number(form.latitude); const lon = Number(form.longitude);
    if (Number.isNaN(lat) || lat < -90 || lat > 90) errs.latitude = 'Latitude must be between -90 and 90.';
    if (Number.isNaN(lon) || lon < -180 || lon > 180) errs.longitude = 'Longitude must be between -180 and 180.';
    if (form.age !== '' && (Number.isNaN(Number(form.age)) || Number(form.age) < 0 || Number(form.age) > 125)) errs.age = 'Age must be between 0 and 125.';
    return errs;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError(''); setSuccessMsg('');
    const errs = validateClientForm();
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) {
      const firstMsg = Object.values(errs)[0];
      setError(`Please fix the highlighted fields: ${firstMsg}`);
      pushToast(firstMsg, 'error');
      topRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        patient_name: form.patient_name.trim(),
        patient_id: form.patient_id.trim(),
        description: form.description.trim(),
        age: form.age === '' ? null : Number(form.age),
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        timeout_seconds: Number(form.timeout_seconds),
        hospital_ids: form.auto_dispatch_referrals && selectedHospitals.length ? selectedHospitals : undefined,
      };
      const res = await api.createEmergency(payload, idempotencyKey);
      const emgId = res?.emergency?.emergency_id;
      const refCount = res?.referrals?.created?.length || 0;
      const msg = res?.duplicate_prevented
        ? `Duplicate prevented — opened existing emergency ${emgId}.`
        : `Emergency ${emgId} registered${refCount ? ` & referred to ${refCount} hospital(s)` : ''}!`;
      setSuccessMsg(msg);
      pushToast(msg, 'success');
      setTimeout(() => navigate(`/emergencies/${emgId}`), 350);
    } catch (err) {
      const msg = extractApiError(err);
      setError(msg);
      pushToast(msg, 'error');
      topRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div ref={topRef} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Register Emergency &amp; Initiate Parallel Referrals</h1>
          <p className="text-sm text-slate-600">Enter patient info once. Priority is explicitly entered — never automated medical diagnosis.</p>
        </div>
        <button type="button" onClick={fillWinterSample} className="gh-btn-secondary"><Sparkles className="w-4 h-4 text-blue-700" /> Load Fictional Winter Fog Case</button>
      </div>

      {weather && (weather.fog_reported_by_source || weather.cold_wave_advisory) && (
        <div className="rounded-xl bg-orange-50 border border-orange-300 p-3.5 text-xs text-orange-950 flex items-start gap-2.5">
          <CloudFog className="w-5 h-5 text-orange-600 shrink-0 mt-0.5" />
          <div>
            <strong>Winter Weather Advisory ({weather.is_demo_data ? 'Simulated Sample Weather' : 'Open-Meteo Live'}):</strong>{' '}
            {weather.condition} ({weather.temperature_c}°C, visibility ~{Math.round(weather.visibility_meters)}m). Delayed ambulance response warning active ({weather.suggested_eta_factor}x winter ETA buffer applied).
          </div>
        </div>
      )}

      <ErrorAlert message={error || speechError} />
      {successMsg && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 flex items-center gap-2.5 text-sm font-semibold text-emerald-800">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" /><span>{successMsg}</span>
        </div>
      )}

      <form noValidate onSubmit={handleSubmit} className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-5">
          <div className="gh-panel p-5 space-y-4">
            <h2 className="font-bold text-slate-900 flex items-center gap-2"><UserCheck className="w-4 h-4 text-blue-700" /> Patient &amp; Emergency Details</h2>
            <div className="grid sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Patient Name *</label>
                <input type="text" className={`gh-input ${fieldErrors.patient_name ? 'border-red-500 ring-1 ring-red-200' : ''}`} placeholder="Fictional name" value={form.patient_name} onChange={(e) => updateField('patient_name', e.target.value)} />
                {fieldErrors.patient_name && <p className="mt-1 text-xs text-red-600">{fieldErrors.patient_name}</p>}
              </div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Anonymous Patient ID</label><input type="text" className="gh-input" placeholder="e.g. ANON-WIN-04" value={form.patient_id} onChange={(e) => updateField('patient_id', e.target.value)} /></div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Patient Age</label>
                <input type="number" min="0" max="125" className={`gh-input ${fieldErrors.age ? 'border-red-500' : ''}`} value={form.age} onChange={(e) => updateField('age', e.target.value)} />
                {fieldErrors.age && <p className="mt-1 text-xs text-red-600">{fieldErrors.age}</p>}
              </div>
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Emergency Category</label><select className="gh-input" value={form.category} onChange={(e) => updateField('category', e.target.value)}>{Object.entries(CATEGORY_LABELS).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Explicit Priority</label><select className="gh-input" value={form.priority} onChange={(e) => updateField('priority', e.target.value)}><option value="CRITICAL">CRITICAL</option><option value="HIGH">HIGH</option><option value="MODERATE">MODERATE</option><option value="LOW">LOW</option></select></div>
            </div>
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                <label className="text-xs font-semibold text-slate-700">Emergency Description * (min 5 chars)</label>
                <div className="flex items-center gap-2">
                  <button type="button" onClick={listening ? stopVoice : startVoice} className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-semibold border ${listening ? 'bg-red-600 text-white border-red-700' : 'bg-slate-100 text-slate-700 border-slate-300'}`}>{listening ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}{listening ? 'Stop Voice' : speechSupported ? 'Voice Input' : 'Voice'}</button>
                  <button type="button" disabled={extracting} onClick={runTextExtract} className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-semibold bg-blue-50 text-blue-800 border border-blue-200"><Sparkles className="w-3.5 h-3.5" />{extracting ? 'Extracting...' : 'Auto-Structure Text'}</button>
                </div>
              </div>
              <textarea rows={3} className={`gh-input ${fieldErrors.description ? 'border-red-500 ring-1 ring-red-200' : ''}`} placeholder="Describe incident, injuries, visibility/cold exposure..." value={form.description} onChange={(e) => updateField('description', e.target.value)} />
              {fieldErrors.description && <p className="mt-1 text-xs text-red-600">{fieldErrors.description}</p>}
              {extractResult && <p className="mt-1.5 text-[11px] text-blue-800 bg-blue-50 border border-blue-100 rounded p-2"><strong>{extractResult.mode}:</strong> {extractResult.safety_disclaimer}</p>}
            </div>
            <div className="grid sm:grid-cols-3 gap-4">
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Known Allergies</label><input type="text" className="gh-input" value={form.allergies} onChange={(e) => updateField('allergies', e.target.value)} /></div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Medical History</label><input type="text" className="gh-input" value={form.medical_history} onChange={(e) => updateField('medical_history', e.target.value)} /></div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">First-Aid Given</label><input type="text" className="gh-input" value={form.first_aid_given} onChange={(e) => updateField('first_aid_given', e.target.value)} /></div>
            </div>
          </div>

          <div className="gh-panel p-5 space-y-4">
            <h2 className="font-bold text-slate-900">Mandatory Facilities &amp; Location</h2>
            <div className="flex flex-wrap gap-2">
              {ALL_FACILITIES.map((fac) => (
                <button key={fac} type="button" onClick={() => toggleFacility(fac)} className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${form.required_facilities.includes(fac) ? 'bg-blue-700 text-white border-blue-800' : 'bg-slate-50 text-slate-700 border-slate-300'}`}>{FACILITY_LABELS[fac]}</button>
              ))}
            </div>
            <div className="grid sm:grid-cols-3 gap-4 pt-2">
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Ambulance Unit</label><input type="text" className="gh-input" value={form.ambulance_unit} onChange={(e) => updateField('ambulance_unit', e.target.value)} /></div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Latitude *</label><input type="number" step="any" className={`gh-input ${fieldErrors.latitude ? 'border-red-500' : ''}`} value={form.latitude} onChange={(e) => updateField('latitude', e.target.value)} /></div>
              <div><label className="block text-xs font-semibold text-slate-700 mb-1">Longitude *</label><input type="number" step="any" className={`gh-input ${fieldErrors.longitude ? 'border-red-500' : ''}`} value={form.longitude} onChange={(e) => updateField('longitude', e.target.value)} /></div>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <input type="text" className="gh-input flex-1" value={form.ambulance_location} onChange={(e) => updateField('ambulance_location', e.target.value)} />
              <button type="button" onClick={detectGPS} className="gh-btn-secondary shrink-0"><Crosshair className="w-4 h-4 text-blue-700" /> Use Browser GPS</button>
            </div>
            {gpsStatus && <p className="text-xs text-slate-500">{gpsStatus}</p>}
          </div>
        </div>

        <div className="space-y-4">
          <div className="gh-panel p-5 space-y-4">
            <h2 className="font-bold text-slate-900">Parallel Referral Settings</h2>
            <label className="flex items-center gap-2 text-sm font-medium text-slate-800 cursor-pointer">
              <input type="checkbox" checked={form.auto_dispatch_referrals} onChange={(e) => setForm({ ...form, auto_dispatch_referrals: e.target.checked })} />
              Send parallel referrals immediately on submit
            </label>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Escalation Timeout ({form.timeout_seconds}s)</label>
              <input type="range" min="30" max="60" step="5" value={form.timeout_seconds} onChange={(e) => setForm({ ...form, timeout_seconds: Number(e.target.value) })} className="w-full" />
            </div>
            <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 text-xs space-y-1">
              <p className="font-bold text-slate-800">Request Summary</p>
              <p><strong>Patient:</strong> {form.patient_name || form.patient_id || '(Required)'}</p>
              <p><strong>Priority:</strong> {form.priority} | <strong>Hospitals:</strong> {selectedHospitals.length} selected</p>
            </div>
            {error && (
              <div className="rounded-lg bg-red-50 border border-red-200 p-2.5 text-xs text-red-700 flex items-start gap-1.5">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-600" /><span>{error}</span>
              </div>
            )}
            <button type="submit" disabled={submitting} className="gh-btn-danger w-full py-3">
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              {submitting ? 'Registering & Dispatching...' : 'Register Emergency & Send Referrals'}
            </button>
          </div>
          <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
            <h3 className="text-sm font-bold text-slate-900">Matching Simulated Hospitals ({nearbyHospitals.length})</h3>
            {nearbyHospitals.map((h) => <HospitalCard key={h.hospital_id} hospital={h} selected={selectedHospitals.includes(h.hospital_id)} onToggleSelect={toggleHospital} />)}
          </div>
        </div>
      </form>
    </div>
  );
}

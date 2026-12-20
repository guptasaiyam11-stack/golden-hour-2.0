import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Building2, ExternalLink, KeyRound, ShieldCheck, Sparkles } from 'lucide-react';
import ErrorAlert from '../components/ErrorAlert';
import ModeBanner from '../components/ModeBanner';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { hospitalApi, MAIN_PLATFORM_URL } from '../services/api';
import { extractApiError } from '../utils/formatters';

export default function HospitalLoginPage() {
  const { isDemoMode, loginDemoHospital, loginCognito } = useHospitalAuth();
  const navigate = useNavigate();
  const [hospitals, setHospitals] = useState([]);
  const [loadingHosps, setLoadingHosps] = useState(true);
  const [jwtToken, setJwtToken] = useState('');
  const [busyId, setBusyId] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const res = await hospitalApi.listDemoHospitals();
        setHospitals(res.hospitals || []);
      } catch (err) {
        setError(extractApiError(err));
      } finally {
        setLoadingHosps(false);
      }
    })();
  }, []);

  const handleDemoSelect = async (h) => {
    setError('');
    setBusyId(h.hospital_id);
    try {
      await loginDemoHospital(h.hospital_id, `${h.name} Desk`);
      navigate('/inbox');
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setBusyId('');
    }
  };

  const handleCognito = async (e) => {
    e.preventDefault();
    setError('');
    setBusyId('cognito');
    try {
      await loginCognito(jwtToken.trim());
      navigate('/dashboard');
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setBusyId('');
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <ModeBanner />
      <div className="max-w-6xl w-full mx-auto p-6 space-y-6">
        <div className="bg-clinical-900 text-white rounded-2xl p-6 md:p-8 flex flex-wrap items-center justify-between gap-4 shadow-lg">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-teal-500 text-clinical-950 flex items-center justify-center shadow">
              <Building2 className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight">Golden Hour 2.0 – Hospital Portal</h1>
              <p className="text-sm text-teal-200">Dedicated portal for emergency hospital desks. Receive referrals, manage capacity, and confirm handovers.</p>
            </div>
          </div>
          <a href={MAIN_PLATFORM_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold border border-white/20">
            Ambulance / Dispatcher Platform <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>

        <ErrorAlert message={error} />

        {isDemoMode && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-amber-600" /> Local Demo Hospital Selector (Fictional Accounts)
              </h2>
              <span className="text-xs text-slate-500 flex items-center gap-1">
                <ShieldCheck className="w-4 h-4 text-teal-700" /> Hospital A cannot access Hospital B&apos;s referrals
              </span>
            </div>
            {loadingHosps ? (
              <div className="hp-panel p-8 text-center text-sm text-slate-500">Connecting to shared backend...</div>
            ) : (
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {hospitals.map((h) => (
                  <button
                    key={h.hospital_id}
                    type="button"
                    disabled={Boolean(busyId)}
                    onClick={() => handleDemoSelect(h)}
                    className="hp-panel p-4 text-left hover:border-teal-600 hover:shadow-md transition flex flex-col justify-between gap-2"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">{h.hospital_id}</span>
                        <span className="text-[11px] font-semibold text-slate-500">ER: {h.emergency_beds} | ICU: {h.icu_beds}</span>
                      </div>
                      <p className="mt-2 font-bold text-sm text-slate-900">{h.name}</p>
                      <p className="text-xs text-slate-500 mt-0.5">{h.address}</p>
                    </div>
                    <span className="text-xs font-bold text-teal-700">
                      {busyId === h.hospital_id ? 'Signing in...' : 'Open Hospital Desk →'}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        <form onSubmit={handleCognito} className="hp-panel p-6 max-w-xl space-y-4">
          <h2 className="font-bold text-slate-900 flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-teal-700" /> Cloud Mode – Authorized Hospital Staff Sign In (Cognito JWT)
          </h2>
          <p className="text-xs text-slate-600">
            In deployed AWS Cloud Mode, hospital identity (`custom:hospital_id`) is verified server-side via Amazon Cognito JWT claims.
          </p>
          <textarea
            rows={3}
            required
            className="hp-input font-mono text-xs"
            placeholder="Paste Cognito Hospital JWT Token..."
            value={jwtToken}
            onChange={(e) => setJwtToken(e.target.value)}
          />
          <button type="submit" disabled={Boolean(busyId)} className="hp-btn-primary">
            {busyId === 'cognito' ? 'Verifying...' : 'Sign In with Cognito Token'}
          </button>
        </form>
      </div>
    </div>
  );
}

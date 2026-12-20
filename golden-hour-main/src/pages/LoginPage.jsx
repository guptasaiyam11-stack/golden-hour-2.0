import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, KeyRound, ShieldCheck } from 'lucide-react';
import DemoBanner from '../components/DemoBanner';
import ErrorAlert from '../components/ErrorAlert';
import { useAuth } from '../context/AuthContext';
import { extractApiError } from '../utils/formatters';

export default function LoginPage() {
  const { isDemoMode, loginWithCognitoToken } = useAuth();
  const [jwtToken, setJwtToken] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();

  const handleCognitoSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await loginWithCognitoToken(jwtToken.trim());
      if (user.role === 'HOSPITAL') navigate('/hospital');
      else if (user.role === 'PARAMEDIC') navigate('/paramedic');
      else navigate('/dispatcher');
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <DemoBanner />
      <div className="flex-1 flex items-center justify-center p-4">
        <div className="max-w-md w-full gh-panel p-6 space-y-6">
          <div className="text-center space-y-2">
            <div className="w-12 h-12 rounded-xl bg-navy-900 text-white mx-auto flex items-center justify-center"><Activity className="w-6 h-6 text-red-400" /></div>
            <h1 className="text-xl font-bold text-slate-900">Golden Hour 2.0 Sign In</h1>
            <p className="text-xs text-slate-500">Use Cognito JWT authentication in deployed AWS mode, or instant Demo Role Access in local demo mode.</p>
          </div>
          <ErrorAlert message={error} />
          {isDemoMode && (
            <div className="rounded-lg bg-blue-50 border border-blue-200 p-4 space-y-3">
              <div className="flex items-center gap-2 text-blue-900 font-semibold text-sm"><ShieldCheck className="w-4 h-4 text-blue-700" /><span>Local / Hackathon Demo Access Enabled</span></div>
              <p className="text-xs text-blue-800">Sign in instantly as Paramedic, Dispatcher, Admin, or any simulated Hospital (HOSP-A through HOSP-J).</p>
              <Link to="/roles" className="gh-btn-primary w-full">Open Demo Role Selector</Link>
            </div>
          )}
          <form onSubmit={handleCognitoSubmit} className="space-y-4 pt-2 border-t border-slate-200">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">AWS Cognito ID / Access JWT Token</label>
              <textarea rows={3} value={jwtToken} onChange={(e) => setJwtToken(e.target.value)} placeholder="Paste verified Cognito JWT token..." className="gh-input font-mono text-xs" required />
            </div>
            <button type="submit" disabled={submitting} className="gh-btn-secondary w-full"><KeyRound className="w-4 h-4" />{submitting ? 'Verifying Token...' : 'Sign In with Cognito Token'}</button>
          </form>
          <div className="text-center text-xs text-slate-500">
            <Link to="/" className="text-blue-700 hover:underline">Back to Landing Page</Link> &bull; <Link to="/track" className="text-blue-700 hover:underline">Family Tracking Portal</Link>
          </div>
        </div>
      </div>
    </div>
  );
}

import React, { createContext, useContext, useEffect, useState } from 'react';
import { hospitalApi } from '../services/api';

const HospitalAuthContext = createContext(null);

export function HospitalAuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('gh2_hosp_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [toasts, setToasts] = useState([]);

  const pushToast = (message, type = 'info') => {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts((prev) => [...prev.slice(-3), { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 4500);
  };

  const refreshHealth = async () => {
    try {
      setHealth(await hospitalApi.getHealth());
    } catch {
      setHealth({ runtime_mode: 'OFFLINE', app_mode: 'local', demo_mode: true });
    }
  };

  useEffect(() => {
    (async () => {
      await refreshHealth();
      if (localStorage.getItem('gh2_hosp_auth_token')) {
        try {
          const me = await hospitalApi.getMe();
          if (me.user?.role !== 'HOSPITAL' || !me.user?.hospital_id) {
            throw new Error('Hospital identity required');
          }
          setUser(me.user);
          localStorage.setItem('gh2_hosp_user', JSON.stringify(me.user));
        } catch {
          localStorage.removeItem('gh2_hosp_auth_token');
          localStorage.removeItem('gh2_hosp_user');
          setUser(null);
        }
      }
      setLoading(false);
    })();
  }, []);

  const loginDemoHospital = async (hospitalId, displayName) => {
    const res = await hospitalApi.demoHospitalLogin(hospitalId, displayName);
    localStorage.setItem('gh2_hosp_auth_token', res.token);
    const normalized = {
      user_id: res.user.sub,
      role: 'HOSPITAL',
      hospital_id: res.user.hospital_id,
      name: res.user.name,
      auth_mode: 'LOCAL_DEMO',
    };
    localStorage.setItem('gh2_hosp_user', JSON.stringify(normalized));
    setUser(normalized);
    pushToast(`Signed in to ${normalized.name}`, 'success');
    return normalized;
  };

  const loginCognito = async (jwtToken) => {
    localStorage.setItem('gh2_hosp_auth_token', jwtToken);
    const me = await hospitalApi.getMe();
    if (me.user?.role !== 'HOSPITAL' || !me.user?.hospital_id) {
      localStorage.removeItem('gh2_hosp_auth_token');
      throw new Error('This account is not an authorized HOSPITAL user with a verified hospital_id.');
    }
    localStorage.setItem('gh2_hosp_user', JSON.stringify(me.user));
    setUser(me.user);
    pushToast(`Authenticated via Cognito (${me.user.hospital_id})`, 'success');
    return me.user;
  };

  const logout = () => {
    localStorage.removeItem('gh2_hosp_auth_token');
    localStorage.removeItem('gh2_hosp_user');
    setUser(null);
  };

  return (
    <HospitalAuthContext.Provider
      value={{
        user,
        health,
        loading,
        isCloudMode: health?.app_mode === 'cloud',
        isDemoMode: health ? Boolean(health.demo_mode) : true,
        runtimeMode: health?.runtime_mode || 'LOCAL DEMO MODE',
        loginDemoHospital,
        loginCognito,
        logout,
        refreshHealth,
        pushToast,
      }}
    >
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm">
        {toasts.map((t) => (
          <div key={t.id} className={`px-4 py-3 rounded-lg shadow-lg text-sm font-medium border ${t.type === 'error' ? 'bg-red-600 text-white border-red-700' : t.type === 'success' ? 'bg-emerald-600 text-white border-emerald-700' : 'bg-clinical-900 text-white border-clinical-700'}`}>
            {t.message}
          </div>
        ))}
      </div>
    </HospitalAuthContext.Provider>
  );
}

export function useHospitalAuth() {
  const ctx = useContext(HospitalAuthContext);
  if (!ctx) throw new Error('useHospitalAuth must be used inside HospitalAuthProvider');
  return ctx;
}

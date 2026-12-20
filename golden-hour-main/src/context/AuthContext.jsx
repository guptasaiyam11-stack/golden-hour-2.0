import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('gh2_main_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshHealth = async () => {
    try {
      setHealth(await api.getHealth());
    } catch {
      setHealth({ runtime_mode: 'OFFLINE', app_mode: 'local', demo_mode: true });
    }
  };

  useEffect(() => {
    (async () => {
      await refreshHealth();
      if (localStorage.getItem('gh2_main_auth_token')) {
        try {
          const me = await api.getMe();
          if (me.user?.role === 'HOSPITAL') {
            localStorage.removeItem('gh2_main_auth_token');
            localStorage.removeItem('gh2_main_user');
            setUser(null);
          } else {
            setUser(me.user);
            localStorage.setItem('gh2_main_user', JSON.stringify(me.user));
          }
        } catch {
          localStorage.removeItem('gh2_main_auth_token');
          localStorage.removeItem('gh2_main_user');
          setUser(null);
        }
      }
      setLoading(false);
    })();
  }, []);

  const loginDemo = async (role, displayName = null) => {
    if (String(role).toUpperCase() === 'HOSPITAL') {
      throw new Error('Hospital staff must sign in via the separate Golden Hour Hospital Portal.');
    }
    const res = await api.demoLogin({ role, display_name: displayName || undefined });
    localStorage.setItem('gh2_main_auth_token', res.token);
    const normalized = {
      user_id: res.user.sub,
      role: res.user.role,
      name: res.user.name,
      auth_mode: 'LOCAL_DEMO',
    };
    localStorage.setItem('gh2_main_user', JSON.stringify(normalized));
    setUser(normalized);
    return normalized;
  };

  const loginWithCognitoToken = async (jwtToken) => {
    localStorage.setItem('gh2_main_auth_token', jwtToken);
    const me = await api.getMe();
    if (me.user?.role === 'HOSPITAL') {
      localStorage.removeItem('gh2_main_auth_token');
      throw new Error('Hospital accounts must sign in on the dedicated Hospital Portal website.');
    }
    localStorage.setItem('gh2_main_user', JSON.stringify(me.user));
    setUser(me.user);
    return me.user;
  };

  const logout = () => {
    localStorage.removeItem('gh2_main_auth_token');
    localStorage.removeItem('gh2_main_user');
    setUser(null);
  };

  const isCloudMode = health?.app_mode === 'cloud';

  return (
    <AuthContext.Provider
      value={{
        user,
        health,
        loading,
        isCloudMode,
        isDemoMode: health ? Boolean(health.demo_mode) : true,
        runtimeMode: health?.runtime_mode || 'LOCAL DEMO MODE',
        loginDemo,
        loginWithCognitoToken,
        logout,
        refreshHealth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}

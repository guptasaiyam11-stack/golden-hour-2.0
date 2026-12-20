import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAuth } from './AuthContext';

const NotificationContext = createContext(null);

export function NotificationProvider({ children }) {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [toasts, setToasts] = useState([]);

  const pushToast = useCallback((message, type = 'info') => {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts((prev) => [...prev.slice(-3), { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 4500);
  }, []);

  const refreshNotifications = useCallback(async () => {
    if (!user) { setNotifications([]); return; }
    try {
      const data = await api.getNotifications();
      setNotifications(data.notifications || []);
    } catch { /* ignore polling failure */ }
  }, [user]);

  useEffect(() => {
    refreshNotifications();
    if (!user) return undefined;
    const timer = setInterval(refreshNotifications, 6000);
    return () => clearInterval(timer);
  }, [user, refreshNotifications]);

  return (
    <NotificationContext.Provider value={{ notifications, refreshNotifications, pushToast }}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`px-4 py-3 rounded-lg shadow-lg text-sm font-medium border ${
              t.type === 'error' ? 'bg-red-600 text-white border-red-700'
              : t.type === 'success' ? 'bg-emerald-600 text-white border-emerald-700'
              : 'bg-navy-900 text-white border-navy-700'
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  const ctx = useContext(NotificationContext);
  if (!ctx) throw new Error('useNotifications must be used inside NotificationProvider');
  return ctx;
}

import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Bell, LogOut, Menu, RefreshCw } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';

export default function TopNav({ onMenuClick, onOpenNotifications }) {
  const { user, logout, refreshHealth } = useAuth();
  const { notifications } = useNotifications();
  const navigate = useNavigate();

  return (
    <header className="h-14 bg-white border-b border-slate-200 px-4 flex items-center justify-between gap-4 shrink-0">
      <div className="flex items-center gap-3">
        <button type="button" onClick={onMenuClick} className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100" aria-label="Toggle Menu"><Menu className="w-5 h-5" /></button>
        <div>
          <p className="text-sm font-bold text-slate-900">Emergency Hospital Coordination</p>
          <p className="text-[11px] text-slate-500 hidden sm:block">Every Second Matters. Every Hospital Counts.</p>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button type="button" onClick={refreshHealth} className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800" title="Refresh API Status"><RefreshCw className="w-4 h-4" /></button>
        <button type="button" onClick={onOpenNotifications} className="relative p-2 rounded-lg text-slate-600 hover:bg-slate-100" title="Notifications">
          <Bell className="w-5 h-5" />
          {notifications.length > 0 && <span className="absolute top-1 right-1 min-w-[16px] h-4 px-1 rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center">{Math.min(99, notifications.length)}</span>}
        </button>
        {user ? (
          <button type="button" onClick={() => { logout(); navigate('/roles'); }} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-100">
            <LogOut className="w-3.5 h-3.5" /><span className="hidden sm:inline">Switch / Logout</span>
          </button>
        ) : <Link to="/roles" className="gh-btn-primary text-xs py-1.5">Demo Access</Link>}
      </div>
    </header>
  );
}

import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Ambulance,
  BarChart3,
  BedDouble,
  Building2,
  ClipboardCheck,
  ExternalLink,
  Inbox,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
} from 'lucide-react';
import ModeBanner from '../components/ModeBanner';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { MAIN_PLATFORM_URL } from '../services/api';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Hospital Dashboard', icon: LayoutDashboard },
  { to: '/inbox', label: 'Referral Inbox', icon: Inbox },
  { to: '/availability', label: 'Capacity & Services', icon: BedDouble },
  { to: '/ambulances', label: 'Incoming Ambulances', icon: Ambulance },
  { to: '/handovers', label: 'Patient Handovers', icon: ClipboardCheck },
  { to: '/analytics', label: 'Hospital Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Portal Settings', icon: Settings },
];

export default function HospitalLayout({ children }) {
  const { user, logout } = useHospitalAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebar = (
    <div className="flex flex-col h-full bg-clinical-900 text-slate-200 w-64">
      <div className="px-5 py-5 border-b border-clinical-700 flex items-center gap-2.5">
        <div className="w-9 h-9 rounded-lg bg-teal-500 flex items-center justify-center shadow">
          <Building2 className="w-5 h-5 text-clinical-950" />
        </div>
        <div>
          <p className="font-bold text-white leading-tight">HOSPITAL PORTAL</p>
          <p className="text-[11px] text-teal-300 font-medium">Golden Hour 2.0</p>
        </div>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                isActive ? 'bg-teal-600 text-white shadow-sm' : 'text-slate-300 hover:bg-clinical-800 hover:text-white'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
        <div className="pt-3 mt-3 border-t border-clinical-700">
          <a href={MAIN_PLATFORM_URL} target="_blank" rel="noreferrer" className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-semibold text-sky-300 bg-sky-950/40 border border-sky-800/50 hover:bg-sky-900/50">
            <span>Main Platform (Site 1)</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </nav>
      <div className="p-4 border-t border-clinical-700 text-xs text-slate-300 space-y-1">
        <div className="flex items-center gap-1.5 text-teal-300 font-bold">
          <ShieldCheck className="w-4 h-4" />
          <span>{user?.hospital_id}</span>
        </div>
        <p className="truncate text-slate-400">{user?.name}</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-100">
      <aside className="hidden lg:block shrink-0">{sidebar}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="relative z-50">{sidebar}</div>
          <div className="flex-1 bg-slate-950/60" onClick={() => setMobileOpen(false)} />
        </div>
      )}
      <div className="flex-1 flex flex-col min-w-0">
        <ModeBanner />
        <header className="h-14 bg-white border-b border-slate-200 px-4 flex items-center justify-between gap-4 shrink-0">
          <div className="flex items-center gap-3">
            <button type="button" onClick={() => setMobileOpen(true)} className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100">
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <p className="text-sm font-bold text-slate-900">{user?.name || 'Hospital Emergency Desk'}</p>
              <p className="text-[11px] text-slate-500">Hospital ID: {user?.hospital_id} &bull; Independent Portal</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => { logout(); navigate('/login'); }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            <LogOut className="w-3.5 h-3.5" /> Switch Hospital / Logout
          </button>
        </header>
        <main className="flex-1 p-4 md:p-6 max-w-7xl w-full mx-auto space-y-6">{children}</main>
      </div>
    </div>
  );
}

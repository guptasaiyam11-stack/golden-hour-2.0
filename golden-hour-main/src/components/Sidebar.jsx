import React from 'react';
import { NavLink } from 'react-router-dom';
import { Activity, Ambulance, BarChart3, CloudSnow, ExternalLink, HeartHandshake, LayoutDashboard, Map, PlusCircle, Settings, ShieldCheck, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { HOSPITAL_PORTAL_URL } from '../services/api';

export default function Sidebar({ mobileOpen, onClose }) {
  const { user } = useAuth();
  const role = user?.role;
  const links = [
    ...(role === 'DISPATCHER' || role === 'ADMIN' ? [{ to: '/dispatcher', label: 'Dispatcher Center', icon: LayoutDashboard }] : []),
    { to: '/paramedic', label: role === 'PATIENT' ? 'Patient Dashboard' : 'Paramedic Desk', icon: Ambulance },
    { to: '/emergencies/new', label: role === 'PATIENT' ? 'Request Emergency' : 'Register Emergency', icon: PlusCircle },
    { to: '/map', label: 'Hospital Discovery Map', icon: Map },
    { to: '/winter-intelligence', label: 'Winter Intelligence', icon: CloudSnow },
    { to: '/analytics', label: 'Dispatcher Analytics', icon: BarChart3 },
    { to: '/track', label: 'Family Tracking', icon: HeartHandshake },
    { to: '/roles', label: 'Switch Demo Role', icon: Users },
    { to: '/settings', label: 'Settings & Mode', icon: Settings },
  ];

  const navContent = (
    <div className="flex flex-col h-full bg-navy-900 text-slate-200 w-64">
      <div className="px-5 py-5 border-b border-navy-700">
        <NavLink to="/" className="flex items-center gap-2.5" onClick={onClose}>
          <div className="w-9 h-9 rounded-lg bg-red-600 flex items-center justify-center shadow"><Activity className="w-5 h-5 text-white" /></div>
          <div><p className="font-bold text-white leading-tight">GOLDEN HOUR 2.0</p><p className="text-[11px] text-sky-300 font-medium">Emergency Response</p></div>
        </NavLink>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} onClick={onClose} className={({ isActive }) => `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${isActive ? 'bg-blue-700 text-white shadow-sm' : 'text-slate-300 hover:bg-navy-800 hover:text-white'}`}>
            <Icon className="w-4 h-4 shrink-0" /><span>{label}</span>
          </NavLink>
        ))}
        <div className="pt-3 mt-3 border-t border-navy-700">
          <a href={HOSPITAL_PORTAL_URL} target="_blank" rel="noreferrer" className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-semibold text-teal-300 bg-teal-950/50 border border-teal-800/60 hover:bg-teal-900/50">
            <span>Hospital Portal (Site 2)</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </nav>
      <div className="p-4 border-t border-navy-700 text-xs text-slate-400 space-y-1">
        <div className="flex items-center gap-1.5 text-sky-300 font-semibold"><ShieldCheck className="w-4 h-4" /><span>{user ? user.role : 'Guest'}</span></div>
        <p className="truncate">{user?.name || 'Not signed in'}</p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block shrink-0">{navContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="relative z-50">{navContent}</div>
          <div className="flex-1 bg-slate-950/60" onClick={onClose} />
        </div>
      )}
    </>
  );
}

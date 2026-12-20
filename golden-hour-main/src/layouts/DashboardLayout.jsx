import React, { useState } from 'react';
import DemoBanner from '../components/DemoBanner';
import NotificationCenter from '../components/NotificationCenter';
import Sidebar from '../components/Sidebar';
import TopNav from '../components/TopNav';

export default function DashboardLayout({ children }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  return (
    <div className="min-h-screen flex bg-slate-100">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      <div className="flex-1 flex flex-col min-w-0">
        <DemoBanner />
        <TopNav onMenuClick={() => setMobileOpen(true)} onOpenNotifications={() => setNotifOpen(true)} />
        <main className="flex-1 p-4 md:p-6 max-w-7xl w-full mx-auto space-y-6">{children}</main>
        <footer className="px-6 py-3 text-xs text-slate-500 border-t border-slate-200 bg-white flex flex-wrap justify-between gap-2">
          <span>Golden Hour 2.0 – Winter Rescue (Hackathon Prototype)</span>
          <span>All hospitals, beds, and patient cases shown are simulated demonstration records.</span>
        </footer>
      </div>
      <NotificationCenter open={notifOpen} onClose={() => setNotifOpen(false)} />
    </div>
  );
}

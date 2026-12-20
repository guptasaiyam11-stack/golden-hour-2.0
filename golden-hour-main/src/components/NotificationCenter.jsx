import React from 'react';
import { Bell, X } from 'lucide-react';
import { useNotifications } from '../context/NotificationContext';
import { formatTime } from '../utils/formatters';

export default function NotificationCenter({ open, onClose }) {
  const { notifications } = useNotifications();
  if (!open) return null;
  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md bg-white shadow-2xl border-l border-slate-200 flex flex-col">
      <div className="px-5 py-4 bg-navy-900 text-white flex items-center justify-between">
        <div className="flex items-center gap-2"><Bell className="w-5 h-5 text-sky-400" /><h3 className="font-bold">Alerts & SNS / Escalation Feed</h3></div>
        <button type="button" onClick={onClose} className="text-slate-300 hover:text-white"><X className="w-5 h-5" /></button>
      </div>
      <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
        {notifications.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No notifications yet.</div>
        ) : notifications.map((n) => (
          <div key={n.notification_id} className="p-4 hover:bg-slate-50">
            <div className="flex items-center justify-between gap-2">
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${n.severity === 'CRITICAL' ? 'bg-red-100 text-red-800' : n.severity === 'WARNING' || n.severity === 'HIGH' ? 'bg-orange-100 text-orange-800' : 'bg-blue-100 text-blue-800'}`}>{n.severity}</span>
              <span className="text-[11px] text-slate-400">{formatTime(n.created_at)}</span>
            </div>
            <p className="mt-1.5 font-semibold text-sm text-slate-900">{n.title}</p>
            <p className="mt-1 text-xs text-slate-600">{n.message}</p>
            <p className="mt-1.5 text-[10px] text-slate-400 font-mono">Channel: {n.delivery_channel}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

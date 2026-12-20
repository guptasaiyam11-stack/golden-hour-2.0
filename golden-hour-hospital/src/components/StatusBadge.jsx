import React from 'react';

const MAP = {
  CRITICAL: 'bg-red-100 text-red-800 border-red-300',
  HIGH: 'bg-orange-100 text-orange-800 border-orange-300',
  MODERATE: 'bg-amber-100 text-amber-800 border-amber-300',
  LOW: 'bg-slate-100 text-slate-700 border-slate-300',
  ACCEPTED: 'bg-emerald-100 text-emerald-800 border-emerald-300',
  SELECTED: 'bg-emerald-600 text-white border-emerald-700',
  AVAILABLE: 'bg-emerald-100 text-emerald-800 border-emerald-300',
  RECEIVED: 'bg-emerald-100 text-emerald-800 border-emerald-300',
  PATIENT_RECEIVED: 'bg-emerald-700 text-white border-emerald-800',
  PENDING: 'bg-amber-100 text-amber-800 border-amber-300',
  LIMITED: 'bg-amber-100 text-amber-800 border-amber-300',
  CLARIFICATION_REQUESTED: 'bg-purple-100 text-purple-800 border-purple-300',
  SENT: 'bg-blue-100 text-blue-800 border-blue-300',
  AMBULANCE_DISPATCHED: 'bg-sky-100 text-sky-900 border-sky-300',
  DISPATCHED: 'bg-sky-100 text-sky-900 border-sky-300',
  EN_ROUTE: 'bg-indigo-100 text-indigo-900 border-indigo-300',
  ARRIVED: 'bg-emerald-100 text-emerald-900 border-emerald-300',
  CANCELLED: 'bg-slate-200 text-slate-600 border-slate-300',
  REJECTED: 'bg-red-100 text-red-800 border-red-300',
  TIMED_OUT: 'bg-orange-100 text-orange-900 border-orange-300',
  FULL: 'bg-red-100 text-red-800 border-red-300',
  DIVERTING: 'bg-red-100 text-red-800 border-red-300',
  WITHDRAWN: 'bg-slate-100 text-slate-500 border-slate-300',
};

export default function StatusBadge({ status, label }) {
  const key = String(status || 'UNKNOWN').toUpperCase();
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${MAP[key] || 'bg-slate-100 text-slate-700 border-slate-300'}`}>
      {label || key.replace(/_/g, ' ')}
    </span>
  );
}

import React from 'react';
import { Activity, CheckCircle2, Clock, RefreshCw, XCircle } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import AnalyticsCard from '../components/AnalyticsCard';
import DataTable from '../components/DataTable';
import ErrorAlert from '../components/ErrorAlert';
import LoadingSpinner from '../components/LoadingSpinner';
import { usePolling } from '../hooks/usePolling';
import { api } from '../services/api';

const PIE_COLORS = ['#059669', '#f59e0b', '#dc2626', '#ea580c', '#64748b'];

export default function AnalyticsPage() {
  const { data, loading, error, refresh } = usePolling(() => api.getAnalytics(), 10000, []);
  if (loading && !data) return <LoadingSpinner />;
  if (error) return <ErrorAlert message={error} onRetry={refresh} />;

  const summary = data?.summary || {};
  const breakdown = data?.referral_breakdown || [];
  const byCategory = data?.emergencies_by_category || [];
  const hospitalPerf = data?.hospital_performance || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold text-slate-900">Coordination & Referral Analytics</h1><p className="text-sm text-slate-600">Scope: <strong>{data?.scope}</strong></p></div>
        <button type="button" onClick={refresh} className="gh-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <AnalyticsCard title="Total Referrals Sent" value={summary.total_referrals ?? 0} subtitle={`${summary.total_emergencies ?? 0} emergencies`} icon={Activity} tone="navy" />
        <AnalyticsCard title="Accepted / Selected" value={summary.accepted_referrals ?? 0} subtitle={`${summary.pending_referrals ?? 0} pending`} icon={CheckCircle2} tone="green" />
        <AnalyticsCard title="Rejected / Timed Out" value={`${summary.rejected_referrals ?? 0} / ${summary.timed_out_referrals ?? 0}`} subtitle="Auto-fallback triggers" icon={XCircle} tone="red" />
        <AnalyticsCard title="Avg Response Time" value={`${summary.average_response_seconds ?? 0}s`} subtitle="Dispatch to hospital decision" icon={Clock} tone="orange" />
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="gh-panel p-5 space-y-3">
          <h2 className="font-bold text-slate-900 text-sm">Referral Status Distribution</h2>
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={breakdown} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={90} label>{breakdown.map((entry, idx) => <Cell key={entry.status} fill={PIE_COLORS[idx % PIE_COLORS.length]} />)}</Pie><Tooltip /><Legend /></PieChart></ResponsiveContainer></div>
        </div>
        <div className="gh-panel p-5 space-y-3">
          <h2 className="font-bold text-slate-900 text-sm">Emergencies by Category</h2>
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={byCategory}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="category" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#1d4ed8" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div>
        </div>
      </div>
      <DataTable
        rows={hospitalPerf}
        emptyMessage="No referral activity recorded yet."
        columns={[
          { key: 'hospital_name', header: 'Simulated Hospital' },
          { key: 'total', header: 'Total' }, { key: 'accepted', header: 'Accepted' },
          { key: 'pending', header: 'Pending' }, { key: 'rejected', header: 'Rejected' },
          { key: 'timed_out', header: 'Timed Out' }, { key: 'withdrawn', header: 'Withdrawn' },
        ]}
      />
    </div>
  );
}

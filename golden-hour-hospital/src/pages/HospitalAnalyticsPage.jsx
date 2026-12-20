import React from 'react';
import { CheckCircle2, Clock, Inbox, RefreshCw, XCircle } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import ErrorAlert from '../components/ErrorAlert';
import StatCard from '../components/StatCard';
import { useHospitalAuth } from '../context/HospitalAuthContext';
import { usePolling } from '../hooks/usePolling';
import { hospitalApi } from '../services/api';

const COLORS = ['#059669', '#f59e0b', '#dc2626', '#ea580c', '#64748b'];

export default function HospitalAnalyticsPage() {
  const { user } = useHospitalAuth();
  const { data, loading, error, refresh } = usePolling(() => hospitalApi.getMyAnalytics(), 10000, [user?.hospital_id]);
  const summary = data?.summary || {};
  const breakdown = data?.referral_breakdown || [];
  const daily = data?.daily_statistics || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Hospital Referral Analytics ({user?.hospital_id})</h1>
          <p className="text-sm text-slate-600">Scoped strictly to referrals received by your hospital.</p>
        </div>
        <button type="button" onClick={refresh} className="hp-btn-secondary"><RefreshCw className="w-4 h-4" /> Refresh</button>
      </div>
      <ErrorAlert message={error} onRetry={refresh} />
      {loading && !data ? <div className="hp-panel p-10 text-center text-sm text-slate-500">Loading analytics...</div> : (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard title="Incoming Referrals" value={summary.total_referrals ?? 0} subtitle={`${summary.pending_referrals ?? 0} pending`} icon={Inbox} tone="teal" />
            <StatCard title="Accepted" value={summary.accepted_referrals ?? 0} icon={CheckCircle2} tone="green" />
            <StatCard title="Rejected" value={summary.rejected_referrals ?? 0} subtitle={`${summary.timed_out_referrals ?? 0} timed out`} icon={XCircle} tone="red" />
            <StatCard title="Avg Response Time" value={`${summary.average_response_seconds ?? 0}s`} icon={Clock} tone="orange" />
          </div>
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="hp-panel p-5 space-y-3">
              <h2 className="font-bold text-slate-900 text-sm">Referral Outcome Breakdown</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={breakdown} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={90} label>
                      {breakdown.map((entry, idx) => <Cell key={entry.status} fill={COLORS[idx % COLORS.length]} />)}
                    </Pie>
                    <Tooltip /><Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="hp-panel p-5 space-y-3">
              <h2 className="font-bold text-slate-900 text-sm">Daily Emergency Referrals</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={daily}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0f766e" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

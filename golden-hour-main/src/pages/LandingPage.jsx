import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, Ambulance, ArrowRight, Building2, Clock, CloudSnow, HeartHandshake, ShieldAlert, Zap } from 'lucide-react';
import DemoBanner from '../components/DemoBanner';

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <DemoBanner />
      <header className="bg-navy-950 text-white border-b border-navy-800">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-red-600 flex items-center justify-center shadow-lg"><Activity className="w-6 h-6 text-white" /></div>
            <div><h1 className="font-bold text-lg tracking-tight">GOLDEN HOUR 2.0</h1><p className="text-xs text-sky-300">Winter Rescue Coordination Platform</p></div>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/track" className="text-sm text-slate-300 hover:text-white font-medium">Family Tracking</Link>
            <Link to="/login" className="text-sm text-slate-300 hover:text-white font-medium">Sign In</Link>
            <Link to="/roles" className="gh-btn-primary">Launch Demo <ArrowRight className="w-4 h-4" /></Link>
          </div>
        </div>
      </header>
      <section className="bg-gradient-to-br from-navy-950 via-navy-900 to-blue-950 text-white py-16 px-6">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-2 gap-10 items-center">
          <div className="space-y-6">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/20 border border-sky-400/30 text-sky-200 text-xs font-semibold">
              <CloudSnow className="w-4 h-4" /> Built for Winter Fog, Cold Waves & Low-Visibility Rescues
            </span>
            <h2 className="text-4xl md:text-5xl font-extrabold leading-tight tracking-tight">
              Every Second Matters. <span className="text-sky-400">Every Hospital Counts.</span>
            </h2>
            <p className="text-slate-300 text-base md:text-lg leading-relaxed">
              Register an emergency once. Golden Hour 2.0 discovers eligible hospitals, dispatches parallel referrals simultaneously, tracks real-time acceptances and EventBridge timeouts, triggers automatic fallback escalation, and delivers a structured digital patient handover before the ambulance arrives.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/roles" className="gh-btn-danger px-6 py-3 text-base">Start Interactive Demo <ArrowRight className="w-4 h-4" /></Link>
              <Link to="/winter-intelligence" className="gh-btn-secondary bg-white/10 text-white border-white/20 hover:bg-white/20 px-5 py-3 text-base">Winter Weather Panel</Link>
            </div>
            <div className="flex items-start gap-2 text-xs text-amber-200/90 bg-amber-500/10 border border-amber-400/20 rounded-lg p-3">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-amber-300" />
              <span><strong>Prototype Notice:</strong> Golden Hour 2.0 is a hackathon demonstration using simulated hospitals and fictional patient records. It is not a certified medical or emergency dispatch service.</span>
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {[
              { icon: Zap, title: 'Parallel Hospital Referrals', desc: 'Contact multiple eligible hospitals simultaneously instead of sequential phone calls.' },
              { icon: Clock, title: 'Timeout & Auto-Fallback', desc: 'EventBridge Scheduler (or local timer) escalates unresponsive referrals without overwriting acceptances.' },
              { icon: Building2, title: 'Transparent Ranking Engine', desc: 'Ranks confirmed hospitals by facilities, capacity, distance, ETA, and response speed with clear reasons.' },
              { icon: HeartHandshake, title: 'Handover & Family Tracking', desc: 'Digital pre-arrival patient handover plus opaque, expiring family status links.' },
            ].map(({ icon: Icon, title, desc }) => (
              <div key={title} className="bg-white/5 border border-white/10 rounded-xl p-5 space-y-2.5">
                <div className="w-10 h-10 rounded-lg bg-blue-600/30 text-sky-300 flex items-center justify-center"><Icon className="w-5 h-5" /></div>
                <h3 className="font-bold text-white">{title}</h3>
                <p className="text-xs text-slate-300 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="max-w-7xl mx-auto px-6 py-12 w-full">
        <h3 className="text-xl font-bold text-slate-900 mb-6">Four Connected Roles in One Workflow</h3>
        <div className="grid md:grid-cols-4 gap-4">
          {[
            { icon: Ambulance, role: 'Paramedic / Ambulance', text: 'Register case once with voice/GPS intake and dispatch referrals.' },
            { icon: Activity, role: 'Emergency Dispatcher', text: 'Monitor responses, inspect transparent rankings, select destination.' },
            { icon: Building2, role: 'Hospital Desk', text: 'Accept/reject referrals, manage demo capacity, confirm handover.' },
            { icon: HeartHandshake, role: 'Patient Family', text: 'View permitted status & destination ETA via secure expiring token.' },
          ].map(({ icon: Icon, role, text }) => (
            <div key={role} className="gh-panel p-5 space-y-2"><Icon className="w-6 h-6 text-blue-700" /><h4 className="font-bold text-slate-900 text-sm">{role}</h4><p className="text-xs text-slate-600">{text}</p></div>
          ))}
        </div>
      </section>
    </div>
  );
}

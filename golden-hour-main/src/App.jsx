import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import LoadingSpinner from './components/LoadingSpinner';
import { AuthProvider, useAuth } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import DashboardLayout from './layouts/DashboardLayout';
import AnalyticsPage from './pages/AnalyticsPage';
import DispatcherDashboard from './pages/DispatcherDashboard';
import EmergencyDetailPage from './pages/EmergencyDetailPage';
import EmergencyRegistrationPage from './pages/EmergencyRegistrationPage';
import FamilyTrackingPage from './pages/FamilyTrackingPage';
import HospitalDetailPage from './pages/HospitalDetailPage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import MapPage from './pages/MapPage';
import ParamedicDashboard from './pages/ParamedicDashboard';
import RoleSelectPage from './pages/RoleSelectPage';
import SettingsPage from './pages/SettingsPage';
import WinterIntelligencePage from './pages/WinterIntelligencePage';

function ProtectedShell({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-100">
        <LoadingSpinner label="Initializing Golden Hour Emergency Platform..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/roles" replace />;
  return <DashboardLayout>{children}</DashboardLayout>;
}

function PublicOrShell({ children }) {
  const { user } = useAuth();
  return user ? <DashboardLayout>{children}</DashboardLayout> : <div className="min-h-screen bg-slate-100 p-4 md:p-6 max-w-7xl mx-auto">{children}</div>;
}

export default function App() {
  return (
    <AuthProvider>
      <NotificationProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/roles" element={<RoleSelectPage />} />
            <Route path="/paramedic" element={<ProtectedShell><ParamedicDashboard /></ProtectedShell>} />
            <Route path="/emergencies/new" element={<ProtectedShell><EmergencyRegistrationPage /></ProtectedShell>} />
            <Route path="/dispatcher" element={<ProtectedShell><DispatcherDashboard /></ProtectedShell>} />
            <Route path="/hospitals/:hospitalId" element={<ProtectedShell><HospitalDetailPage /></ProtectedShell>} />
            <Route path="/emergencies/:emergencyId" element={<ProtectedShell><EmergencyDetailPage /></ProtectedShell>} />
            <Route path="/map" element={<ProtectedShell><MapPage /></ProtectedShell>} />
            <Route path="/winter-intelligence" element={<PublicOrShell><WinterIntelligencePage /></PublicOrShell>} />
            <Route path="/track" element={<FamilyTrackingPage />} />
            <Route path="/track/:token" element={<FamilyTrackingPage />} />
            <Route path="/analytics" element={<ProtectedShell><AnalyticsPage /></ProtectedShell>} />
            <Route path="/settings" element={<ProtectedShell><SettingsPage /></ProtectedShell>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </NotificationProvider>
    </AuthProvider>
  );
}

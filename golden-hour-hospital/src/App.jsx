import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { HospitalAuthProvider, useHospitalAuth } from './context/HospitalAuthContext';
import HospitalLayout from './layouts/HospitalLayout';
import AvailabilityManagementPage from './pages/AvailabilityManagementPage';
import HandoverManagementPage from './pages/HandoverManagementPage';
import HospitalAnalyticsPage from './pages/HospitalAnalyticsPage';
import HospitalDashboardPage from './pages/HospitalDashboardPage';
import HospitalLoginPage from './pages/HospitalLoginPage';
import HospitalSettingsPage from './pages/HospitalSettingsPage';
import IncomingAmbulancesPage from './pages/IncomingAmbulancesPage';
import ReferralInboxPage from './pages/ReferralInboxPage';

function ProtectedHospital({ children }) {
  const { user, loading } = useHospitalAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">Loading Hospital Portal...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <HospitalLayout>{children}</HospitalLayout>;
}

export default function App() {
  return (
    <HospitalAuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<HospitalLoginPage />} />
          <Route path="/dashboard" element={<ProtectedHospital><HospitalDashboardPage /></ProtectedHospital>} />
          <Route path="/inbox" element={<ProtectedHospital><ReferralInboxPage /></ProtectedHospital>} />
          <Route path="/availability" element={<ProtectedHospital><AvailabilityManagementPage /></ProtectedHospital>} />
          <Route path="/ambulances" element={<ProtectedHospital><IncomingAmbulancesPage /></ProtectedHospital>} />
          <Route path="/handovers" element={<ProtectedHospital><HandoverManagementPage /></ProtectedHospital>} />
          <Route path="/analytics" element={<ProtectedHospital><HospitalAnalyticsPage /></ProtectedHospital>} />
          <Route path="/settings" element={<ProtectedHospital><HospitalSettingsPage /></ProtectedHospital>} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </HospitalAuthProvider>
  );
}

import axios from 'axios';

const DEFAULT_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');
export const MAIN_PLATFORM_URL = import.meta.env.VITE_MAIN_PLATFORM_URL || 'http://localhost:5173';

export function getApiBaseUrl() {
  return localStorage.getItem('gh2_hosp_api_base_url') || DEFAULT_BASE;
}

export function setApiBaseUrl(url) {
  if (url && url.trim()) {
    localStorage.setItem('gh2_hosp_api_base_url', url.trim().replace(/\/+$/, ''));
  } else {
    localStorage.removeItem('gh2_hosp_api_base_url');
  }
}

const client = axios.create({ timeout: 15000, headers: { 'Content-Type': 'application/json' } });

client.interceptors.request.use((config) => {
  config.baseURL = getApiBaseUrl();
  const token = localStorage.getItem('gh2_hosp_auth_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const hospitalApi = {
  getHealth: () => client.get('/api/health').then((r) => r.data),
  listDemoHospitals: () => client.get('/api/hospitals').then((r) => r.data),
  demoHospitalLogin: (hospitalId, displayName) =>
    client.post('/api/auth/demo-login', { role: 'HOSPITAL', hospital_id: hospitalId, display_name: displayName }).then((r) => r.data),
  getMe: () => client.get('/api/auth/me').then((r) => r.data),
  getNotifications: () => client.get('/api/notifications').then((r) => r.data),

  getHospitalProfile: (hospitalId) => client.get(`/api/hospitals/${hospitalId}`).then((r) => r.data),
  updateAvailability: (hospitalId, payload) =>
    client.patch(`/api/hospitals/${hospitalId}/availability`, payload).then((r) => r.data),

  getMyReferrals: () => client.get('/api/hospital/referrals').then((r) => r.data),
  respondToReferral: (referralId, payload) =>
    client.post(`/api/referrals/${referralId}/respond`, payload).then((r) => r.data),

  getMyHandovers: () => client.get('/api/hospital/handovers').then((r) => r.data),
  confirmHandover: (handoverId, payload = {}) =>
    client.post(`/api/handovers/${handoverId}/confirm`, payload).then((r) => r.data),
  markPatientReceived: (handoverId, payload = {}) =>
    client.post(`/api/handovers/${handoverId}/receive`, payload).then((r) => r.data),

  getEmergencyTracking: (emergencyId) => client.get(`/api/emergencies/${emergencyId}/tracking`).then((r) => r.data),
  getMyAnalytics: () => client.get('/api/hospital/analytics').then((r) => r.data),
  listAmbulances: () => client.get('/api/ambulances').then((r) => r.data),
  assignAmbulance: (emergencyId, payload = {}) => client.post(`/api/emergencies/${emergencyId}/assign-ambulance`, payload).then((r) => r.data),
  updateEmergencyStatus: (emergencyId, payload) => client.patch(`/api/emergencies/${emergencyId}/status`, payload).then((r) => r.data),
  getWeather: (params = {}) => client.get('/api/weather', { params }).then((r) => r.data),
  sendNotification: (payload) => client.post('/api/notifications/send', payload).then((r) => r.data),
};

import axios from 'axios';

const DEFAULT_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');
export const HOSPITAL_PORTAL_URL = import.meta.env.VITE_HOSPITAL_PORTAL_URL || 'http://localhost:5174';

export function getApiBaseUrl() {
  return localStorage.getItem('gh2_main_api_base_url') || DEFAULT_BASE;
}

export function setApiBaseUrl(url) {
  if (url && url.trim()) {
    localStorage.setItem('gh2_main_api_base_url', url.trim().replace(/\/+$/, ''));
  } else {
    localStorage.removeItem('gh2_main_api_base_url');
  }
}

const client = axios.create({ timeout: 15000, headers: { 'Content-Type': 'application/json' } });

client.interceptors.request.use((config) => {
  config.baseURL = getApiBaseUrl();
  const token = localStorage.getItem('gh2_main_auth_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const api = {
  getHealth: () => client.get('/api/health').then((r) => r.data),
  demoLogin: (payload) => client.post('/api/auth/demo-login', payload).then((r) => r.data),
  getMe: () => client.get('/api/auth/me').then((r) => r.data),
  getNotifications: () => client.get('/api/notifications').then((r) => r.data),
  getAuditLogs: (entityId) =>
    client.get('/api/audit-logs', { params: entityId ? { entity_id: entityId } : {} }).then((r) => r.data),
  launchWinterFogDemo: (payload = {}) => client.post('/api/demo/winter-fog-scenario', payload).then((r) => r.data),

  createEmergency: (payload, idempotencyKey) => client.post('/api/emergencies', payload, { headers: idempotencyKey ? { 'X-Idempotency-Key': idempotencyKey } : {} }).then((r) => r.data),
  listEmergencies: (params = {}) => client.get('/api/emergencies', { params }).then((r) => r.data),
  getEmergency: (emergencyId) => client.get(`/api/emergencies/${emergencyId}`).then((r) => r.data),
  getEmergencyRanking: (emergencyId) => client.get(`/api/emergencies/${emergencyId}/ranking`).then((r) => r.data),
  createReferrals: (payload) => {
    if (payload.emergency_id) {
      return client.post(`/api/emergencies/${payload.emergency_id}/refer`, payload).then((r) => r.data);
    }
    return client.post('/api/referrals', payload).then((r) => r.data);
  },
  getEmergencyReferrals: (emergencyId) => client.get(`/api/emergencies/${emergencyId}/referrals`).then((r) => r.data),
  selectHospital: (emergencyId, payload) =>
    client.post(`/api/emergencies/${emergencyId}/select-hospital`, payload).then((r) => r.data),
  closeReferrals: (emergencyId, payload = {}) =>
    client.post(`/api/emergencies/${emergencyId}/close-referrals`, payload).then((r) => r.data),
  assignAmbulance: (emergencyId, payload = {}) =>
    client.post(`/api/emergencies/${emergencyId}/assign-ambulance`, payload).then((r) => r.data),
  updateEmergencyStatus: (emergencyId, payload) =>
    client.patch(`/api/emergencies/${emergencyId}/status`, payload).then((r) => r.data),
  cancelEmergency: (emergencyId, payload = {}) =>
    client.post(`/api/emergencies/${emergencyId}/cancel`, payload).then((r) => r.data),
  listAmbulances: () => client.get('/api/ambulances').then((r) => r.data),
  listPatients: () => client.get('/api/patients').then((r) => r.data),
  sendNotification: (payload) => client.post('/api/notifications/send', payload).then((r) => r.data),
  getEmergencyTracking: (emergencyId) => client.get(`/api/emergencies/${emergencyId}/tracking`).then((r) => r.data),
  triggerTimeoutNow: (referralId) => client.post(`/api/referrals/${referralId}/timeout`, {}).then((r) => r.data),

  discoverHospitals: (params = {}) => client.get('/api/hospitals', { params }).then((r) => r.data),
  getHospital: (hospitalId) => client.get(`/api/hospitals/${hospitalId}`).then((r) => r.data),

  submitHandover: (payload) =>
    client.post(`/api/emergencies/${payload.emergency_id}/handover`, payload).then((r) => r.data),
  getHandoverByEmergency: (emergencyId) =>
    client.get(`/api/emergencies/${emergencyId}/handover`).then((r) => r.data),

  createTrackingLink: (payload) => client.post('/api/tracking', payload).then((r) => r.data),
  getTrackingStatus: (token) => client.get(`/api/tracking/${encodeURIComponent(token)}`).then((r) => r.data),

  getWeather: (params = {}) => client.get('/api/weather', { params }).then((r) => r.data),
  getAnalytics: (params = {}) => client.get('/api/dispatcher/analytics', { params }).then((r) => r.data),
  extractEmergencyText: (text) => client.post('/api/ai/extract', { text }).then((r) => r.data),
};

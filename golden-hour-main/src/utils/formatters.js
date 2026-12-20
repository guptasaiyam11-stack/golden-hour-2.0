export const FACILITY_LABELS = {
  EMERGENCY: 'Emergency ER',
  ICU: 'ICU',
  TRAUMA_CARE: 'Trauma Care',
  CARDIOLOGY: 'Cardiology',
  NEUROLOGY: 'Neurology',
  PEDIATRIC_EMERGENCY: 'Pediatric ER',
  COLD_TRAUMA_WARMING: 'Cold Warming',
  VENTILATOR: 'Ventilator',
  BLOOD_BANK: 'Blood Bank',
};

export const CATEGORY_LABELS = {
  TRAUMA_ACCIDENT: 'Trauma / Road Accident',
  CARDIAC: 'Cardiac Emergency',
  NEUROLOGICAL: 'Neurological / Stroke',
  HYPOTHERMIA_COLD: 'Hypothermia / Cold Wave',
  RESPIRATORY: 'Respiratory Distress',
  PEDIATRIC: 'Pediatric Emergency',
  GENERAL_EMERGENCY: 'General Emergency',
};

export function formatTime(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch {
    return iso;
  }
}

export function formatDateTime(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  } catch {
    return iso;
  }
}

export function secondsUntil(iso) {
  if (!iso) return 0;
  return Math.max(0, Math.floor((new Date(iso).getTime() - Date.now()) / 1000));
}

export function extractApiError(err) {
  return (
    err?.response?.data?.error?.message ||
    err?.response?.data?.message ||
    err?.message ||
    'Unexpected request error. Check if the backend server is running.'
  );
}

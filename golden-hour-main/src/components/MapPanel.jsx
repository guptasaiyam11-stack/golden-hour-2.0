import React, { useEffect, useRef } from 'react';
import L from 'leaflet';

function createCircleIcon(color, label) {
  return L.divIcon({
    className: 'gh-custom-marker',
    html: `<div style="background:${color};color:#fff;width:28px;height:28px;border-radius:9999px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.35);">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

export default function MapPanel({ center = [30.342, 78.062], zoom = 12, ambulances = [], hospitals = [], selectedHospitalId = null, heightClass = 'h-96', onHospitalClick }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current).setView(center, zoom);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap contributors', maxZoom: 18 }).addTo(map);
    mapRef.current = map;
    layerRef.current = L.layerGroup().addTo(map);
    return () => { map.remove(); mapRef.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerRef.current;
    if (!map || !group) return;
    group.clearLayers();
    const bounds = [];

    ambulances.forEach((amb) => {
      if (amb.latitude == null || amb.longitude == null) return;
      const latLng = [Number(amb.latitude), Number(amb.longitude)];
      bounds.push(latLng);
      L.marker(latLng, { icon: createCircleIcon('#dc2626', 'A') })
        .bindPopup(`<div style="min-width:170px"><strong>Ambulance: ${amb.ambulance_unit || 'AMB'}</strong><br/><span>${amb.patient_name || amb.emergency_id || 'Active Emergency'}</span><br/><small>${amb.ambulance_location || ''}</small></div>`)
        .addTo(group);
    });

    hospitals.forEach((h) => {
      if (h.latitude == null || h.longitude == null) return;
      const latLng = [Number(h.latitude), Number(h.longitude)];
      bounds.push(latLng);
      let color = '#1d4ed8';
      if (h.hospital_id === selectedHospitalId || h.referral_status === 'SELECTED') color = '#059669';
      else if (h.referral_status === 'ACCEPTED') color = '#10b981';
      else if (h.referral_status === 'REJECTED' || h.status === 'FULL') color = '#ef4444';
      else if (h.referral_status === 'PENDING' || h.referral_status === 'TIMED_OUT') color = '#f59e0b';

      const marker = L.marker(latLng, { icon: createCircleIcon(color, 'H') }).bindPopup(
        `<div style="min-width:190px"><strong>${h.name || h.hospital_name}</strong><br/><small>Status: ${h.referral_status || h.status || 'SIMULATED'}</small><br/><small>ER Beds: ${h.emergency_beds ?? '—'} | ICU: ${h.icu_beds ?? '—'} (Demo)</small>${h.eta_minutes ? `<br/><small>Est. ETA: ~${h.eta_minutes} min</small>` : ''}</div>`
      );
      if (onHospitalClick) marker.on('click', () => onHospitalClick(h));
      marker.addTo(group);

      if (selectedHospitalId && h.hospital_id === selectedHospitalId && ambulances[0]) {
        L.polyline([[Number(ambulances[0].latitude), Number(ambulances[0].longitude)], latLng], { color: '#059669', weight: 4, dashArray: '8, 6' }).addTo(group);
      }
    });

    if (bounds.length >= 2) map.fitBounds(bounds, { padding: [36, 36], maxZoom: 13 });
    else if (bounds.length === 1) map.setView(bounds[0], 13);
  }, [ambulances, hospitals, selectedHospitalId, onHospitalClick]);

  return (
    <div className={`w-full ${heightClass} rounded-xl overflow-hidden border border-slate-200 relative`}>
      <div ref={containerRef} className="w-full h-full" />
      <div className="absolute bottom-2 left-2 z-20 bg-white/95 backdrop-blur px-2.5 py-1.5 rounded-lg shadow text-[11px] flex items-center gap-3 border border-slate-200">
        <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-red-600 inline-block" /> Ambulance</span>
        <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-emerald-600 inline-block" /> Accepted/Selected</span>
        <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" /> Pending</span>
        <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-blue-700 inline-block" /> Simulated Hospital</span>
      </div>
    </div>
  );
}

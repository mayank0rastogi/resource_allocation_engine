import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

const PRIORITY_COLOR = { 1: '#a12c7b', 2: '#d19900', 3: '#437a22' }

function techIcon(available) {
  return L.divIcon({
    html: `<div style="
      width:32px;height:32px;border-radius:50%;
      background:${available ? '#01696f' : '#aaa'};
      border:3px solid white;
      box-shadow:0 2px 8px rgba(0,0,0,0.3);
      display:flex;align-items:center;justify-content:center;
      font-size:14px;color:white;font-weight:700
    ">🔧</div>`,
    className: '', iconAnchor: [16, 16], iconSize: [32, 32]
  })
}

function reqIcon(priority) {
  const color = PRIORITY_COLOR[priority] || '#aaa'
  return L.divIcon({
    html: `<div style="
      width:26px;height:26px;border-radius:6px;
      background:${color};border:2px solid white;
      box-shadow:0 2px 8px rgba(0,0,0,0.25);
      display:flex;align-items:center;justify-content:center;
      font-size:12px
    ">📍</div>`,
    className: '', iconAnchor: [13, 13], iconSize: [26, 26]
  })
}

export default function MapView({ technicians, requests, assignments, selected, onSelect }) {
  const mapRef    = useRef(null)
  const mapInst   = useRef(null)
  const layerGrp  = useRef(null)

  useEffect(() => {
    if (mapInst.current) return
    mapInst.current = L.map(mapRef.current).setView([28.6, 77.2], 10)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors'
    }).addTo(mapInst.current)
    layerGrp.current = L.layerGroup().addTo(mapInst.current)
  }, [])

  useEffect(() => {
    if (!layerGrp.current) return
    layerGrp.current.clearLayers()

    const assignedReqIds = new Set(assignments.map(a => a.request_id))
    const assignMap = {}
    assignments.forEach(a => { assignMap[a.request_id] = a })

    // Draw assignment lines first
    assignments.forEach(a => {
      const tech = technicians.find(t => t.id === a.technician_id)
      const req  = requests.find(r => r.id === a.request_id)
      if (!tech || !req) return
      L.polyline([
        [tech.location.lat, tech.location.lng],
        [req.location.lat, req.location.lng]
      ], {
        color: '#01696f', weight: 1.5, opacity: 0.6, dashArray: '5,5'
      }).addTo(layerGrp.current)
    })

    // Technician markers
    technicians.forEach(t => {
      const m = L.marker([t.location.lat, t.location.lng], { icon: techIcon(t.available) })
      m.bindPopup(`
        <b>${t.name}</b><br/>
        Skills: ${t.skills.join(', ')}<br/>
        Rating: ${t.rating} ⭐<br/>
        Jobs: ${t.current_job_count}/${t.max_jobs_per_day}<br/>
        ${t.available ? '✅ Available' : '❌ Unavailable'}
      `)
      m.on('click', () => onSelect(t.id))
      m.addTo(layerGrp.current)
    })

    // Request markers
    requests.forEach(r => {
      const m = L.marker([r.location.lat, r.location.lng], { icon: reqIcon(r.priority) })
      const asn = assignMap[r.id]
      const tech = asn ? technicians.find(t => t.id === asn.technician_id) : null
      m.bindPopup(`
        <b>${r.title}</b><br/>
        Priority: ${['','🔴 High','🟡 Medium','🟢 Low'][r.priority]}<br/>
        Skills needed: ${r.required_skills.join(', ')}<br/>
        Duration: ${r.estimated_duration}h<br/>
        ${tech ? `✅ Assigned to: ${tech.name}` : '⏳ Unassigned'}
      `)
      m.on('click', () => onSelect(r.id))
      m.addTo(layerGrp.current)
    })
  }, [technicians, requests, assignments])

  return (
    <div>
      <div style={{ display: 'flex', gap: 12, marginBottom: 12, alignItems: 'center' }}>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          <span>🔧 Technician</span>
          <span style={{ color: '#a12c7b' }}>📍 High priority</span>
          <span style={{ color: '#d19900' }}>📍 Medium priority</span>
          <span style={{ color: '#437a22' }}>📍 Low priority</span>
          <span style={{ color: '#01696f' }}>--- Assignment line</span>
        </div>
        <div style={{ marginLeft: 'auto', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {assignments.length} assignments shown
        </div>
      </div>
      <div className="map-wrap" ref={mapRef} style={{ height: 480 }} />
    </div>
  )
}
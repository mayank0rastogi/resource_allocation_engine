import React from 'react'

export default function TechnicianList({ technicians, selected, onSelect }) {
  return (
    <div className="card">
      <div className="card-title">Technicians ({technicians.length})</div>
      <div style={{ maxHeight: 520, overflowY: 'auto', paddingRight: 4 }}>
        {technicians.map(t => (
          <div key={t.id}
            className={`list-item ${selected === t.id ? 'selected' : ''}`}
            onClick={() => onSelect(t.id)}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div className="list-item-name">🔧 {t.name}</div>
              <span className={`badge ${t.available ? 'badge-green' : 'badge-red'}`}>
                {t.available ? 'Available' : 'Busy'}
              </span>
            </div>
            <div className="list-item-meta">
              Rating: {t.rating}⭐ · Jobs: {t.current_job_count}/{t.max_jobs_per_day} · {t.vehicle_type}
            </div>
            <div className="skill-chips">
              {t.skills.map(s => <span key={s} className="skill-chip">{s}</span>)}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
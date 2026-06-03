import React from 'react'

const PRIORITY_LABELS = { 1: '🔴 High', 2: '🟡 Medium', 3: '🟢 Low' }

export default function RequestList({ requests, assignments, selected, onSelect }) {
  const assignMap = Object.fromEntries(assignments.map(a => [a.request_id, a]))

  return (
    <div className="card">
      <div className="card-title">Service Requests ({requests.length})</div>
      <div style={{ maxHeight: 520, overflowY: 'auto', paddingRight: 4 }}>
        {requests.map(r => {
          const asn = assignMap[r.id]
          return (
            <div key={r.id}
              className={`list-item ${selected === r.id ? 'selected' : ''}`}
              onClick={() => onSelect(r.id)}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div className="list-item-name">📍 {r.title}</div>
                <span className={`badge ${asn ? 'badge-green' : 'badge-orange'}`}>
                  {asn ? 'Assigned' : 'Pending'}
                </span>
              </div>
              <div className="list-item-meta">
                {PRIORITY_LABELS[r.priority]} · {r.estimated_duration}h · {r.required_skills.join(', ')}
              </div>
              {asn && (
                <div style={{ fontSize: '0.72rem', color: 'var(--primary)', marginTop: 4 }}>
                  ✓ {asn.explanation.split(' | ')[0]}
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
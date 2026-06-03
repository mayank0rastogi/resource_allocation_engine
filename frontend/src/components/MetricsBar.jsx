import React from 'react'

const ALGO_LABELS = {
  greedy:          'Greedy',
  priority_greedy: 'Priority Greedy',
  hungarian:       'Hungarian'
}

export default function MetricsBar({ metrics, algo }) {
  if (!metrics) return null
  return (
    <div style={{ padding: '4px 6px' }}>
      <div className="nav-section">{ALGO_LABELS[algo]} Metrics</div>
      {[
        { label: 'Assigned',    value: metrics.total_assigned },
        { label: 'Unassigned',  value: metrics.total_unassigned },
        { label: 'Rate',        value: `${metrics.assignment_rate}%` },
        { label: 'Avg Dist',    value: `${metrics.avg_distance_km} km` },
        { label: 'Total Dist',  value: `${metrics.total_distance_km} km` },
      ].map(({ label, value }) => (
        <div key={label} style={{
          display: 'flex', justifyContent: 'space-between',
          padding: '5px 6px', fontSize: '0.78rem',
          borderBottom: '1px solid var(--border)'
        }}>
          <span style={{ color: 'var(--text-muted)' }}>{label}</span>
          <span style={{ fontWeight: 600 }}>{value}</span>
        </div>
      ))}
    </div>
  )
}
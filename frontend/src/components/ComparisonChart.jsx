import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, RadarChart, Radar,
  PolarGrid, PolarAngleAxis
} from 'recharts'

const ALGO_LABELS = {
  greedy:          'Greedy',
  priority_greedy: 'Priority Greedy',
  hungarian:       'Hungarian',
  ml_based:        'ML-Based'
}
const COLORS = { greedy: '#d19900', priority_greedy: '#a12c7b', hungarian: '#01696f', ml_based: '#4361ee' }

export default function ComparisonChart({ results, onRun }) {
  if (!results) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: 48 }}>
        <div style={{ fontSize: '2rem', marginBottom: 12 }}>📊</div>
        <div style={{ fontWeight: 600, marginBottom: 6 }}>No comparison data yet</div>
        <div style={{ color: 'var(--text-muted)', marginBottom: 20, fontSize: '0.85rem' }}>
          Click "Run All Algorithms" to compare all three strategies
        </div>
        <button className="btn btn-primary" onClick={onRun}>▶ Run All Algorithms</button>
      </div>
    )
  }

  const algos = ['greedy', 'priority_greedy', 'hungarian', 'ml_based']

  const barData = [
    {
      metric: 'Assigned',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], results[a].metrics.total_assigned]))
    },
    {
      metric: 'Unassigned',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], results[a].metrics.total_unassigned]))
    },
    {
      metric: 'Avg Dist (km)',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], results[a].metrics.avg_distance_km]))
    },
  ]

  const radarData = [
    { metric: 'Assignment Rate',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], results[a].metrics.assignment_rate])) },
    { metric: 'Low Avg Dist',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], Math.max(0, 100 - results[a].metrics.avg_distance_km * 2)])) },
    { metric: 'Coverage',
      ...Object.fromEntries(algos.map(a => [ALGO_LABELS[a], results[a].metrics.total_assigned * 6])) },
  ]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* KPI Cards */}
      <div className="kpi-grid">
        {algos.map(a => {
          const m = results[a].metrics
          return (
            <div key={a} className="kpi-card" style={{ borderTop: `3px solid ${COLORS[a]}` }}>
              <div className="kpi-label">{ALGO_LABELS[a]}</div>
              <div className="kpi-value" style={{ color: COLORS[a] }}>{m.assignment_rate}%</div>
              <div className="kpi-sub">
                {m.total_assigned}/{m.total_assigned + m.total_unassigned} assigned ·
                {m.avg_distance_km}km avg
              </div>
            </div>
          )
        })}
      </div>

      {/* Bar chart */}
      <div className="card">
        <div className="card-title">Metric Comparison</div>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={barData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="metric" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} />
            <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 8 }} />
            <Legend />
            {algos.map(a => (
              <Bar key={a} dataKey={ALGO_LABELS[a]} fill={COLORS[a]} radius={[4,4,0,0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Comparison table */}
      <div className="card">
        <div className="card-title">Side-by-Side Results</div>
        <table className="compare-table">
          <thead>
            <tr>
              <th>Metric</th>
              {algos.map(a => <th key={a}>{ALGO_LABELS[a]}</th>)}
              <th>Best</th>
            </tr>
          </thead>
          <tbody>
            {[
              { key: 'total_assigned',     label: 'Total Assigned',   better: 'max' },
              { key: 'total_unassigned',   label: 'Unassigned',       better: 'min' },
              { key: 'assignment_rate',    label: 'Assignment Rate %', better: 'max' },
              { key: 'avg_distance_km',    label: 'Avg Distance km',  better: 'min' },
              { key: 'total_distance_km',  label: 'Total Distance km', better: 'min' },
            ].map(({ key, label, better }) => {
              const vals = algos.map(a => results[a].metrics[key])
              const best = better === 'max' ? Math.max(...vals) : Math.min(...vals)
              const bestAlgo = algos[vals.indexOf(best)]
              return (
                <tr key={key}>
                  <td style={{ fontWeight: 500 }}>{label}</td>
                  {algos.map((a, i) => (
                    <td key={a} style={{
                      fontWeight: vals[i] === best ? 700 : 400,
                      color: vals[i] === best ? COLORS[a] : 'var(--text)'
                    }}>
                      {vals[i]}{key === 'assignment_rate' ? '%' : ''}
                    </td>
                  ))}
                  <td>
                    <span className="badge badge-teal">{ALGO_LABELS[bestAlgo]}</span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
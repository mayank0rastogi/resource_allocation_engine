import React, { useState, useEffect, useCallback } from 'react'
import { api } from './api'
import MapView from './components/MapView'
import MetricsBar from './components/MetricsBar'
import ComparisonChart from './components/ComparisonChart'
import TechnicianList from './components/TechnicianList'
import RequestList from './components/RequestList'
import AlgorithmPanel from './components/AlgorithmPanel'

const PAGES = ['map', 'compare', 'data', 'about']

export default function App() {
  const [page, setPage]             = useState('map')
  const [data, setData]             = useState({ technicians: [], requests: [] })
  const [results, setResults]       = useState(null)
  const [activeAlgo, setActiveAlgo] = useState('hungarian')
  const [loading, setLoading]       = useState(false)
  const [selected, setSelected]     = useState(null) // selected tech or request id

  const loadData = useCallback(async () => {
    const d = await api.getData()
    setData(d)
  }, [])

  const runCompare = useCallback(async () => {
    setLoading(true)
    try {
      const r = await api.compareAll()
      setResults(r)
    } finally {
      setLoading(false)
    }
  }, [])

  const handleReset = async () => {
    setLoading(true)
    await api.reset()
    await loadData()
    setResults(null)
    setLoading(false)
  }

  useEffect(() => { loadData() }, [loadData])

  const activeResult = results?.[activeAlgo]

  return (
    <div className="app-shell">
      {loading && (
        <div className="loading-overlay"><div className="spinner" /></div>
      )}

      {/* Top Bar */}
      <header className="top-bar">
        <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-label="RAE Logo">
          <rect x="2" y="2" width="11" height="11" rx="2" fill="#01696f"/>
          <rect x="15" y="2" width="11" height="11" rx="2" fill="#01696f" opacity="0.5"/>
          <rect x="2" y="15" width="11" height="11" rx="2" fill="#01696f" opacity="0.5"/>
          <rect x="15" y="15" width="11" height="11" rx="2" fill="#01696f"/>
        </svg>
        <div>
          <h1>Resource Allocation Engine</h1>
          <div className="subtitle">Field Service · New Delhi · {data.technicians.length} techs · {data.requests.length} requests</div>
        </div>
        <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
          <button className="btn btn-ghost btn-sm" onClick={handleReset}>↺ New Scenario</button>
          <button className="btn btn-primary btn-sm" onClick={runCompare}>▶ Run All Algorithms</button>
        </div>
      </header>

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="nav-section">Views</div>
        {[
          { id: 'map',     label: '🗺  Map View' },
          { id: 'compare', label: '📊  Compare Algorithms' },
          { id: 'data',    label: '📋  Data Explorer' },
          { id: 'about',   label: 'ℹ️  Algorithm Docs' },
        ].map(({ id, label }) => (
          <div key={id}
            className={`nav-item ${page === id ? 'active' : ''}`}
            onClick={() => setPage(id)}>
            {label}
          </div>
        ))}

        <div className="nav-divider" />
        <div className="nav-section">Algorithm</div>
        {['greedy', 'priority_greedy', 'hungarian', 'ml_based'].map(a => (
          <div key={a}
            className={`nav-item ${activeAlgo === a ? 'active' : ''}`}
            onClick={() => setActiveAlgo(a)}>
            {a === 'greedy' && '⚡ Greedy'}
            {a === 'priority_greedy' && '🎯 Priority Greedy'}
            {a === 'hungarian' && '🔢 Hungarian'}
            {a === 'ml_based' && '🤖 ML-Based'}
          </div>
        ))}

        <div className="nav-divider" />
        {results && activeResult && (
          <MetricsBar metrics={activeResult.metrics} algo={activeAlgo} />
        )}
      </aside>

      {/* Main */}
      <main className="main-content">
        {page === 'map' && (
          <MapView
            technicians={data.technicians}
            requests={data.requests}
            assignments={activeResult?.assignments || []}
            selected={selected}
            onSelect={setSelected}
          />
        )}
        {page === 'compare' && (
          <ComparisonChart results={results} onRun={runCompare} />
        )}
        {page === 'data' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
            <TechnicianList
              technicians={data.technicians}
              selected={selected}
              onSelect={setSelected}
            />
            <RequestList
              requests={data.requests}
              assignments={activeResult?.assignments || []}
              selected={selected}
              onSelect={setSelected}
            />
          </div>
        )}
        {page === 'about' && <AlgorithmPanel />}
      </main>
    </div>
  )
}
import React, { useState, useEffect } from 'react'
import { api } from '../api'

const ALGOS = [
  {
    name: '⚡ Greedy',
    color: '#d19900',
    complexity: 'O(n × m)',
    summary: 'Processes each request in arrival order. For each request, scans all technicians and picks the one with the lowest cost (distance + penalties). Fast and simple but can make locally-optimal choices that are globally suboptimal.',
    pros: ['Very fast — O(n×m)', 'Deterministic and easy to explain', 'Works well when requests are independent'],
    cons: ['Processes requests in arrival order (unfair to later requests)', 'Can exhaust good technicians early', 'No global optimality guarantee'],
    when: 'Use when you need real-time, one-by-one assignment as requests arrive. Great for streaming scenarios.',
  },
  {
    name: '🎯 Priority Greedy',
    color: '#a12c7b',
    complexity: 'O(n log n + n × m)',
    summary: 'Same as greedy but sorts all requests by priority (high→low) before processing. Ensures high-priority jobs are served first, even if that means low-priority jobs are left unassigned.',
    pros: ['Respects business priorities', 'Still fast and explainable', 'Better outcomes for SLA-sensitive scenarios'],
    cons: ['Still locally optimal per request', 'Low-priority requests may never get assigned if techs are saturated'],
    when: 'Use when SLAs or criticality differ across requests. Healthcare or emergency dispatch scenarios.',
  },
  {
    name: '🔢 Hungarian Algorithm',
    color: '#01696f',
    complexity: 'O(n³)',
    summary: 'Constructs a full cost matrix of all technician–request pairs, then uses the Kuhn-Munkres (Hungarian) algorithm via scipy to find the globally optimal 1-to-1 assignment that minimizes total cost. Considers all possible pairings simultaneously.',
    pros: ['Provably optimal total assignment cost', 'Considers all assignments simultaneously', 'Not order-dependent'],
    cons: ['O(n³) — slower for very large inputs', 'Requires all requests at once (batch, not streaming)', 'Harder to explain individual decisions'],
    when: 'Use for batch scheduling (e.g., assigning next-day workloads overnight). Best when you have all requests upfront and want minimum total travel distance.',
  },
  {
    name: '🤖 ML-Based',
    color: '#4361ee',
    complexity: 'O(n × m × T) inference',
    summary: 'Trains a RandomForestRegressor (scikit-learn) on 5 000 synthetic historical assignment pairs. The model learns the soft-cost mapping from 8 features (distance, skill overlap, rating, load ratio, availability, priority, duration). At allocation time, ML-predicted costs replace the hand-crafted heuristic while hard constraints are still enforced explicitly.',
    pros: ['Learns non-linear cost patterns from data', 'Can generalise to unseen distributions', 'Feature importance reveals which factors matter most', 'Improves with more historical data'],
    cons: ['Requires training data (synthetic here, real in production)', 'Slower first run (model training ~2s)', 'Black-box: harder to audit individual decisions', 'Can inherit biases from training distribution'],
    when: 'Use when you have historical dispatch logs and want the system to learn organisation-specific preferences (e.g., customer satisfaction, SLA compliance) beyond simple distance.',
  },
]

export default function AlgorithmPanel() {
  const [importance, setImportance] = useState(null)
  const [loadingFI, setLoadingFI]   = useState(false)

  const loadImportance = async () => {
    setLoadingFI(true)
    try {
      const data = await fetch('http://localhost:8000/api/ml/feature-importance').then(r => r.json())
      setImportance(data.feature_importances)
    } catch {
      setImportance(null)
    } finally {
      setLoadingFI(false)
    }
  }

  useEffect(() => { loadImportance() }, [])

  // Sort features by importance descending for display
  const sortedFeatures = importance
    ? Object.entries(importance).sort((a, b) => b[1] - a[1])
    : []
  const maxImp = sortedFeatures[0]?.[1] || 1

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20, maxWidth: 860 }}>
      <div className="card">
        <div className="card-title">Cost Function</div>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: 12 }}>
          All algorithms share the same cost function. Lower cost = better assignment.
        </p>
        <pre style={{
          background: 'var(--surface-2)', padding: 16, borderRadius: 8,
          fontSize: '0.8rem', overflowX: 'auto', lineHeight: 1.6
        }}>
{`cost(technician, request) =
    distance_km(tech.location, req.location)  # soft: minimize travel
  + (5.0 - tech.rating) × 2                  # soft: prefer higher rated
  + tech.current_job_count × 1.5             # soft: prefer less busy

Hard constraints (→ infinite cost):
  • tech.skills ⊇ req.required_skills         # must have all required skills
  • tech.available == True                    # must be available
  • tech.current_job_count < tech.max_jobs    # must have capacity`}
        </pre>
      </div>

      {ALGOS.map(algo => (
        <div key={algo.name} className="card" style={{ borderTop: `3px solid ${algo.color}` }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
            <div style={{ fontWeight: 700, fontSize: '1rem' }}>{algo.name}</div>
            <span className="badge badge-blue" style={{ fontFamily: 'monospace' }}>{algo.complexity}</span>
          </div>
          <p style={{ fontSize: '0.85rem', marginBottom: 14, lineHeight: 1.6 }}>{algo.summary}</p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
            <div>
              <div style={{ fontWeight: 600, fontSize: '0.75rem', marginBottom: 6, color: '#437a22' }}>✅ Strengths</div>
              {algo.pros.map(p => <div key={p} style={{ fontSize: '0.8rem', marginBottom: 3 }}>• {p}</div>)}
            </div>
            <div>
              <div style={{ fontWeight: 600, fontSize: '0.75rem', marginBottom: 6, color: '#a12c7b' }}>⚠️ Limitations</div>
              {algo.cons.map(c => <div key={c} style={{ fontSize: '0.8rem', marginBottom: 3 }}>• {c}</div>)}
            </div>
          </div>
          <div style={{
            background: 'var(--surface-2)', padding: '10px 14px',
            borderRadius: 8, fontSize: '0.8rem', color: 'var(--text-muted)'
          }}>
            💡 <b>When to use:</b> {algo.when}
          </div>
        </div>
      ))}

      <div className="card" style={{ borderTop: '3px solid #01696f' }}>
        <div className="card-title">Key Insight: When Does Hungarian Win?</div>
        <p style={{ fontSize: '0.85rem', lineHeight: 1.7 }}>
          The Hungarian algorithm shines when <b>early greedy choices create cascade failures</b>.
          Imagine Technician A (skilled, highly rated, close to Request 1 and 2) being assigned to
          Request 1 greedily — leaving Request 2 to a far-away, less-skilled technician.
          Hungarian sees this conflict upfront and may assign A to Request 2 and a nearby
          tech B to Request 1, yielding lower <em>total</em> distance even if Request 1's
          individual assignment is slightly worse.
        </p>
        <p style={{ fontSize: '0.85rem', lineHeight: 1.7, marginTop: 10 }}>
          The difference is most pronounced when <b>technician scarcity is high</b>
          (few available techs, many requests) and when <b>skill overlap is low</b>
          (only one technician can satisfy a request). In these cases, greedy's
          first-come-first-served bias causes it to waste rare specialized resources
          on easy-to-service requests.
        </p>
      </div>

      {/* ── ML Feature Importance ─────────────────────────────────────── */}
      <div className="card" style={{ borderTop: '3px solid #4361ee' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
          <div className="card-title" style={{ margin: 0 }}>🤖 ML Model — What It Learned</div>
          <button className="btn btn-ghost btn-sm" onClick={loadImportance} disabled={loadingFI}>
            {loadingFI ? '⏳ Loading…' : '↺ Refresh'}
          </button>
        </div>

        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16, lineHeight: 1.6 }}>
          Feature importances from the trained <b>Gradient Boosting</b> model — which signals
          it found most predictive of good/bad dispatch outcomes in the New Delhi field-service domain.
          Higher bar = stronger influence on the predicted outcome cost.
        </p>

        {!importance && !loadingFI && (
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            ⚠️ Model not yet trained. Run "▶ Run All Algorithms" first, or click Refresh.
          </div>
        )}
        {loadingFI && (
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Loading feature importances…</div>
        )}
        {sortedFeatures.map(([feat, imp]) => (
          <div key={feat} style={{ marginBottom: 8 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 3 }}>
              <span style={{ fontFamily: 'monospace', color: 'var(--text)' }}>{feat}</span>
              <span style={{ color: 'var(--text-muted)' }}>{(imp * 100).toFixed(1)}%</span>
            </div>
            <div style={{ background: 'var(--surface-2)', borderRadius: 4, height: 8, overflow: 'hidden' }}>
              <div style={{
                width: `${(imp / maxImp) * 100}%`, height: '100%',
                background: '#4361ee', borderRadius: 4,
                transition: 'width 0.4s ease'
              }} />
            </div>
          </div>
        ))}

        <div style={{
          marginTop: 16, padding: '10px 14px', background: 'var(--surface-2)',
          borderRadius: 8, fontSize: '0.8rem', color: 'var(--text-muted)', lineHeight: 1.6
        }}>
          <b>Why this beats the hand-crafted heuristic:</b> The model captures{' '}
          <b>non-linear SLA thresholds</b> (cost jumps at 45 and 90 min wait),{' '}
          <b>vehicle × distance interactions</b> (motorbikes are faster in congested Delhi lanes
          for short hops), and <b>compound rework risk</b> (low skill margin + high load = likely callback).
          None of these are expressible as a simple linear sum.
        </div>
      </div>

      {/* ── Domain card ───────────────────────────────────────────────── */}
      <div className="card" style={{ borderTop: '3px solid #437a22' }}>
        <div className="card-title">🏙️ Domain: Field Service Dispatch — New Delhi</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, fontSize: '0.82rem' }}>
          <div>
            <div style={{ fontWeight: 600, marginBottom: 6 }}>Resources (Technicians)</div>
            {['10 technicians at random locations across Delhi NCR',
              'Skills: electrical, plumbing, HVAC, carpentry, networking, solar, security, appliances',
              'Vehicles: van · truck · motorbike (different speeds in Delhi traffic)',
              'Attributes: rating (3.5–5.0), capacity (3–6 jobs/day), current load',
            ].map(s => <div key={s} style={{ marginBottom: 4, color: 'var(--text-muted)' }}>• {s}</div>)}
          </div>
          <div>
            <div style={{ fontWeight: 600, marginBottom: 6 }}>Requests (Service Jobs)</div>
            {['15 incoming repair/maintenance requests across city',
              'Job types: AC repair, water heater, electrical panel, solar maintenance, etc.',
              'Priority levels: 🔴 High (pipe burst) · 🟡 Medium · 🟢 Low',
              'SLA limits: High=45 min · Medium=90 min · Low=150 min response',
            ].map(s => <div key={s} style={{ marginBottom: 4, color: 'var(--text-muted)' }}>• {s}</div>)}
          </div>
        </div>
        <div style={{
          marginTop: 14, padding: '10px 14px', background: 'var(--surface-2)',
          borderRadius: 8, fontSize: '0.8rem', color: 'var(--text-muted)'
        }}>
          📍 Map centred on <b>New Delhi, India</b> (lat 28.40–28.88, lng 76.84–77.35).
          All locations are randomly generated within this bounding box.
        </div>
      </div>
    </div>
  )
}
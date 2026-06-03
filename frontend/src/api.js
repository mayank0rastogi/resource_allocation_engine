const BASE = 'http://localhost:8000'

export const api = {
  getData:             () => fetch(`${BASE}/api/data`).then(r => r.json()),
  reset:               () => fetch(`${BASE}/api/reset`, { method: 'POST' }).then(r => r.json()),
  compareAll:          () => fetch(`${BASE}/api/allocate/compare/all`, { method: 'POST' }).then(r => r.json()),
  allocate:            (algo) => fetch(`${BASE}/api/allocate/${algo}`, { method: 'POST' }).then(r => r.json()),
  featureImportance:   () => fetch(`${BASE}/api/ml/feature-importance`).then(r => r.json()),
  trainModel:          () => fetch(`${BASE}/api/ml/train`, { method: 'POST' }).then(r => r.json()),
  addTech:     (body) => fetch(`${BASE}/api/technicians`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }).then(r => r.json()),
  addRequest:  (body) => fetch(`${BASE}/api/requests`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }).then(r => r.json()),
}
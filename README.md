# Resource Allocation Engine

A field-service technician dispatch system with three allocation strategies
and an interactive web UI. Built with FastAPI + React + Leaflet.

## Domain
Field Service in New Delhi — technicians assigned to repair/maintenance
requests across the city map.

## Algorithms
| Algorithm | Strategy | Complexity |
|---|---|---|
| Greedy | Sequential, locally optimal | O(n × m) |
| Priority Greedy | High-priority first, then greedy | O(n log n + n × m) |
| Hungarian | Globally optimal batch (scipy) | O(n³) |
| ML-Based | RandomForest trained on synthetic history | O(n × m) inference |

## Quick Start

### 1. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### 3. Run Tests
```bash
cd backend
pytest tests/ -v
```

## Architecture
- **Models**: `Technician`, `ServiceRequest`, `Assignment`, `Location`
- **Hard constraints**: skill match, availability, capacity
- **Soft constraints**: distance (primary), rating, current load
- **Cost function**: `distance_km + (5 - rating) × 2 + load × 1.5`

## Algorithm Analysis
See the **Algorithm Docs** tab in the UI for detailed comparison.

The Hungarian algorithm consistently achieves lower total travel distance
in batch scenarios with scarce specialized resources. Greedy is better for
real-time streaming where requests arrive one-by-one. Priority Greedy
outperforms plain Greedy when SLAs differ across request types.
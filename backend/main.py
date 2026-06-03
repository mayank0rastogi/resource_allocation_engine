from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import uuid

from models import Technician, ServiceRequest, Location
from data_generator import generate_technicians, generate_requests
from algorithms import greedy_allocate, hungarian_allocate, ml_allocate

app = FastAPI(title="Resource Allocation Engine")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

_state = {"technicians": [], "requests": []}

def reset():
    _state["technicians"] = generate_technicians(10)
    _state["requests"]    = generate_requests(15)

reset()

class LocationIn(BaseModel):
    lat: float; lng: float; address: str = ""

class TechIn(BaseModel):
    name: str; location: LocationIn; skills: List[str]
    available: bool = True; max_jobs_per_day: int = 5
    current_job_count: int = 0; rating: float = 4.5; vehicle_type: str = "van"

class ReqIn(BaseModel):
    title: str; location: LocationIn; required_skills: List[str]
    priority: int = 2; estimated_duration: float = 2.0
    created_at: str = "2025-01-10T09:00:00"

@app.get("/api/data")
def get_data():
    return {
        "technicians": [vars(t) for t in _state["technicians"]],
        "requests":    [vars(r) for r in _state["requests"]]
    }

@app.post("/api/reset")
def reset_data():
    reset()
    return {"message": "New random scenario generated"}

@app.post("/api/technicians")
def add_technician(tin: TechIn):
    t = Technician(id=str(uuid.uuid4())[:8], name=tin.name,
                   location=Location(**tin.location.dict()),
                   skills=tin.skills, available=tin.available,
                   max_jobs_per_day=tin.max_jobs_per_day,
                   current_job_count=tin.current_job_count,
                   rating=tin.rating, vehicle_type=tin.vehicle_type)
    _state["technicians"].append(t)
    return vars(t)

@app.post("/api/requests")
def add_request(rin: ReqIn):
    r = ServiceRequest(id=str(uuid.uuid4())[:8], title=rin.title,
                       location=Location(**rin.location.dict()),
                       required_skills=rin.required_skills, priority=rin.priority,
                       created_at=rin.created_at, estimated_duration=rin.estimated_duration)
    _state["requests"].append(r)
    return vars(r)

@app.post("/api/allocate/{algorithm}")
def allocate(algorithm: str):
    t, r = _state["technicians"], _state["requests"]
    if algorithm == "greedy":          return greedy_allocate(t, r)
    if algorithm == "priority_greedy": return greedy_allocate(t, r, sort_by_priority=True)
    if algorithm == "hungarian":       return hungarian_allocate(t, r)
    if algorithm == "ml_based":        return ml_allocate(t, r)
    return {"error": "unknown algorithm"}

@app.post("/api/allocate/compare/all")
def compare_all():
    t, r = _state["technicians"], _state["requests"]
    return {
        "greedy":          greedy_allocate(t, r),
        "priority_greedy": greedy_allocate(t, r, sort_by_priority=True),
        "hungarian":       hungarian_allocate(t, r),
        "ml_based":        ml_allocate(t, r),
    }

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/ml/train")
def train_model():
    """Force (re)train the ML model. Called automatically on first ml_based run."""
    from ml_model import reset_model, get_model, get_feature_importances
    reset_model()
    get_model()   # blocks until trained
    return {"status": "model trained", "feature_importances": get_feature_importances()}

@app.get("/api/ml/feature-importance")
def feature_importance():
    """Return trained model's feature importances (trains model if not yet done)."""
    from ml_model import get_feature_importances
    return {"feature_importances": get_feature_importances()}

@app.on_event("startup")
async def warmup():
    """Pre-train the ML model in the background so the first request isn't slow."""
    import asyncio
    loop = asyncio.get_event_loop()
    loop.run_in_executor(None, __import__('ml_model').get_model)
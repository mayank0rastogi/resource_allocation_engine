from dataclasses import dataclass, field
from typing import List
from datetime import datetime
import uuid

@dataclass
class Location:
    lat: float
    lng: float
    address: str = ""

@dataclass
class Technician:
    id: str
    name: str
    location: Location
    skills: List[str]
    available: bool = True
    max_jobs_per_day: int = 5
    current_job_count: int = 0
    rating: float = 4.5
    vehicle_type: str = "van"

@dataclass
class ServiceRequest:
    id: str
    title: str
    location: Location
    required_skills: List[str]
    priority: int          # 1=high, 2=medium, 3=low
    created_at: str
    estimated_duration: float
    status: str = "pending"

@dataclass
class Assignment:
    id: str
    technician_id: str
    request_id: str
    algorithm: str
    score: float
    distance_km: float
    explanation: str
    assigned_at: str = field(default_factory=lambda: datetime.now().isoformat())
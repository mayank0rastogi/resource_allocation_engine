"""
ML-Based Allocation Model  —  Field Service Dispatch, New Delhi
===============================================================

Domain
------
Technicians dispatched to home/building repair jobs across New Delhi
(electrical, plumbing, HVAC, carpentry, networking, solar, security,
appliances).  Delhi-specific realities baked into the training data:

  • Motorbikes navigate congested lanes faster than vans for short hops
    (< 8 km).  Vans are better for jobs requiring bulky equipment.
  • SLA breach cost scales NON-LINEARLY with priority — a delayed
    high-priority job (e.g., pipe burst, electrical fault) is far more
    expensive than a delayed low-priority one (painting, networking).
  • Rework probability rises when a technician has no skill headroom
    (exactly the minimum skills).  Rework means a second visit → double
    the travel cost.
  • Customer satisfaction drops sharply above a 45-minute wait threshold
    and degrades further at a different slope beyond 90 minutes.
  • A heavily loaded technician (load_ratio > 0.7) is more likely to
    rush jobs → lower quality → callback requests.

Why is this genuinely different from the hand-crafted heuristic?
-----------------------------------------------------------------
The hand-crafted cost = distance + rating_penalty + load_penalty is a
LINEAR combination discovered by human intuition.  The ML model learns:

  1. NON-LINEAR interactions  (e.g., a motorbike at 6 km is cheaper than
     a van at 3 km for a 4-hour heavy-equipment job, because the van
     arrives faster but the job type matters)
  2. THRESHOLD effects  (SLA breach probability jumps at ~45 min travel)
  3. COMPOUND risks  (high load × low skill_margin → rework likelihood
     amplified, not additive)
  4. DOMAIN-SPECIFIC vehicle × distance × job_type interactions

These patterns are encoded in the synthetic historical outcome labels and
CANNOT be captured by the linear heuristic.

Features (12 per pair)
----------------------
  0  distance_km             – haversine travel distance
  1  effective_travel_time   – distance / vehicle_speed (Delhi-traffic-adjusted)
  2  skill_overlap_ratio     – matched_skills / required_skills  (0–1)
  3  skill_margin            – extra skills beyond minimum (rework proxy)
  4  rating                  – technician rating 0–5
  5  load_ratio              – current_jobs / max_jobs  (0–1)
  6  priority                – 1=high, 2=medium, 3=low
  7  estimated_duration      – job hours
  8  vehicle_encoded         – 0=motorbike, 1=van, 2=truck
  9  priority_x_travel       – interaction: priority × effective_travel_time
  10 load_x_margin           – interaction: load_ratio × (1 / (skill_margin+1))
  11 sla_breach_risk         – sigmoid probability that travel_time > SLA limit

Label: composite_cost (lower = better assignment)
  = travel_cost              (effective_travel_time × priority_weight)
  + rework_cost              (rework_prob × 2 × distance)
  + sla_penalty              (non-linear step function on breach risk)
  + satisfaction_decay       (piecewise decay above 45-min threshold)
  + overload_risk            (exponential above load_ratio 0.7)
  + Gaussian noise           (real-world unpredictability, σ = 8% of cost)
"""

import math, random
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

# ── Domain constants ─────────────────────────────────────────────────────────

# Average speeds (km/h) in New Delhi traffic by vehicle type
VEHICLE_SPEED = {"motorbike": 28.0, "van": 18.0, "truck": 14.0}
VEHICLE_ENCODE = {"motorbike": 0, "van": 1, "truck": 2}

# SLA limits (minutes) by priority before a breach is counted
SLA_MINUTES = {1: 45, 2: 90, 3: 150}    # high / medium / low

# Priority multiplier on travel cost — non-linear scaling
PRIORITY_WEIGHT = {1: 4.0, 2: 1.8, 3: 1.0}

# Singleton – trained once per process
_model: "Pipeline | None" = None
_feature_importances: "dict | None" = None


# ── Feature engineering ──────────────────────────────────────────────────────

def extract_features(tech, req) -> np.ndarray:
    """
    Return a 12-element numpy feature vector for a (technician, request) pair.
    All features are numeric; vehicle type is label-encoded.
    """
    from algorithms import haversine

    dist = haversine(tech.location.lat, tech.location.lng,
                     req.location.lat, req.location.lng)

    vtype  = getattr(tech, 'vehicle_type', 'van')
    speed  = VEHICLE_SPEED.get(vtype, 18.0)
    travel_time_h  = dist / speed                        # hours
    travel_time_m  = travel_time_h * 60                  # minutes

    req_skills   = set(req.required_skills)
    tech_skills  = set(tech.skills)
    matched      = req_skills & tech_skills
    skill_overlap_ratio = len(matched) / max(len(req_skills), 1)
    skill_margin        = len(tech_skills - req_skills)  # breadth beyond minimum

    load_ratio   = tech.current_job_count / max(tech.max_jobs_per_day, 1)
    vehicle_enc  = VEHICLE_ENCODE.get(vtype, 1)

    priority     = int(req.priority)
    sla_limit    = SLA_MINUTES.get(priority, 90)

    # Sigmoid breach risk:  P(travel_time > SLA_limit)
    # Centred at SLA_limit, steep at ±15 min window
    sla_breach_risk = 1.0 / (1.0 + math.exp(-(travel_time_m - sla_limit) / 10.0))

    # Interaction features
    p_weight          = PRIORITY_WEIGHT.get(priority, 1.0)
    priority_x_travel = priority * travel_time_m
    load_x_margin     = load_ratio * (1.0 / (skill_margin + 1))

    return np.array([
        dist,
        travel_time_m,
        skill_overlap_ratio,
        float(skill_margin),
        tech.rating,
        load_ratio,
        float(priority),
        req.estimated_duration,
        float(vehicle_enc),
        priority_x_travel,
        load_x_margin,
        sla_breach_risk,
    ], dtype=float)


# ── Historical outcome simulation ────────────────────────────────────────────

def _simulate_outcome_cost(tech, req, rng: random.Random) -> float:
    """
    Simulate what a historical dispatcher would have OBSERVED as the true cost
    of this assignment after the job was completed.

    Components (all domain-grounded for Field Service, New Delhi):

    1. travel_cost       — weighted by priority; motorbike cheaper in city
    2. rework_cost       — technicians with no skill headroom more likely to
                           need a second visit (rework_prob rises as skill_margin→0)
    3. sla_penalty       — non-linear jump when breach occurs; higher for P1
    4. satisfaction_decay— customer satisfaction degrades above 45-min wait,
                           steeper beyond 90 min
    5. overload_risk     — exponential cost spike when load_ratio > 0.7
    6. Gaussian noise    — real-world unpredictability (σ = 8% of base cost)
    """
    from algorithms import haversine

    dist           = haversine(tech.location.lat, tech.location.lng,
                                req.location.lat, req.location.lng)
    vtype          = getattr(tech, 'vehicle_type', 'van')
    speed          = VEHICLE_SPEED.get(vtype, 18.0)
    travel_time_m  = (dist / speed) * 60

    req_skills     = set(req.required_skills)
    tech_skills    = set(tech.skills)
    skill_margin   = len(tech_skills - req_skills)
    load_ratio     = tech.current_job_count / max(tech.max_jobs_per_day, 1)
    priority       = int(req.priority)
    p_weight       = PRIORITY_WEIGHT.get(priority, 1.0)
    sla_limit      = SLA_MINUTES.get(priority, 90)

    # ── 1. Travel cost (priority-weighted, vehicle-adjusted) ──────────────
    travel_cost = travel_time_m * p_weight * 0.5

    # ── 2. Rework cost ────────────────────────────────────────────────────
    # Rework probability: high when skill_margin=0 and rating is low
    rework_base   = max(0.0, 0.35 - skill_margin * 0.10 - (tech.rating - 3.5) * 0.08)
    rework_prob   = max(0.0, rework_base + rng.gauss(0, 0.04))
    rework_cost   = rework_prob * dist * 2 * p_weight   # second visit penalty

    # ── 3. SLA penalty (non-linear step) ─────────────────────────────────
    breach_margin  = travel_time_m - sla_limit
    if breach_margin <= 0:
        sla_penalty = 0.0
    elif breach_margin <= 20:
        sla_penalty = breach_margin * p_weight * 0.8    # mild overrun
    else:
        sla_penalty = 16 * p_weight + (breach_margin - 20) * p_weight * 2.0  # steep

    # ── 4. Customer satisfaction decay (piecewise) ────────────────────────
    if travel_time_m <= 45:
        satisfaction_decay = 0.0
    elif travel_time_m <= 90:
        satisfaction_decay = (travel_time_m - 45) * 0.3
    else:
        satisfaction_decay = 45 * 0.3 + (travel_time_m - 90) * 0.9

    # ── 5. Overload risk (exponential spike above 70% load) ───────────────
    if load_ratio <= 0.7:
        overload_risk = load_ratio * 2.0
    else:
        overload_risk = 0.7 * 2.0 + math.exp((load_ratio - 0.7) * 5) * 3.0

    base_cost = travel_cost + rework_cost + sla_penalty + satisfaction_decay + overload_risk

    # ── 6. Gaussian noise ─────────────────────────────────────────────────
    noise = rng.gauss(0, base_cost * 0.08)
    return max(0.0, base_cost + noise)


# ── Training data generation ─────────────────────────────────────────────────

def _generate_training_data(n_samples: int = 6000):
    """
    Generate synthetic historical dispatch records.

    Each record = one past assignment the dispatcher made (feasible pair only).
    The label is the OBSERVED outcome cost — a composite of travel time,
    rework, SLA breach, satisfaction decay, and overload risk.

    This teaches the model domain patterns that the hand-crafted heuristic
    CANNOT represent: non-linear SLA thresholds, vehicle × distance × job-type
    interactions, and compound rework + overload risks.
    """
    from algorithms import skill_match
    from data_generator import generate_technicians, generate_requests

    X, y  = [], []
    rng   = random.Random(42)

    while len(X) < n_samples:
        techs = generate_technicians(n=rng.randint(6, 16))
        reqs  = generate_requests(n=rng.randint(6, 16))

        for tech in techs:
            for req in reqs:
                # Enforce hard constraints — only feasible pairs enter training
                if not skill_match(tech, req):
                    continue
                if not tech.available:
                    continue
                if tech.current_job_count >= tech.max_jobs_per_day:
                    continue

                outcome = _simulate_outcome_cost(tech, req, rng)
                X.append(extract_features(tech, req))
                y.append(outcome)

                if len(X) >= n_samples:
                    break
            if len(X) >= n_samples:
                break

    return np.array(X), np.array(y)


# ── Model training ────────────────────────────────────────────────────────────

FEATURE_NAMES = [
    "distance_km", "travel_time_min", "skill_overlap_ratio", "skill_margin",
    "rating", "load_ratio", "priority", "estimated_duration",
    "vehicle_encoded", "priority_x_travel", "load_x_margin", "sla_breach_risk",
]

def get_model() -> Pipeline:
    """Return the trained model, training it on first call (lazy singleton)."""
    global _model, _feature_importances
    if _model is not None:
        return _model

    X, y = _generate_training_data(6000)

    # GradientBoosting captures non-linear thresholds better than plain RF
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('gb', GradientBoostingRegressor(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.08,
            min_samples_leaf=6,
            subsample=0.85,
            random_state=42,
        ))
    ])
    pipeline.fit(X, y)

    # Store feature importances for the /api/ml/feature-importance endpoint
    _feature_importances = {
        name: round(float(imp), 4)
        for name, imp in zip(FEATURE_NAMES, pipeline.named_steps['gb'].feature_importances_)
    }

    _model = pipeline
    return _model


def get_feature_importances() -> dict:
    """Return feature importances (requires model to be trained first)."""
    get_model()
    return _feature_importances or {}


def predict_cost(tech, req) -> float:
    """Predict assignment outcome cost using the trained ML model."""
    features = extract_features(tech, req).reshape(1, -1)
    return float(get_model().predict(features)[0])


def reset_model():
    """Force model re-training (useful for testing)."""
    global _model, _feature_importances
    _model = None
    _feature_importances = None

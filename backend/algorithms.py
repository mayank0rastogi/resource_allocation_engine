"""
Three allocation strategies:
1. Greedy          – processes requests one-by-one, picks best available tech
2. Priority Greedy – same but sorts high-priority requests first
3. Hungarian       – globally optimal batch assignment (scipy linear_sum_assignment)

Cost function (soft constraints, lower = better):
  cost = distance_km + rating_penalty + load_penalty

Hard constraints (infinite cost if violated):
  - Skill match
  - Technician available
  - Capacity not exceeded
"""
import math, uuid
from typing import List, Dict, Tuple
import numpy as np
from scipy.optimize import linear_sum_assignment
from models import Technician, ServiceRequest, Assignment

EARTH_R = 6371.0

def haversine(lat1, lon1, lat2, lon2) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2)
    return 2 * EARTH_R * math.asin(math.sqrt(a))

def skill_match(tech: Technician, req: ServiceRequest) -> bool:
    return all(s in tech.skills for s in req.required_skills)

def compute_score(tech, req) -> Tuple[float, float, str]:
    if not skill_match(tech, req):
        return float('inf'), 0, "Skill mismatch"
    if not tech.available:
        return float('inf'), 0, "Unavailable"
    if tech.current_job_count >= tech.max_jobs_per_day:
        return float('inf'), 0, "At capacity"

    dist = haversine(tech.location.lat, tech.location.lng,
                     req.location.lat, req.location.lng)
    rating_penalty = (5.0 - tech.rating) * 2
    load_penalty   = tech.current_job_count * 1.5
    cost = dist + rating_penalty + load_penalty
    exp = (f"Distance: {dist:.1f}km | Rating: {tech.rating} | "
           f"Jobs: {tech.current_job_count}/{tech.max_jobs_per_day} | "
           f"Skills: {req.required_skills}")
    return cost, dist, exp

# ── Algorithm 1 & 2: Greedy ─────────────────────────
def greedy_allocate(technicians, requests, sort_by_priority=False):
    import copy
    techs = copy.deepcopy(technicians)
    reqs  = copy.deepcopy(requests)
    if sort_by_priority:
        reqs.sort(key=lambda r: r.priority)   # priority 1 = high → first

    tech_map    = {t.id: t for t in techs}
    assignments, unassigned = [], []

    for req in reqs:
        best_cost, best_dist, best_exp, best_tech = float('inf'), 0, "", None
        for tech in techs:
            cost, dist, exp = compute_score(tech, req)
            if cost < best_cost:
                best_cost, best_dist, best_exp, best_tech = cost, dist, exp, tech

        if best_tech and best_cost < float('inf'):
            assignments.append(Assignment(
                id=str(uuid.uuid4())[:8],
                technician_id=best_tech.id, request_id=req.id,
                algorithm="priority_greedy" if sort_by_priority else "greedy",
                score=round(best_cost,2), distance_km=round(best_dist,2),
                explanation=best_exp
            ))
            tech_map[best_tech.id].current_job_count += 1
            if tech_map[best_tech.id].current_job_count >= tech_map[best_tech.id].max_jobs_per_day:
                tech_map[best_tech.id].available = False
        else:
            unassigned.append(req.id)

    return _result("priority_greedy" if sort_by_priority else "greedy",
                   assignments, unassigned, len(reqs))

# ── Algorithm 3: Hungarian ──────────────────────────
def hungarian_allocate(technicians, requests):
    import copy
    techs = copy.deepcopy(technicians)
    reqs  = copy.deepcopy(requests)
    n_t, n_r = len(techs), len(reqs)
    INF = 1e9

    cost_m = np.full((n_t, n_r), INF)
    dist_m = np.zeros((n_t, n_r))
    exp_m  = [[""] * n_r for _ in range(n_t)]

    for i, tech in enumerate(techs):
        for j, req in enumerate(reqs):
            c, d, e = compute_score(tech, req)
            cost_m[i][j] = c; dist_m[i][j] = d; exp_m[i][j] = e

    # Pad to square
    size = max(n_t, n_r)
    padded = np.full((size, size), INF)
    padded[:n_t, :n_r] = cost_m

    row_ind, col_ind = linear_sum_assignment(padded)

    assignments, assigned_j = [], set()
    for r, c in zip(row_ind, col_ind):
        if r >= n_t or c >= n_r or padded[r][c] >= INF:
            continue
        assigned_j.add(c)
        assignments.append(Assignment(
            id=str(uuid.uuid4())[:8],
            technician_id=techs[r].id, request_id=reqs[c].id,
            algorithm="hungarian",
            score=round(float(cost_m[r][c]),2),
            distance_km=round(float(dist_m[r][c]),2),
            explanation=exp_m[r][c]
        ))

    unassigned = [reqs[j].id for j in range(n_r) if j not in assigned_j]
    return _result("hungarian", assignments, unassigned, n_r)

# ── Algorithm 4: ML-Based ──────────────────────────
def ml_allocate(technicians, requests):
    """
    Greedy allocation where pair costs are predicted by a trained
    RandomForestRegressor instead of the hand-crafted cost function.

    Hard constraints (skill mismatch / unavailable / at capacity) are still
    enforced explicitly — the model only replaces the soft-cost heuristic.
    """
    import copy
    from ml_model import predict_cost, get_model

    # Ensure model is warmed up before allocation
    get_model()

    techs    = copy.deepcopy(technicians)
    reqs     = copy.deepcopy(requests)
    tech_map = {t.id: t for t in techs}
    assignments, unassigned = [], []

    for req in reqs:
        best_cost, best_dist, best_tech = float('inf'), 0.0, None

        for tech in techs:
            # Hard constraints first
            if not skill_match(tech, req):
                continue
            if not tech.available:
                continue
            if tech.current_job_count >= tech.max_jobs_per_day:
                continue

            ml_cost = predict_cost(tech, req)
            dist    = haversine(tech.location.lat, tech.location.lng,
                                req.location.lat, req.location.lng)

            if ml_cost < best_cost:
                best_cost, best_dist, best_tech = ml_cost, dist, tech

        if best_tech:
            exp = (f"ML predicted cost: {best_cost:.2f} | "
                   f"Distance: {best_dist:.1f}km | "
                   f"Rating: {best_tech.rating} | "
                   f"Jobs: {best_tech.current_job_count}/{best_tech.max_jobs_per_day} | "
                   f"Skills: {req.required_skills}")
            assignments.append(Assignment(
                id=str(uuid.uuid4())[:8],
                technician_id=best_tech.id, request_id=req.id,
                algorithm="ml_based",
                score=round(best_cost, 2), distance_km=round(best_dist, 2),
                explanation=exp
            ))
            tech_map[best_tech.id].current_job_count += 1
            if tech_map[best_tech.id].current_job_count >= tech_map[best_tech.id].max_jobs_per_day:
                tech_map[best_tech.id].available = False
        else:
            unassigned.append(req.id)

    return _result("ml_based", assignments, unassigned, len(reqs))


def _result(algo, assignments, unassigned, total_reqs):
    total_d = sum(a.distance_km for a in assignments)
    n = len(assignments)
    return {
        "algorithm": algo,
        "assignments": [vars(a) for a in assignments],
        "unassigned_request_ids": unassigned,
        "metrics": {
            "total_assigned": n,
            "total_unassigned": len(unassigned),
            "total_distance_km": round(total_d, 2),
            "avg_distance_km":   round(total_d / n, 2) if n else 0,
            "assignment_rate":   round(n / max(total_reqs,1) * 100, 1)
        }
    }
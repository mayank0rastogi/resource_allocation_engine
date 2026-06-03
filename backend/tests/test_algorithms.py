import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from models import Technician, ServiceRequest, Location
from algorithms import greedy_allocate, hungarian_allocate, haversine, skill_match

def tech(id, lat, lng, skills, avail=True, jobs=0, max_j=5, rating=4.5):
    return Technician(id=id, name=f"T-{id}", location=Location(lat,lng),
                      skills=skills, available=avail, current_job_count=jobs,
                      max_jobs_per_day=max_j, rating=rating)

def req(id, lat, lng, skills, priority=2):
    return ServiceRequest(id=id, title=f"R-{id}", location=Location(lat,lng),
                          required_skills=skills, priority=priority,
                          created_at="2025-01-10T09:00:00", estimated_duration=2.0)

# ── Unit tests ──────────────────────────────────────────────────────────────
class TestHaversine:
    def test_same_point(self):
        assert haversine(28.6, 77.2, 28.6, 77.2) == 0.0

    def test_known_range(self):
        d = haversine(28.6139, 77.2090, 28.5355, 77.3910)
        assert 15 < d < 25

class TestSkillMatch:
    def test_match(self):
        assert skill_match(tech("t1",28.6,77.2,["electrical","plumbing"]),
                           req("r1",28.6,77.2,["electrical"])) is True

    def test_no_match(self):
        assert skill_match(tech("t1",28.6,77.2,["plumbing"]),
                           req("r1",28.6,77.2,["electrical"])) is False

    def test_multi_skill_partial(self):
        # Tech has only one of two required skills
        assert skill_match(tech("t1",28.6,77.2,["electrical"]),
                           req("r1",28.6,77.2,["electrical","HVAC"])) is False

# ── Greedy tests ────────────────────────────────────────────────────────────
class TestGreedy:
    def test_assigns_closest(self):
        techs = [tech("t1",28.6,77.2,["electrical"]),
                 tech("t2",28.8,77.4,["electrical"])]
        reqs  = [req("r1",28.61,77.21,["electrical"])]
        result = greedy_allocate(techs, reqs)
        assert result["metrics"]["total_assigned"] == 1
        assert result["assignments"][0]["technician_id"] == "t1"

    def test_hard_skill_constraint(self):
        result = greedy_allocate([tech("t1",28.6,77.2,["plumbing"])],
                                 [req("r1",28.6,77.2,["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_hard_unavailable_constraint(self):
        result = greedy_allocate([tech("t1",28.6,77.2,["electrical"],avail=False)],
                                 [req("r1",28.6,77.2,["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_hard_capacity_constraint(self):
        result = greedy_allocate([tech("t1",28.6,77.2,["electrical"],jobs=5,max_j=5)],
                                 [req("r1",28.6,77.2,["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_capacity_respected_across_requests(self):
        result = greedy_allocate(
            [tech("t1",28.6,77.2,["electrical"],max_j=1)],
            [req("r1",28.61,77.21,["electrical"]),
             req("r2",28.62,77.22,["electrical"])]
        )
        assert result["metrics"]["total_assigned"] == 1
        assert result["metrics"]["total_unassigned"] == 1

    def test_metrics_sum_to_total(self):
        techs = [tech("t1",28.6,77.2,["electrical"])]
        reqs  = [req("r1",28.61,77.21,["electrical"])]
        r = greedy_allocate(techs, reqs)
        m = r["metrics"]
        assert m["total_assigned"] + m["total_unassigned"] == len(reqs)

class TestPriorityGreedy:
    def test_high_priority_served_first(self):
        # 1 tech, capacity=1 → only first sorted request gets assigned
        techs = [tech("t1",28.6,77.2,["electrical"],max_j=1)]
        reqs  = [req("r_low",28.61,77.21,["electrical"],priority=3),
                 req("r_hi", 28.62,77.22,["electrical"],priority=1)]
        result = greedy_allocate(techs, reqs, sort_by_priority=True)
        assert result["metrics"]["total_assigned"] == 1
        assert result["assignments"][0]["request_id"] == "r_hi"

# ── Hungarian tests ─────────────────────────────────────────────────────────
class TestHungarian:
    def test_assigns_all_when_possible(self):
        techs = [tech("t1",28.6,77.2,["electrical"]),
                 tech("t2",28.7,77.3,["HVAC"])]
        reqs  = [req("r1",28.61,77.21,["electrical"]),
                 req("r2",28.71,77.31,["HVAC"])]
        result = hungarian_allocate(techs, reqs)
        assert result["metrics"]["total_assigned"] == 2

    def test_skill_constraint_respected(self):
        result = hungarian_allocate([tech("t1",28.6,77.2,["plumbing"])],
                                    [req("r1",28.6,77.2,["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_globally_optimal_two_tech_two_req(self):
        """
        T1 is at (28.6, 77.20), T2 at (28.6, 77.21).
        R1 at (28.6, 77.21), R2 at (28.6, 77.22).
        Optimal: T1→R1 and T2→R2 (minimal total distance).
        Greedy with T1 capacity=1 would do T1→R1, T2→R2 too, but
        if T1 were at 77.22 it would choose suboptimally.
        """
        techs = [tech("t1",28.6,77.20,["electrical"],max_j=1),
                 tech("t2",28.6,77.22,["electrical"],max_j=1)]
        reqs  = [req("r1",28.6,77.21,["electrical"]),
                 req("r2",28.6,77.23,["electrical"])]
        result = hungarian_allocate(techs, reqs)
        assert result["metrics"]["total_assigned"] == 2

    def test_more_reqs_than_techs(self):
        techs = [tech("t1",28.6,77.2,["electrical"])]
        reqs  = [req("r1",28.61,77.21,["electrical"]),
                 req("r2",28.62,77.22,["electrical"])]
        result = hungarian_allocate(techs, reqs)
        # Only 1 can be assigned (1 tech)
        assert result["metrics"]["total_assigned"] == 1
        assert result["metrics"]["total_unassigned"] == 1

# ── ML-Based tests ───────────────────────────────────────────────────────────
class TestMLBased:
    """The ML model replaces the soft-cost heuristic but hard constraints
    must still be enforced — same contract as greedy."""

    def test_assigns_when_feasible(self):
        from algorithms import ml_allocate
        techs = [tech("t1", 28.6, 77.2, ["electrical"])]
        reqs  = [req("r1", 28.61, 77.21, ["electrical"])]
        result = ml_allocate(techs, reqs)
        assert result["metrics"]["total_assigned"] == 1

    def test_hard_skill_constraint(self):
        from algorithms import ml_allocate
        result = ml_allocate([tech("t1", 28.6, 77.2, ["plumbing"])],
                             [req("r1", 28.6, 77.2, ["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_hard_unavailable_constraint(self):
        from algorithms import ml_allocate
        result = ml_allocate([tech("t1", 28.6, 77.2, ["electrical"], avail=False)],
                             [req("r1", 28.6, 77.2, ["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_hard_capacity_constraint(self):
        from algorithms import ml_allocate
        result = ml_allocate([tech("t1", 28.6, 77.2, ["electrical"], jobs=5, max_j=5)],
                             [req("r1", 28.6, 77.2, ["electrical"])])
        assert result["metrics"]["total_assigned"] == 0

    def test_metrics_sum_to_total(self):
        from algorithms import ml_allocate
        techs = [tech("t1", 28.6, 77.2, ["electrical"])]
        reqs  = [req("r1", 28.61, 77.21, ["electrical"])]
        r = ml_allocate(techs, reqs)
        m = r["metrics"]
        assert m["total_assigned"] + m["total_unassigned"] == len(reqs)

    def test_algorithm_label_is_ml_based(self):
        from algorithms import ml_allocate
        techs = [tech("t1", 28.6, 77.2, ["electrical"])]
        reqs  = [req("r1", 28.61, 77.21, ["electrical"])]
        result = ml_allocate(techs, reqs)
        assert result["assignments"][0]["algorithm"] == "ml_based"

    def test_prefers_closer_technician(self):
        """ML model should generally prefer the closer technician."""
        from algorithms import ml_allocate
        techs = [tech("t_near", 28.60, 77.20, ["electrical"]),
                 tech("t_far",  28.80, 77.40, ["electrical"])]
        reqs  = [req("r1", 28.61, 77.21, ["electrical"])]
        result = ml_allocate(techs, reqs)
        assert result["metrics"]["total_assigned"] == 1
        assert result["assignments"][0]["technician_id"] == "t_near"
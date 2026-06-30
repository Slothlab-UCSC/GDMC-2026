from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
import numpy as np

@dataclass
class Cluster:
    anchor_idx: int           
    member_indices: List[int] = field(default_factory=list)
    unmet_food: float = 0.0        
    unmet_jobs: float = 0.0         

def _l1(a: Tuple[int,int], b: Tuple[int,int]) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))

def _site_ij(env, site) -> Tuple[int,int]:
    return env.xz_to_ij(*site.xz) if hasattr(env, "xz_to_ij") else (int(site.xz[1]), int(site.xz[0]))

def nearest_cluster_anchor(env, plan, i: int, j: int, join_r: int) -> Tuple[Optional[int], float]:
    clusters = getattr(plan, "_clusters", None)
    if not clusters:
        return None, 1e9
    best, bestd = None, 1e9
    for ci, cl in enumerate(clusters):
        a_site = plan.sites[cl.anchor_idx]
        ia, ja = _site_ij(env, a_site)
        d = abs(ia - i) + abs(ja - j)
        if d < bestd and d <= join_r:
            best, bestd = ci, d
    return best, float(bestd)

def assign_cluster_on_shelter(env, plan, site_idx: int, cfg) -> None:
    s = plan.sites[site_idx]
    i, j = _site_ij(env, s)
    join_r = int(cfg.get("CLUSTER_JOIN_R", 128))

    ci, _ = nearest_cluster_anchor(env, plan, i, j, join_r)
    if ci is None:
        cl = Cluster(anchor_idx=site_idx, member_indices=[site_idx])
        if not hasattr(plan, "_clusters"):
            plan._clusters = []
        plan._clusters.append(cl)
    else:
        plan._clusters[ci].member_indices.append(site_idx)

def associate_to_nearest_cluster(env, plan, site_idx: int) -> Optional[int]:
    clusters = getattr(plan, "_clusters", None)
    if not clusters:
        return None
    s = plan.sites[site_idx]
    i, j = _site_ij(env, s)
    best, bestd = None, 1e9
    for ci, cl in enumerate(clusters):
        a_site = plan.sites[cl.anchor_idx]
        ia, ja = _site_ij(env, a_site)
        d = abs(ia - i) + abs(ja - j)
        if d < bestd:
            best, bestd = ci, d
    plan._clusters[best].member_indices.append(site_idx)  
    return best

def compute_unmet(plan, env, cfg) -> None:
    clusters = getattr(plan, "_clusters", None)
    if not clusters:
        return

    food_sites = [s for s in plan.sites if s.role == "sustenance"]
    job_sites  = [s for s in plan.sites if s.role in ("materials", "defense", "trade")]

    demand_food_by_cluster = []
    demand_jobs_by_cluster = []
    for cl in clusters:
        n_res = sum(1 for idx in cl.member_indices if plan.sites[idx].role == "shelter")
        n_res = max(1, n_res) 
        demand_food_by_cluster.append(float(n_res))
        demand_jobs_by_cluster.append(float(n_res))

    cap_food = {id(s): max(0.0, float(s.score)) for s in food_sites}
    cap_jobs = {id(s): max(0.0, float(s.score)) for s in job_sites}

    R = int(cfg.get("R_ASSIGN", max(int(cfg.get("LINK_R_FOOD", 160)),
                                    int(cfg.get("LINK_R_JOB", 160)),
                                    int(cfg.get("LINK_R_TRADE", 240)))))

    for ci, cl in enumerate(clusters):
        need = float(demand_food_by_cluster[ci])
        anchor = plan.sites[cl.anchor_idx]
        providers = sorted(food_sites, key=lambda s: _l1(_site_ij(env, s), _site_ij(env, anchor)))
        for p in providers:
            if need <= 1e-6:
                break
            if cap_food[id(p)] <= 1e-6:
                continue
            d = _l1(_site_ij(env, p), _site_ij(env, anchor))
            if d > R:
                continue
            pull = min(need, cap_food[id(p)])
            need -= pull
            cap_food[id(p)] -= pull
        cl.unmet_food = float(np.clip(need / max(1.0, demand_food_by_cluster[ci]), 0.0, 1.0))

    for ci, cl in enumerate(clusters):
        need = float(demand_jobs_by_cluster[ci])
        anchor = plan.sites[cl.anchor_idx]
        providers = sorted(job_sites, key=lambda s: _l1(_site_ij(env, s), _site_ij(env, anchor)))
        for p in providers:
            if need <= 1e-6:
                break
            if cap_jobs[id(p)] <= 1e-6:
                continue
            d = _l1(_site_ij(env, p), _site_ij(env, anchor))
            if d > R:
                continue
            pull = min(need, cap_jobs[id(p)])
            need -= pull
            cap_jobs[id(p)] -= pull
        cl.unmet_jobs = float(np.clip(need / max(1.0, demand_jobs_by_cluster[ci]), 0.0, 1.0))

__all__ = [
    "Cluster",
    "nearest_cluster_anchor",
    "assign_cluster_on_shelter",
    "associate_to_nearest_cluster",
    "compute_unmet",
]

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
import numpy as np

from .clusters import (
    Cluster,
    assign_cluster_on_shelter,
    associate_to_nearest_cluster,
    compute_unmet,
)
from .model import Plan
from .environment import Environment

IJ = Tuple[int, int]

@dataclass
class Flow:
    kind: str         
    src: int
    dst: int
    amount: float
    dist_l1: float

@dataclass
class FlowResult:
    food: List[Flow]
    jobs: List[Flow]
    trade: List[Flow]
    totals: Dict[str, float]
    unmet_by_cluster: List[Tuple[int, float, float]]
    hub_links: List[Tuple[int, int, float]] = field(default_factory=list) 

VARIANT_CAP: Dict[str, Dict[str, float]] = {
    "sustenance": {"farm": 1.00, "fishery": 0.90, "orchard": 0.70, "_default": 0.80},
    "materials":  {"quarry": 1.00, "lumber": 0.90, "claypit": 0.75, "_default": 0.70},
    "defense":    {"watch": 0.50, "fort": 1.00, "_default": 0.60},
    "trade":      {"market": 1.00, "dock": 1.00, "caravan": 0.70, "_default": 0.80},
}

def site_capacity(plan: Plan, idx: int) -> float:
    s = plan.sites[idx]
    role_caps = VARIANT_CAP.get(s.role, {})
    base = float(role_caps.get(s.variant, role_caps.get("_default", 0.0)))
    score = float(np.clip(s.score, 0.25, 1.0))
    return base * score

def _ij(env: Environment, xz: Tuple[int, int]) -> IJ:
    return env.xz_to_ij(*xz) if hasattr(env, "xz_to_ij") else (int(xz[1]), int(xz[0]))

def _l1(a: IJ, b: IJ) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))

def _cfg_assign_radius(cfg: Dict[str, float]) -> int:
    return int(cfg.get(
        "R_ASSIGN",
        max(
            int(cfg.get("LINK_R_FOOD", 0)),
            int(cfg.get("LINK_R_JOB", 0)),
            int(cfg.get("LINK_R_TRADE", 0)),
            160,
        ),
    ))

def _ensure_clusters(plan: Plan, env: Environment, cfg: Dict[str, float]) -> None:
    if getattr(plan, "_clusters", None):
        return
    shelters = [i for i, s in enumerate(plan.sites) if s.role == "shelter"]
    if not shelters:
        plan._clusters = []  
        return
    plan._clusters = [] 
    for si in shelters:
        plan._clusters.append(Cluster(anchor_idx=si, member_indices=[si]))
    for i, s in enumerate(plan.sites):
        if s.role != "shelter":
            associate_to_nearest_cluster(env, plan, i)

def _route_greedy(
    *,
    env: Environment,
    demand_nodes: List[int],
    capacity_nodes: List[int],
    cap_init: Dict[int, float],
    max_radius: int,
    kind: str
) -> List[Flow]:
    flows: List[Flow] = []

    def _sorted_providers(anchor_idx: int) -> List[int]:
        ai, aj = _ij(env, env_plan.sites[anchor_idx].xz)
        dists = []
        for p in capacity_nodes:
            pi, pj = _ij(env, env_plan.sites[p].xz)
            dists.append((_l1((ai, aj), (pi, pj)), p))
        dists.sort(key=lambda t: t[0])
        return [p for (d, p) in dists]

    global env_plan
    for anchor in demand_nodes:
        need = 1.0
        for p in _sorted_providers(anchor):
            if need <= 1e-6:
                break
            if cap_init.get(p, 0.0) <= 1e-6:
                continue
            di = _l1(_ij(env, env_plan.sites[p].xz), _ij(env, env_plan.sites[anchor].xz))
            if di > max_radius:
                continue
            pull = min(need, cap_init[p])
            if pull <= 1e-6:
                continue
            cap_init[p] -= pull
            need -= pull
            flows.append(Flow(kind=kind, src=p, dst=anchor, amount=float(pull), dist_l1=float(di)))
    return flows

def compute_flows(plan: Plan, env: Environment, cfg: Dict[str, float]) -> FlowResult:
    global env_plan
    env_plan = plan

    _ensure_clusters(plan, env, cfg)

    sust = [i for i, s in enumerate(plan.sites) if s.role == "sustenance"]
    mats = [i for i, s in enumerate(plan.sites) if s.role == "materials"]
    defe = [i for i, s in enumerate(plan.sites) if s.role == "defense"]
    trad = [i for i, s in enumerate(plan.sites) if s.role == "trade"]
    shel = [i for i, s in enumerate(plan.sites) if s.role == "shelter"]

    clusters = getattr(plan, "_clusters", []) or []
    anchors = [cl.anchor_idx for cl in clusters] if clusters else shel

    cap_food = {i: max(0.0, float(site_capacity(plan, i))) for i in sust}
    cap_jobs = {i: max(0.0, float(site_capacity(plan, i))) for i in (mats + defe + trad)}

    demand_nodes_food = list(anchors)
    demand_nodes_jobs = list(anchors)

    R = _cfg_assign_radius(cfg)

    food_flows = _route_greedy(
        env=env, demand_nodes=demand_nodes_food, capacity_nodes=sust,
        cap_init=cap_food, max_radius=R, kind="food",
    )

    job_providers = mats + defe + trad
    jobs_flows = _route_greedy(
        env=env, demand_nodes=demand_nodes_jobs, capacity_nodes=job_providers,
        cap_init=cap_jobs, max_radius=R, kind="jobs",
    )

    trade_flows: List[Flow] = []
    r_trade = int(cfg.get("LINK_R_TRADE", 0))
    if r_trade > 0 and trad:
        econ = sust + mats
        for t in trad:
            ti, tj = _ij(env, plan.sites[t].xz)
            best, bestd = None, 1e9
            for e in econ:
                di = _l1((ti, tj), _ij(env, plan.sites[e].xz))
                if di < bestd:
                    best, bestd = e, di
            if best is not None and bestd <= r_trade:
                amt = float(np.sqrt(max(0.0, plan.sites[t].score) * max(0.0, plan.sites[best].score)))
                if amt > 1e-6:
                    trade_flows.append(Flow(kind="trade", src=t, dst=best, amount=amt, dist_l1=float(bestd)))

    compute_unmet(plan, env, {"R_ASSIGN": R})
    unmet = []
    for cl in getattr(plan, "_clusters", []) or []:
        unmet.append((plan.sites[cl.anchor_idx].idx, float(cl.unmet_food), float(cl.unmet_jobs)))

    totals = {
        "food": float(sum(f.amount for f in food_flows)),
        "jobs": float(sum(f.amount for f in jobs_flows)),
        "trade": float(sum(f.amount for f in trade_flows)),
    }

    fr = FlowResult(
        food=food_flows,
        jobs=jobs_flows,
        trade=trade_flows,
        totals=totals,
        unmet_by_cluster=unmet,
    )

    hub_idx = next((i for i, s in enumerate(plan.sites) if s.role == "hub"), None)
    if hub_idx is not None and bool(cfg.get("FLOWS_TO_HUB", True)):
        anchors = [cl.anchor_idx for cl in getattr(plan, "_clusters", []) or []]
        links: List[Tuple[int, int, float]] = []
        for a in anchors:
            ai, aj = _ij(env, plan.sites[a].xz)
            hi, hj = _ij(env, plan.sites[hub_idx].xz)
            links.append((int(a), int(hub_idx), float(_l1((ai, aj), (hi, hj)))))
        fr.hub_links = links

    return fr

__all__ = ["Flow", "FlowResult", "compute_flows"]

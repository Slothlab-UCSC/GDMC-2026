# planner/features/engine.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple
from collections import deque, defaultdict
import logging
import math
import numpy as np

from ..signals.build import build_signals, Signals
from ..core.hub import pick_hub
from ..core.placement import best_placement
from ..core.needs import Needs
from ..core.influence import FieldBank
from ..core.edges import build_edges
from ..core.flows import compute_flows
from ..features.variants import assign_variant

logger = logging.getLogger(__name__)

try:
    from ..core.model import Site, Plan 
except Exception:
    @dataclass
    class Site:
        idx: int
        role: str
        variant: str
        xz: Tuple[int, int]
        y: float
        score: float
        influence_radius: int
        breakdown: Dict[str, float]
        notes: Dict[str, Any] = field(default_factory=dict)

    @dataclass
    class Plan:
        theme: str
        seed: int
        bounds: Dict[str, int]
        config: Dict[str, Any]
        sites: List[Site] = field(default_factory=list)
        edges: List[Tuple[int, int, str]] = field(default_factory=list)
        _signals: Optional[Signals] = None


def _infer_theme_safe(env) -> str:
    try:
        from ..features.theme import infer_theme
        return str(infer_theme(env))
    except Exception:
        return "temperate"

def _ij_to_xz(env, i: int, j: int) -> Tuple[int, int]:
    if hasattr(env, "ij_to_xz") and callable(env.ij_to_xz):
        return env.ij_to_xz(i, j)
    return env.xmin + j, env.zmin + i

def _xz_to_ij(env, x: int, z: int) -> Tuple[int, int]:
    if hasattr(env, "xz_to_ij") and callable(env.xz_to_ij):
        return env.xz_to_ij(x, z)
    return z - env.zmin, x - env.xmin

def _l2(a: Tuple[int, int], b: Tuple[int, int]) -> float:
    dx = float(a[0] - b[0]); dz = float(a[1] - b[1])
    return math.hypot(dx, dz)

def _l1(a: Tuple[int, int], b: Tuple[int, int]) -> float:
    return float(abs(a[0] - b[0]) + abs(a[1] - b[1]))

def _disk_stamp(radius: int) -> np.ndarray:
    r = int(max(0, radius))
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    return ((xx * xx + yy * yy) <= (r * r + 0.25)).astype(np.bool_)

def _stamp_bool(mask: np.ndarray, center_ij: Tuple[int, int], stamp: np.ndarray) -> None:
    H, W = mask.shape
    i, j = int(center_ij[0]), int(center_ij[1])
    r = (stamp.shape[0] - 1) // 2
    top = max(0, i - r); left = max(0, j - r)
    bottom = min(H, i + r + 1); right = min(W, j + r + 1)
    si0 = top - (i - r); sj0 = left - (j - r)
    si1 = si0 + (bottom - top); sj1 = sj0 + (right - left)
    if top < bottom and left < right:
        mask[top:bottom, left:right] |= stamp[si0:si1, sj0:sj1]

def _edge_kind(a_role: str, b_role: str) -> str:
    if a_role == "shelter" and b_role == "shelter":
        return "road"
    s = {a_role, b_role}
    if "trade" in s:      return "trade"
    if "sustenance" in s: return "food"
    return "job"

def _sample_weighted(rng: np.random.Generator, weights: Dict[str, float]) -> str:
    roles = list(weights.keys())
    w = np.array([max(0.0, float(weights[r])) for r in roles], dtype=np.float32)
    tot = float(w.sum())
    if tot <= 0.0:
        return roles[0]
    p = w / tot
    return str(rng.choice(roles, p=p))

def _need_score(needs: Any, role: str) -> float:
    for name in ("score_of", "score", "get_score", "priority_of"):
        fn = getattr(needs, name, None)
        if callable(fn):
            try:
                return float(fn(role))
            except Exception:
                pass
    for attr in ("scores", "weights", "priorities", "needs"):
        d = getattr(needs, attr, None)
        if isinstance(d, dict) and role in d:
            try:
                return float(d[role])
            except Exception:
                pass
    try:
        return float(needs[role]) 
    except Exception:
        return 1.0 

def max_anchors_capacity(H: int, W: int, spacing: int, safety: float = 0.85) -> int:
    if spacing <= 0:
        return 10**9
    tiles = float(H * W)
    cell = float(spacing * spacing)
    return max(0, int((tiles / cell) * float(safety)))


def run(env, cfg: Dict[str, Any]) -> Tuple[Plan, FieldBank]:
    signals = build_signals(
        env.terrain if hasattr(env, "terrain") else env.tm,
        r_open=cfg["R_OPEN"],
        tau_open=cfg["TAU_OPEN"],
        water_ring_cfg=cfg["WATER_RING"],
    )
    env.signals = signals
    try:
        env.cfg = cfg
    except Exception:
        pass

    def _cell_is_unbuildable(ij: Tuple[int, int]) -> bool:
        i, j = int(ij[0]), int(ij[1])
        return bool(signals.water_mask[i, j] or signals.steep_mask[i, j])

    H, W = signals.height.shape

    if cfg.get("AUTO_DENSITY", True):
        k = float(cfg.get("DENSITY_K", 0.00035))
        cfg["MAX_SITES"] = max(int(cfg.get("MAX_SITES", 0)), int(round(k * H * W)))

    alpha = float(cfg.get("ALPHA_SPACING", 0.016))
    force_prop = bool(cfg.get("FORCE_PROPORTIONAL_SPACING", False))
    base_spacing = int(round(alpha * float(math.sqrt(H * W))))
    r_global = max(int(cfg.get("MIN_SPACING_GLOBAL", 75)), base_spacing if not force_prop else base_spacing)
    stamp_global = _disk_stamp(r_global)

    same_role_cfg = cfg.get("MIN_SPACING_SAME_ROLE") or {}
    r_same_role = {r: max(int(same_role_cfg.get(r, r_global)), r_global)
                   for r in ("sustenance", "materials", "shelter", "defense", "trade")}
    stamp_same = {role: _disk_stamp(r) for role, r in r_same_role.items()}

    fields = FieldBank(H, W, roles=("sustenance", "materials", "shelter", "defense", "trade"))
    blocked_global = np.zeros((H, W), dtype=np.bool_)
    blocked_role = {r: np.zeros((H, W), dtype=np.bool_) for r in r_same_role.keys()}
    soft_down = np.zeros((H, W), dtype=np.float32)

    anchor_mode = str(cfg.get("ANCHOR_MODE", "staged")).lower()
    anchor_types: Sequence[str] = tuple(cfg.get("ANCHOR_TYPES", ["hub", "shelter"]))
    assign_R = int(cfg.get("ANCHOR_ASSIGN_R", 140))   
    soft_R = int(cfg.get("ANCHOR_SOFT_R", 70))
    soft_alpha = float(cfg.get("ANCHOR_SOFT_R_ALPHA", 0.6))
    anchor_min_spacing = int(cfg.get("ANCHOR_MIN_SPACING", r_same_role["shelter"]))
    provider_max_frac = float(cfg.get("PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR", 1.0))  

    per_anchor_caps: Dict[str, int] = dict(cfg.get("PROVIDERS_PER_ANCHOR_CAP", {}))
    diminish = dict(cfg.get("PROVIDER_DIMINISHING", {"base": 1.0, "drop": 0.55}))
    drop_k = float(diminish.get("drop", 0.55))

    target_ratio = float(cfg.get("TARGET_PROVIDER_PER_ANCHOR", 3.2))
    stop_at_capacity = bool(cfg.get("STOP_AT_CAPACITY", True))

    branch_prob_after = float(cfg.get("BRANCH_PROB_AFTER_ANCHOR", 0.65))
    go_deep_prob = float(cfg.get("GO_DEEP_PROB", 0.35))
    max_depth = int(cfg.get("MAX_DEPTH", 5))

    iso_cfg = dict(cfg.get("ISOLATED_OUTPOST", {"enable": True, "prob": 0.08, "min_isolation": 240}))
    iso_enable = bool(iso_cfg.get("enable", True))
    iso_prob = float(iso_cfg.get("prob", 0.08))
    iso_min = int(iso_cfg.get("min_isolation", 240))

    cap_cfg = dict(cfg.get("CAPACITY", {"enable": True, "role_spacing": {"shelter": 120}, "safety_margin": 0.85}))
    cap_enable = bool(cap_cfg.get("enable", True))
    cap_spacing = int((cap_cfg.get("role_spacing") or {}).get("shelter", anchor_min_spacing))
    cap_safety = float(cap_cfg.get("safety_margin", 0.85))
    anchor_capacity = max_anchors_capacity(H, W, spacing=cap_spacing, safety=cap_safety) if cap_enable else 10**9

    min_anchors_bootstrap = int(cfg.get("MIN_ANCHORS", 4))
    global_jump_every     = int(cfg.get("ANCHOR_GLOBAL_EVERY", 2))
    repulse_r             = int(cfg.get("ANCHOR_REPULSION_R", max(160, anchor_min_spacing * 2)))
    repulse_k             = float(cfg.get("ANCHOR_REPULSION_STRENGTH", 0.45))

    needs = Needs(seed=int(cfg["SEED"]), pressure=float(cfg["NEED_PRESSURE"]), satiation=float(cfg["SATIATION_RATE"]))

    plan = Plan(
        theme=_infer_theme_safe(env),
        seed=int(cfg["SEED"]),
        bounds={"xmin": env.xmin, "zmin": env.zmin, "H": H, "W": W},
        config=cfg,
        sites=[],
        edges=[],
    )
    plan._signals = signals

    hub_ij = pick_hub(env, cfg, signals)
    if hasattr(env, "set_hub"):
        env.set_hub(hub_ij)
    hub_xz = _ij_to_xz(env, *hub_ij)
    hub_height = float(signals.height[hub_ij])
    hub = Site(
        idx=0, role="hub", variant="hub", xz=hub_xz, y=hub_height,
        score=1.0, influence_radius=r_global, breakdown={"terrain": 1.0, "context": 0.0},
        notes={"picked": "hub_argmax"},
    )
    plan.sites.append(hub)
    _stamp_bool(blocked_global, hub_ij, stamp_global)
    fields.stamp("shelter", hub_ij, radius=max(8, r_global // 2), strength=1.0)

    rng = np.random.default_rng(int(cfg.get("SEED", 12345)) + 4242)
    anchors: List[int] = [hub.idx]
    anchor_depth: Dict[int, int] = {hub.idx: 0}
    anchor_done: Dict[int, bool] = defaultdict(lambda: False)
    provider_counts: Dict[int, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    anchor_children: Dict[int, List[int]] = defaultdict(list)

    current_anchor = hub.idx
    providers_total = 0

    max_sites_budget = int(cfg.get("MAX_SITES", 128))
    stall_cycles = int(cfg.get("STALL_CYCLES", 20))        
    improvement_cutoff = float(cfg.get("IMPROVEMENT_CUTOFF", 0.05))
    equilibrium_eps = float(cfg.get("EQUILIBRIUM_EPS", 0.60))
    soft_mult = float(cfg.get("SOFT_DECAY_RADIUS_MULT", 0.95))
    recent_scores: List[float] = []
    stalls = 0

    provider_roles: Sequence[str] = ("sustenance", "materials", "defense", "trade")

    def _reject_provider(anchor_idx: int, ij: Tuple[int, int]) -> Tuple[bool, float]:
        a_site = plan.sites[anchor_idx]
        a_xz = a_site.xz
        cand_xz = _ij_to_xz(env, *ij)

        d = _l2(cand_xz, a_xz)

        if d > float(assign_R):
            return True, 0.0

        soft_mul = 1.0
        if d > float(soft_R):
            soft_mul = math.exp(-soft_alpha * (d - float(soft_R)) / max(1.0, float(soft_R)))

        nearest_d = None
        for idx in anchors:
            if idx == anchor_idx:
                continue
            d_ab = _l2(a_xz, plan.sites[idx].xz)
            if nearest_d is None or d_ab < nearest_d:
                nearest_d = d_ab

        if nearest_d and d > provider_max_frac * nearest_d:
            return True, 0.0

        return False, soft_mul

    def _capacity_exhausted() -> bool:
        return len([i for i in anchors if plan.sites[i].role in anchor_types]) >= anchor_capacity

    def _global_ratio_exceeded() -> bool:
        a = max(1, len([i for i in anchors if plan.sites[i].role in anchor_types]))
        return (providers_total / float(a)) >= target_ratio

    def _need_anchor() -> bool:
        if stop_at_capacity and _capacity_exhausted():
            return False
        a = len([i for i in anchors if plan.sites[i].role in anchor_types])
        if a < min_anchors_bootstrap:
            return True
        return _global_ratio_exceeded()

    def _place_anchor_from(seed_anchor_idx: int) -> Optional[int]:
        role = "shelter"
        seed_ij = _xz_to_ij(env, *plan.sites[seed_anchor_idx].xz)
        fields.stamp(role, seed_ij, radius=max(12, anchor_min_spacing // 2), strength=-0.30)

        res = best_placement(
            env=env, role=role, fields=fields, needs=needs,
            blocked_global=blocked_global, blocked_same=blocked_role[role],
            soft_down=soft_down, cfg=cfg,
        )
        fields.stamp(role, seed_ij, radius=max(12, anchor_min_spacing // 2), strength=+0.30)
        if res is None:
            return None

        ij, score, breakdown, radius = res

        if _cell_is_unbuildable(ij):
            _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
            return None

        cand_xz = _ij_to_xz(env, *ij)
        for idx in anchors:
            if _l2(cand_xz, plan.sites[idx].xz) < float(anchor_min_spacing):
                _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
                return None

        variant, notes = assign_variant("shelter", env, ij)
        new_idx = len(plan.sites)
        new_site = Site(
            idx=new_idx, role="shelter", variant=variant,
            xz=cand_xz, y=float(signals.height[ij]),
            score=float(score), influence_radius=int(radius),
            breakdown={
                "terrain": float(breakdown.get("terrain", 0.0)),
                "context": float(breakdown.get("context", breakdown.get("influence", 0.0))),
            },
            notes=notes or {},
        )
        plan.sites.append(new_site)
        anchors.append(new_idx)
        anchor_children[seed_anchor_idx].append(new_idx)
        anchor_depth[new_idx] = min(max_depth, anchor_depth.get(seed_anchor_idx, 0) + 1)

        _stamp_bool(blocked_global, ij, stamp_global)
        _stamp_bool(blocked_role["shelter"], ij, stamp_same["shelter"])
        fields.stamp("shelter", ij, radius=radius, strength=1.0)
        fields.stamp("sustenance", ij, radius=max(8, radius // 2), strength=0.35)
        fields.stamp("materials",  ij, radius=max(8, radius // 2), strength=0.25)
        _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
        needs.on_place("shelter")

        parent = plan.sites[seed_anchor_idx]
        u, v = (seed_anchor_idx, new_idx) if seed_anchor_idx < new_idx else (new_idx, seed_anchor_idx)
        plan.edges.append((u, v, _edge_kind(parent.role, "shelter")))

        if iso_enable:
            min_a_dist = None
            for idx in anchors[:-1]:
                d = _l2(plan.sites[idx].xz, plan.sites[new_idx].xz)
                if min_a_dist == None or d < min_a_dist:
                    min_a_dist = d
            if (min_a_dist is None or min_a_dist >= float(iso_min)) and rng.random() < iso_prob:
                plan.sites[new_idx].notes["isolated_outpost"] = True
        return new_idx

    def _place_anchor_global() -> Optional[int]:
        role = "shelter"
        for idx in anchors:
            a_ij = _xz_to_ij(env, *plan.sites[idx].xz)
            fields.stamp(role, a_ij, radius=max(24, repulse_r), strength=-abs(repulse_k))

        res = best_placement(
            env=env, role=role, fields=fields, needs=needs,
            blocked_global=blocked_global, blocked_same=blocked_role[role],
            soft_down=soft_down, cfg=cfg,
        )
        if res is None:
            return None

        ij, score, breakdown, radius = res

        if _cell_is_unbuildable(ij):
            _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
            return None

        cand_xz = _ij_to_xz(env, *ij)
        for idx in anchors:
            if _l2(cand_xz, plan.sites[idx].xz) < float(anchor_min_spacing):
                _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
                return None

        variant, notes = assign_variant("shelter", env, ij)
        new_idx = len(plan.sites)
        new_site = Site(
            idx=new_idx, role="shelter", variant=variant,
            xz=cand_xz, y=float(signals.height[ij]),
            score=float(score), influence_radius=int(radius),
            breakdown={
                "terrain": float(breakdown.get("terrain", 0.0)),
                "context": float(breakdown.get("context", breakdown.get("influence", 0.0))),
            },
            notes=notes or {},
        )
        plan.sites.append(new_site)
        anchors.append(new_idx)
        anchor_children[anchors[0]].append(new_idx)
        anchor_depth[new_idx] = 1 + min((anchor_depth.get(a, 0) for a in anchors), default=0)

        _stamp_bool(blocked_global, ij, stamp_global)
        _stamp_bool(blocked_role["shelter"], ij, stamp_same["shelter"])
        fields.stamp("shelter", ij, radius=radius, strength=+1.0)
        fields.stamp("sustenance", ij, radius=max(8, radius // 2), strength=0.35)
        fields.stamp("materials",  ij, radius=max(8, radius // 2), strength=0.25)
        _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
        needs.on_place("shelter")

        u, v = (0, new_idx) if 0 < new_idx else (new_idx, 0)
        plan.edges.append((u, v, _edge_kind(plan.sites[0].role, "shelter")))
        return new_idx

    def _pick_provider_role_for(anchor_idx: int) -> Optional[str]:
        weights = {
            "sustenance": _need_score(needs, "sustenance"),
            "materials":  _need_score(needs, "materials"),
            "defense":    _need_score(needs, "defense"),
            "trade":      _need_score(needs, "trade"),
        }
        for r in list(weights.keys()):
            if per_anchor_caps.get(r, 1) <= provider_counts[anchor_idx][r]:
                weights[r] = 0.0
        if sum(1 for v in weights.values() if v > 0) == 0:
            return None
        return _sample_weighted(rng, weights)

    def _place_provider_near(anchor_idx: int, role: str) -> Optional[int]:
        a_ij = _xz_to_ij(env, *plan.sites[anchor_idx].xz)
        bias_r = max(8, min(assign_R, 96))
        fields.stamp(role, a_ij, radius=bias_r, strength=+0.40)

        attempts = 0
        new_idx = None
        while attempts < 12 and len(plan.sites) < max_sites_budget:
            attempts += 1
            res = best_placement(
                env=env, role=role, fields=fields, needs=needs,
                blocked_global=blocked_global, blocked_same=blocked_role[role],
                soft_down=soft_down, cfg=cfg,
            )
            if res is None:
                break

            ij, score, breakdown, radius = res

            if _cell_is_unbuildable(ij):
                _update_soft_down(soft_down, ij, base_radius=max(8, radius // 2), mult=soft_mult)
                fields.stamp(role, ij, radius=max(6, radius // 3), strength=-0.25)
                continue

            reject, soft_mul = _reject_provider(anchor_idx, ij)
            k = provider_counts[anchor_idx][role] 
            score_adj = float(score) * (drop_k ** k) * (soft_mul if soft_mul > 0 else 0.0)

            if reject or score_adj <= 0.0:
                _update_soft_down(soft_down, ij, base_radius=max(8, radius // 2), mult=soft_mult)
                fields.stamp(role, ij, radius=max(6, radius // 3), strength=-0.25)
                continue

            xz = _ij_to_xz(env, *ij)
            variant, notes = assign_variant(role, env, ij)
            new_idx = len(plan.sites)
            site = Site(
                idx=new_idx, role=role, variant=variant, xz=xz,
                y=float(signals.height[ij]), score=score_adj, influence_radius=int(radius),
                breakdown={
                    "terrain": float(breakdown.get("terrain", 0.0)),
                    "context": float(breakdown.get("context", breakdown.get("influence", 0.0))),
                },
                notes=notes or {},
            )
            plan.sites.append(site)

            _stamp_bool(blocked_global, ij, stamp_global)
            _stamp_bool(blocked_role[role], ij, stamp_same[role])
            fields.stamp(role, ij, radius=radius, strength=+1.0)
            if role == "sustenance":
                fields.stamp("shelter", ij, radius=max(8, radius // 3), strength=0.2)
            _update_soft_down(soft_down, ij, base_radius=r_global, mult=soft_mult)
            needs.on_place(role)

            u, v = (anchor_idx, new_idx) if anchor_idx < new_idx else (new_idx, anchor_idx)
            plan.edges.append((u, v, _edge_kind(plan.sites[anchor_idx].role, role)))
            recent_scores.append(score_adj)
            break

        fields.stamp(role, a_ij, radius=bias_r, strength=-0.40)
        return new_idx

    while len(plan.sites) < max_sites_budget:
        if len(recent_scores) >= 8 and float(np.mean(recent_scores[-8:])) < improvement_cutoff:
            stalls += 1
        if float(soft_down.mean()) >= equilibrium_eps:
            stalls += 1
        if stalls >= stall_cycles:
            break

        if anchor_mode == "staged" and _need_anchor():
            a_count = len([i for i in anchors if plan.sites[i].role in anchor_types])
            if a_count == 1 or (a_count % max(1, global_jump_every) == 0):
                if not (stop_at_capacity and _capacity_exhausted()):
                    new_anchor = _place_anchor_global()
                    if new_anchor is not None:
                        current_anchor = new_anchor
                        if plan.sites[new_anchor].notes.get("isolated_outpost", False):
                            anchor_done[new_anchor] = True
                        continue
            cand = sorted(anchors, key=lambda i: (anchor_depth.get(i, 0), len(anchor_children.get(i, []))))
            seed = cand[0] if cand else current_anchor
            if not (stop_at_capacity and _capacity_exhausted()):
                new_anchor = _place_anchor_from(seed)
                if new_anchor is not None:
                    current_anchor = new_anchor
                    if plan.sites[new_anchor].notes.get("isolated_outpost", False):
                        anchor_done[new_anchor] = True
                    continue

        if current_anchor not in anchors or anchor_done[current_anchor]:
            remaining = [i for i in anchors if not anchor_done[i]]
            if not remaining:
                if not (stop_at_capacity and _capacity_exhausted()):
                    seed = anchors[-1]
                    maybe = _place_anchor_from(seed)
                    if maybe is None:
                        break
                    current_anchor = maybe
                    if plan.sites[maybe].notes.get("isolated_outpost", False):
                        anchor_done[maybe] = True
                    continue
                break
            current_anchor = sorted(remaining, key=lambda i: (anchor_depth.get(i, 0), -plan.sites[i].score))[0]

        if plan.sites[current_anchor].notes.get("isolated_outpost", False):
            anchor_done[current_anchor] = True
            continue

        caps_hit = all(provider_counts[current_anchor][r] >= per_anchor_caps.get(r, 0) for r in provider_roles)
        if caps_hit:
            anchor_done[current_anchor] = True
        else:
            role = _pick_provider_role_for(current_anchor)
            if role is None:
                anchor_done[current_anchor] = True
            else:
                placed = _place_provider_near(current_anchor, role)
                if placed is not None:
                    provider_counts[current_anchor][role] += 1
                    providers_total += 1
                else:
                    provider_counts[current_anchor]["_fail_spins"] += 1
                    if provider_counts[current_anchor]["_fail_spins"] >= 6:
                        anchor_done[current_anchor] = True

        if anchor_done[current_anchor]:
            r = rng.random()
            moved = False
            if r < branch_prob_after and not (stop_at_capacity and _capacity_exhausted()):
                seeds = sorted(anchors, key=lambda i: (len(anchor_children.get(i, [])), anchor_depth.get(i, 0)))
                for s in seeds:
                    maybe = _place_anchor_from(s)
                    if maybe is not None:
                        current_anchor = maybe
                        moved = True
                        if plan.sites[maybe].notes.get("isolated_outpost", False):
                            anchor_done[maybe] = True
                        break
            if not moved and r < branch_prob_after + go_deep_prob:
                if not (stop_at_capacity and _capacity_exhausted()):
                    maybe = _place_anchor_from(current_anchor)
                    if maybe is not None:
                        current_anchor = maybe
                        moved = True
                        if plan.sites[maybe].notes.get("isolated_outpost", False):
                            anchor_done[maybe] = True
            if not moved:
                remaining = [i for i in anchors if not anchor_done[i]]
                if remaining:
                    current_anchor = sorted(remaining, key=lambda i: (anchor_depth.get(i, 0), -plan.sites[i].score))[0]
                else:
                    if not (stop_at_capacity and _capacity_exhausted()):
                        maybe = _place_anchor_from(anchors[-1])
                        if maybe is not None:
                            current_anchor = maybe
                            if plan.sites[maybe].notes.get("isolated_outpost", False):
                                anchor_done[maybe] = True
                        else:
                            break
                    else:
                        break

        if len(plan.sites) >= max_sites_budget:
            break

    plan.edges = build_edges(plan.sites, env, cfg, seed_edges=plan.edges)

    try:
        plan._flows = compute_flows(plan, env, cfg)
    except Exception:
        plan._flows = None 

    return plan, fields


def _update_soft_down(soft: np.ndarray, ij: Tuple[int, int], base_radius: int, mult: float) -> None:
    H, W = soft.shape
    radius = int(max(1, round(base_radius * float(mult))))
    r = radius
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    dist2 = (xx * xx + yy * yy).astype(np.float32)
    sigma2 = max((r * 0.5) ** 2, 1.0)
    kernel = np.exp(-dist2 / (2.0 * sigma2)).astype(np.float32)
    kernel /= (kernel.max() + 1e-6)

    i, j = int(ij[0]), int(ij[1])
    top = max(0, i - r); left = max(0, j - r)
    bottom = min(H, i + r + 1); right = min(W, j + r + 1)

    si0 = top  - (i - r)
    sj0 = left - (j - r)
    si1 = si0 + (bottom - top)
    sj1 = sj0 + (right  - left)

    soft[top:bottom, left:right] = np.maximum(
        soft[top:bottom, left:right],
        kernel[si0:si1, sj0:sj1]
    )

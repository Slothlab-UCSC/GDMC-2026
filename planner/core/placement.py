# planner/features/placement.py
from __future__ import annotations
import math
from typing import Any, Dict, Optional, Tuple, Sequence, Mapping
import numpy as np

from ..features.role_scorers import ROLE_SCORERS
from ..signals.build import boundary_mask 

def _safe01(a: np.ndarray) -> np.ndarray:
    return np.clip(a.astype(np.float32, copy=False), 0.0, 1.0)

def _valid_mask(env, role: str, blocked_global: np.ndarray, blocked_same: np.ndarray) -> np.ndarray:
    sig = env.signals
    base_valid = (~sig.water_mask) & (~sig.steep_mask) & (~blocked_global) & (~blocked_same)

    cfg = getattr(env, "cfg", {}) or {}
    m = int(cfg.get("BOUNDARY_MARGIN", 0) or 0)
    if m > 0:
        if role == "defense":
            if hasattr(env, "_boundary_penalty"):
                try:
                    delattr(env, "_boundary_penalty")
                except Exception:
                    pass
            return base_valid

        bm = boundary_mask(base_valid.shape, m)  
        policy = str(cfg.get("BOUNDARY_POLICY", "mask")).lower()
        if policy == "mask":
            base_valid &= bm
            if hasattr(env, "_boundary_penalty"):
                try:
                    delattr(env, "_boundary_penalty")
                except Exception:
                    pass
        else:
            setattr(env, "_boundary_penalty", (~bm).astype(np.float32))
    else:
        if hasattr(env, "_boundary_penalty"):
            try:
                delattr(env, "_boundary_penalty")
            except Exception:
                pass

    return base_valid


def _context_score(fields, role: str, shape: tuple[int, int]) -> np.ndarray:
    I = fields.for_role(role)
    if I is None:
        return np.zeros(shape, dtype=np.float32)
    I = I.astype(np.float32, copy=False)
    if I.size == 0:
        return np.zeros(shape, dtype=np.float32)
    m = float(I.max())
    return I / (m + 1e-9)

def _xz_to_ij(env, x: int, z: int) -> tuple[int, int]:
    if hasattr(env, "xz_to_ij") and callable(env.xz_to_ij):
        return env.xz_to_ij(x, z)
    return z - env.zmin, x - env.xmin

def best_placement(
    *,
    env: Any,
    role: str,
    fields: Any,
    needs: Any,
    blocked_global: np.ndarray,
    blocked_same: np.ndarray,
    soft_down: np.ndarray,
    cfg: Dict[str, Any],
) -> Optional[Tuple[Tuple[int, int], float, Dict[str, float], int]]:
    sig = env.signals
    H, W = sig.height.shape

    score_T = _safe01(ROLE_SCORERS.get(role, ROLE_SCORERS["_fallback"])(env))
    score_C = _safe01(_context_score(fields, role, (H, W)))

    lam_map = cfg.get("LAMBDA_TERRAIN", {}) or {}
    lam = float(lam_map.get(role, 0.6))
    blended = lam * score_T + (1.0 - lam) * score_C

    valid = _valid_mask(env, role, blocked_global, blocked_same)
    soft = _safe01(1.0 - soft_down) 
    final = np.where(valid, blended * soft, 0.0).astype(np.float32)

    pen = getattr(env, "_boundary_penalty", None)
    if isinstance(pen, np.ndarray) and pen.shape == final.shape:
        alpha = float(cfg.get("BOUNDARY_PENALTY_STRENGTH", 0.75))
        alpha = float(np.clip(alpha, 0.0, 1.0))
        final = final * (1.0 - alpha * _safe01(pen))

    idx = int(final.argmax())
    best = float(final.flat[idx])
    if best <= 1e-6:
        return None

    i = idx // W
    j = idx % W

    same_map = cfg.get("MIN_SPACING_SAME_ROLE", {}) or {}
    global_min = float(cfg.get("MIN_SPACING_GLOBAL", 12))
    r_inf = int(max(8, round(float(same_map.get(role, global_min)) * 0.75)))

    breakdown = {"terrain": float(score_T[i, j]), "context": float(score_C[i, j])}
    return ((i, j), best, breakdown, r_inf)


def score_provider_cell(
    *,
    env: Any,
    cfg: Mapping[str, Any],
    anchor_ij: tuple[int, int],
    other_anchor_ijs: Sequence[tuple[int, int]] | None,
    role: str,
    i: int,
    j: int,
) -> float:
    ai, aj = int(anchor_ij[0]), int(anchor_ij[1])
    d = abs(i - ai) + abs(j - aj) 

    assign_r = int(cfg.get("ANCHOR_ASSIGN_R", 90))
    if d > assign_r:
        return float("-inf")

    soft_r = int(cfg.get("ANCHOR_SOFT_R", max(1, assign_r // 2)))
    alpha  = float(cfg.get("ANCHOR_SOFT_R_ALPHA", 0.6))
    soft_pen = 1.0 if d <= soft_r else math.exp(
        -alpha * ((d - soft_r) / max(1.0, float(soft_r)))
    )

    frac = float(cfg.get("PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR", 0.8))
    if other_anchor_ijs:
        da = min(abs(ai - oi) + abs(aj - oj) for (oi, oj) in other_anchor_ijs)
        if d > frac * max(1, da):
            return float("-inf")

    score_T = _safe01(ROLE_SCORERS.get(role, ROLE_SCORERS["_fallback"])(env))
    return float(score_T[i, j]) * float(soft_pen)


def best_provider_placement_near_anchor(
    *,
    env: Any,
    role: str,
    fields: Any,
    needs: Any,
    blocked_global: np.ndarray,
    blocked_same: np.ndarray,
    soft_down: np.ndarray,
    cfg: Mapping[str, Any],
    anchor_ij: tuple[int, int],
    other_anchor_ijs: Sequence[tuple[int, int]] | None = None,
) -> Optional[Tuple[Tuple[int, int], float, Dict[str, float], int]]:
    sig = env.signals
    H, W = sig.height.shape

    score_T = _safe01(ROLE_SCORERS.get(role, ROLE_SCORERS["_fallback"])(env))
    score_C = _safe01(_context_score(fields, role, (H, W)))
    lam_map = cfg.get("LAMBDA_TERRAIN", {}) or {}
    lam = float(lam_map.get(role, 0.6))
    blended = lam * score_T + (1.0 - lam) * score_C

    valid = _valid_mask(env, role, blocked_global, blocked_same)

    ai, aj = int(anchor_ij[0]), int(anchor_ij[1])
    I = np.arange(H, dtype=np.int32)[:, None]
    J = np.arange(W, dtype=np.int32)[None, :]
    D = np.abs(I - ai) + np.abs(J - aj)  

    assign_r = int(cfg.get("ANCHOR_ASSIGN_R", 90))
    soft_r   = int(cfg.get("ANCHOR_SOFT_R", max(1, assign_r // 2)))
    alpha    = float(cfg.get("ANCHOR_SOFT_R_ALPHA", 0.6))

    within_hard = (D <= assign_r)

    frac = float(cfg.get("PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR", 0.8))
    if other_anchor_ijs:
        da = min(abs(ai - oi) + abs(aj - oj) for (oi, oj) in other_anchor_ijs)
        limit = float(frac * max(1, da))
        within_neighbor_rule = (D.astype(np.float32) <= limit)
    else:
        within_neighbor_rule = np.ones_like(within_hard, dtype=np.bool_)

    soft_pen = np.ones((H, W), dtype=np.float32)
    mask_soft = (D > soft_r)
    if np.any(mask_soft):
        soft_pen[mask_soft] = np.exp(
            -alpha * ((D[mask_soft].astype(np.float32) - float(soft_r)) / max(1.0, float(soft_r)))
        ).astype(np.float32)

    soft_deterrence = _safe01(1.0 - soft_down)

    final = np.where(
        valid & within_hard & within_neighbor_rule,
        blended * soft_deterrence * soft_pen,
        0.0
    ).astype(np.float32)

    pen = getattr(env, "_boundary_penalty", None)
    if isinstance(pen, np.ndarray) and pen.shape == final.shape:
        bp = float(cfg.get("BOUNDARY_PENALTY_STRENGTH", 0.75))
        bp = float(np.clip(bp, 0.0, 1.0))
        final = final * (1.0 - bp * _safe01(pen))

    idx = int(final.argmax())
    best = float(final.flat[idx])
    if best <= 1e-6:
        return None

    i = idx // W
    j = idx % W

    same_map = cfg.get("MIN_SPACING_SAME_ROLE", {}) or {}
    global_min = float(cfg.get("MIN_SPACING_GLOBAL", 12))
    r_inf = int(max(8, round(float(same_map.get(role, global_min)) * 0.75)))

    breakdown = {"terrain": float(score_T[i, j]), "context": float(score_C[i, j])}
    return ((i, j), best, breakdown, r_inf)

def pick_provider_role_needed(
    *,
    order_of_needs: Sequence[str],
    per_anchor_counts: Mapping[str, int],
    caps: Mapping[str, int],
) -> Optional[str]:
    for r in order_of_needs:
        if int(per_anchor_counts.get(r, 0)) < int(caps.get(r, 0)):
            return r
    return None

__all__ = [
    "best_placement",
    "best_provider_placement_near_anchor",
    "score_provider_cell",
    "pick_provider_role_needed",
]

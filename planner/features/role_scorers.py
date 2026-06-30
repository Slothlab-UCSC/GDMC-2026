# planner/features/role_scorers.py
from __future__ import annotations
import numpy as np
from typing import Callable, Dict, Any

from ..utils.utils import safe01  

def _ensure(arr: np.ndarray | None, shape: tuple[int, int], default: float = 0.0) -> np.ndarray:
    if isinstance(arr, np.ndarray):
        return arr.astype(np.float32, copy=False)
    return np.full(shape, float(default), np.float32)

def _scorer_sustenance(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape

    fert        = _ensure(getattr(sig, "fertility_smooth", None), (H, W))
    flat        = _ensure(getattr(sig, "flatness", None), (H, W))
    slope       = _ensure(getattr(sig, "slope", None), (H, W))
    valley      = _ensure(getattr(sig, "valley_bonus", None), (H, W))
    waterp      = _ensure(getattr(sig, "water_ring_pref", None), (H, W))
    moisture    = _ensure(getattr(sig, "moisture", None), (H, W))
    height_pct  = _ensure(getattr(sig, "height_pct", None), (H, W))

    rock_density = _ensure(getattr(sig, "rock_density", None), (H, W))
    rock_mask    = _ensure(getattr(sig, "rock_mask", None), (H, W))
    shore        = _ensure(getattr(sig, "shore_mask", None), (H, W))
    tree_density = _ensure(getattr(sig, "tree_density", None), (H, W))

    openz_raw = getattr(sig, "open_zone_raw", None)
    if isinstance(openz_raw, np.ndarray):
        openz = _ensure(openz_raw, (H, W))
    else:
        openz = _ensure(getattr(sig, "open_zone", None), (H, W))

    # --- Mode 1: farmland / crop fields / stables on good soil ---
    farmland_raw = (
        0.50 * fert +               # fertile soil
        0.10 * moisture +           # not bone-dry
        0.15 * flat +               # easy to work the land
        0.10 * valley +             # valley floors are nice
        0.10 * (1.0 - slope) -      # avoid steep ground
        0.10 * rock_density -       # avoid exposed rock patches
        0.05 * rock_mask -          # and outright rock tiles
        0.10 * height_pct           # don't push farms onto the highest peaks
    )
    farmland = safe01(farmland_raw)

    # --- Mode 2: fishing / lakeside / riverside food ---
    fishing_raw = (
        0.55 * waterp +             # in the near-water ring
        0.20 * shore.astype(np.float32) +  # hugging the shore is good here
        0.10 * flat +               # some usable ground next to the shore
        0.10 * (1.0 - slope)        # avoid crazy cliffs
    )
    fishing = safe01(fishing_raw)

    # --- Mode 3: hunting / game from forests / grazing in open woodland ---
    hunting_raw = (
        0.50 * tree_density +       # wildlife-rich forest / woodland
        0.15 * flat +               # easier to camp/build small structures
        0.15 * (1.0 - slope) +      # not sheer slopes
        0.10 * openz +              # some openness near/within the forest
        0.10 * waterp               # wildlife near water
    )
    hunting = safe01(hunting_raw)

    s = np.maximum.reduce((farmland, fishing, hunting))
    return safe01(s)


def _scorer_materials(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape

    trees       = _ensure(getattr(sig, "tree_density", None), (H, W))
    ore         = _ensure(getattr(sig, "ore_density", None), (H, W))
    rock_dens   = _ensure(getattr(sig, "rock_density", None), (H, W))
    rock_mask   = _ensure(getattr(sig, "rock_mask", None), (H, W))
    mountain    = _ensure(getattr(sig, "mountain_mask", None), (H, W))
    rel_hz      = _ensure(getattr(sig, "rel_height_z", None), (H, W))
    slope       = _ensure(getattr(sig, "slope", None), (H, W))
    flat        = _ensure(getattr(sig, "flatness", None), (H, W))
    fert        = _ensure(getattr(sig, "fertility_smooth", None), (H, W))
    waterp      = _ensure(getattr(sig, "water_ring_pref", None), (H, W))
    shore       = _ensure(getattr(sig, "shore_mask", None), (H, W))

    rock_resource = np.maximum(rock_dens, rock_mask)

    ore_resource = ore

    wood_resource = trees

    mountain_pref = np.maximum(mountain, rel_hz)

    river_materials = 0.5 * waterp + 0.5 * shore.astype(np.float32)

    # Core resource strength
    resource_core = (
        0.50 * rock_resource +      # exposed rock / cliffs
        0.25 * wood_resource +      # forests for timber
        0.15 * ore_resource         # ore density (kept moderate)
    )

    s_raw = (
        resource_core +
        0.15 * mountain_pref +      # mountains & high-relief zones for mines
        0.10 * flat -               # some platform to actually build structures
        0.05 * slope +              # very steep is awkward
        0.10 * river_materials -    # riversides & shores for sand/clay/gravel
        0.15 * fert                 # try not to steal the best farmland
    )

    return safe01(s_raw)


def _scorer_shelter(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape
    openz_raw = getattr(sig, "open_zone_raw", None)
    if isinstance(openz_raw, np.ndarray):
        openz = _ensure(openz_raw, (H, W))
    else:
        openz = _ensure(getattr(sig, "open_zone", None), (H, W))

    flat       = _ensure(getattr(sig, "flatness", None), (H, W))
    valley     = _ensure(getattr(sig, "valley_bonus", None), (H, W))
    waterp     = _ensure(getattr(sig, "water_ring_pref", None), (H, W))
    slope      = _ensure(getattr(sig, "slope", None), (H, W))
    height_pct = _ensure(getattr(sig, "height_pct", None), (H, W))
    mountain   = _ensure(getattr(sig, "mountain_mask", None), (H, W))
    shore      = _ensure(getattr(sig, "shore_mask", None), (H, W))
    moisture   = _ensure(getattr(sig, "moisture", None), (H, W))
    fert       = _ensure(getattr(sig, "fertility_smooth", None), (H, W))

    s_raw = (
        0.35 * openz +                     # open, buildable terrain
        0.35 * flat +                      # shelter wants larger flat footprints
        0.10 * valley +                    # valley floors / gentle basins
        0.10 * waterp +                    # near rivers/lakes is good
        0.05 * height_pct +                # high *plateaus* OK
        0.05 * fert -                      # some fertility for gardens, not a huge driver
        0.10 * slope -                     # avoid steep slopes around the core
        0.10 * mountain -                  # don't sit directly on cliffy mountain tiles
        0.10 * shore.astype(np.float32) -  # avoid hugging coastline too hard
        0.05 * moisture                    # avoid swampy/waterlogged ground
    )

    return safe01(s_raw)


def _scorer_defense(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape

    height_pct = _ensure(getattr(sig, "height_pct", None), (H, W))
    openz      = _ensure(getattr(sig, "open_zone", None), (H, W))
    flat       = _ensure(getattr(sig, "flatness", None), (H, W))
    slope      = _ensure(getattr(sig, "slope", None), (H, W))
    shore_mask = _ensure(getattr(sig, "shore_mask", None), (H, W))

    mountain   = _ensure(getattr(sig, "mountain_mask", None), (H, W))
    rel_hz     = _ensure(getattr(sig, "rel_height_z", None), (H, W))

    plateau = 0.6 * flat + 0.4 * (1.0 - slope)  

    mountain_pref = np.maximum(mountain, rel_hz)

    I = np.arange(H, dtype=np.float32)[:, None]   
    J = np.arange(W, dtype=np.float32)[None, :]    

    dist_top    = I
    dist_bottom = (H - 1.0) - I
    dist_left   = J
    dist_right  = (W - 1.0) - J

    dist_vert  = np.minimum(dist_top, dist_bottom)   
    dist_horiz = np.minimum(dist_left, dist_right)  
    dist_edge  = np.minimum(dist_vert, dist_horiz)  

    if dist_edge.size > 0:
        dmax = float(dist_edge.max())
        if dmax > 0.0:
            border_pref = 1.0 - (dist_edge / dmax)  
        else:
            border_pref = np.zeros((H, W), dtype=np.float32)
    else:
        border_pref = np.zeros((H, W), dtype=np.float32)

    s = (
        0.45 * height_pct +
        0.20 * plateau +
        0.10 * openz +
        0.10 * mountain_pref +
        0.15 * border_pref -
        0.25 * shore_mask.astype(np.float32)
    )

    return safe01(s)

def _scorer_trade(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape

    ring   = _ensure(getattr(sig, "water_ring_pref", None), (H, W))
    flat   = _ensure(getattr(sig, "flatness", None), (H, W))
    shore  = _ensure(getattr(sig, "shore_mask", None), (H, W))
    openz  = _ensure(getattr(sig, "open_zone", None), (H, W))
    valley = _ensure(getattr(sig, "valley_bonus", None), (H, W))
    fert   = _ensure(getattr(sig, "fertility_smooth", None), (H, W))
    trees  = _ensure(getattr(sig, "tree_density", None), (H, W))
    slope  = _ensure(getattr(sig, "slope", None), (H, W))

    s_raw = (
        0.40 * ring +                      # along rivers / near-water corridors
        0.20 * flat +                      # plazas, roads, caravan space
        0.15 * openz +                     # open terrain for routes/districts
        0.10 * shore.astype(np.float32) +  # ports & ocean/coast trade
        0.05 * fert +                      # markets near productive hinterlands
        0.05 * valley +                    # valley routes / passes
        0.05 * trees -                     # forest-edge trading posts
        0.10 * slope                       # avoid very steep spots
    )

    return safe01(s_raw)

def _scorer_hub(env: Any) -> np.ndarray:
    sig = env.signals
    H, W = sig.height.shape
    openz  = _ensure(getattr(sig, "open_zone", None), (H, W))
    flat   = _ensure(getattr(sig, "flatness", None), (H, W))
    valley = _ensure(getattr(sig, "valley_bonus", None), (H, W))
    fert   = _ensure(getattr(sig, "fertility_smooth", None), (H, W))
    waterp = _ensure(getattr(sig, "water_ring_pref", None), (H, W))
    height = _ensure(getattr(sig, "height_pct", None), (H, W))
    s = 0.25*openz + 0.25*flat + 0.20*valley + 0.15*fert + 0.13*waterp + 0.02*height
    return safe01(s)

def _scorer_fallback(env: Any) -> np.ndarray:
    sig = env.signals
    return np.zeros_like(sig.height, dtype=np.float32)

ROLE_SCORERS: Dict[str, Callable[[Any], np.ndarray]] = {
    "hub":        _scorer_hub,
    "sustenance": _scorer_sustenance,
    "materials":  _scorer_materials,
    "shelter":    _scorer_shelter,
    "defense":    _scorer_defense,
    "trade":      _scorer_trade,
    "_fallback":  _scorer_fallback,
}

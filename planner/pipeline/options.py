from __future__ import annotations
"""
Planner/Terrain options split + normalization.
"""
from typing import Any, Dict, Mapping, MutableMapping, Optional, Sequence

_DEFAULT_HUB_WEIGHTS = {
    "open":   0.25,
    "flat":   0.25,
    "valley": 0.20,
    "fert":   0.15,
    "water":  0.13,
    "height": 0.02,
}

_DEFAULT_WATER_RING = {
    "near": 10,
    "far":  45,
    "shore_penalty": 0.15,
}

_DEFAULT_LAMBDA_TERRAIN = {
    "sustenance": 0.55,
    "materials":  0.50,
    "shelter":    0.55,
    "defense":    0.45,
    "trade":      0.50,
}

_DEFAULT_PROVIDERS_PER_ANCHOR_CAP = {
    "sustenance": 1,
    "materials":  1,
    "defense":    1,
    "trade":      1,
}

_DEFAULT_PROVIDER_DIMINISHING = {
    "base": 1.0,
    "drop": 0.55,
}

_DEFAULT_ISOLATED_OUTPOST = {
    "enable": True,
    "prob": 0.08,
    "min_isolation": 240,
}

_DEFAULT_CAPACITY = {
    "enable": True,
    "role_spacing": {"shelter": 120},
    "safety_margin": 0.85,
}

_DEFAULT_ROLE_DEGREE_CAPS = {
    "hub": 4, "shelter": 3, "trade": 3, "materials": 3, "sustenance": 3, "defense": 3,
}

_PLANNER_DEFAULTS = {
    "SEED": 12345,
    "R_OPEN": 32,
    "TAU_OPEN": 0.46,                        

    "HUB_WEIGHTS": _DEFAULT_HUB_WEIGHTS,
    "WATER_RING": _DEFAULT_WATER_RING,

    "AUTO_DENSITY": True,
    "DENSITY_K": 0.00035,

    "ALPHA_SPACING": 0.016,                   
    "FORCE_PROPORTIONAL_SPACING": False,     

    "MIN_SPACING_GLOBAL": 65,
    "MIN_SPACING_SAME_ROLE": {
        "sustenance": 85,
        "materials":  95,
        "shelter":    135,                 
        "defense":    110,
        "trade":      115,
    },

    "SOFT_DECAY_RADIUS_MULT": 0.95,

    "LAMBDA_TERRAIN": _DEFAULT_LAMBDA_TERRAIN,
    "NEED_PRESSURE": 0.80,
    "SATIATION_RATE": 0.70,

    "STALL_CYCLES": 20,                      
    "MAX_SITES": 128,                     
    "IMPROVEMENT_CUTOFF": 0.05,
    "EQUILIBRIUM_EPS": 0.60,                 

    "LINK_R_FOOD": 90,
    "LINK_R_JOB": 110,
    "LINK_R_TRADE": 130,
    "LINK_R_HUB": 360,
    "R_ASSIGN": 140,                         

    "BOUNDARY_MARGIN": 10,
    "BOUNDARY_POLICY": "penalize",
    "BOUNDARY_PENALTY_STRENGTH": 0.75,

    "FLOW_FEEDBACK_K": 5,

    "RANDOM_PULSE": 0.04,

    "CONNECTIVITY_STRATEGY": "knn_mst",
    "KNN_K": 3,
    "EDGES_FORCE_CONNECTED": True,

    "ROLE_DEGREE_CAPS": _DEFAULT_ROLE_DEGREE_CAPS,

    "FLOWS_TO_HUB": True,

    "SELF_SUFF": {
        "enable": True,
        "prob_base": 0.08,
        "min_isolation": 240,
    },

    "LOCAL_FILL_QUOTA": 4,                  
    "ANCHOR_ROLE_CAP": 1,                     
    "BRANCH_PROB": 0.9,                     
    "BRANCH_DIST_MIN": 120,
    "BRANCH_DIST_MAX": 360,

    "REQUIRE_EARLY_SHELTER": True,            
    "EARLY_SHELTER_MIN": 100,
    "EARLY_SHELTER_MAX": 600,

    "ANCHOR_MODE": "staged",                  
    "ANCHOR_TYPES": ["hub", "shelter"],
    "ANCHOR_ASSIGN_R": 160,                  
    "ANCHOR_SOFT_R": 70,
    "ANCHOR_SOFT_R_ALPHA": 0.6,
    "ANCHOR_MIN_SPACING": 120,
    "PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR": 1.0,  

    "PROVIDERS_PER_ANCHOR_CAP": _DEFAULT_PROVIDERS_PER_ANCHOR_CAP,
    "PROVIDER_DIMINISHING": _DEFAULT_PROVIDER_DIMINISHING,

    "TARGET_PROVIDER_PER_ANCHOR": 3.2,
    "STOP_AT_CAPACITY": True,

    "BRANCH_PROB_AFTER_ANCHOR": 0.65,
    "GO_DEEP_PROB": 0.35,
    "MAX_DEPTH": 5,

    "ISOLATED_OUTPOST": _DEFAULT_ISOLATED_OUTPOST,

    "CAPACITY": _DEFAULT_CAPACITY,

    "MIN_ANCHORS": 4,                           
    "ANCHOR_GLOBAL_EVERY": 2,                
    "ANCHOR_REPULSION_R": 240,                 
    "ANCHOR_REPULSION_STRENGTH": 0.45,       

    "Visualization": {
        "Render PNG": True,
        "Show Influence": True,
        "Background": "biome",
    },
}

_TERRAIN_ALLOWLIST = set((
    "save_npz", "biome_mode", "chunk_pad", "scan_radius",
    "elev_norm_window", "slope_window",
))

# ----------------------------
# Public API
# ----------------------------
def extract_terrain_opts(options: Mapping[str, Any]) -> Dict[str, Any]:
    if not options:
        return {}
    terr = options.get("Terrain")
    if isinstance(terr, Mapping):
        return dict(terr)
    return {k: v for k, v in options.items() if k in _TERRAIN_ALLOWLIST}

def extract_planner_opts(options: Mapping[str, Any]) -> tuple[Dict[str, Any], Dict[str, Any]]:
    if not options:
        return {}, {}
    if isinstance(options.get("Planner"), Mapping):
        planner_ui = dict(options["Planner"])
        out_cfg = dict(options.get("Output", {})) if isinstance(options.get("Output"), Mapping) else {}
        return planner_ui, out_cfg
    return dict(options), {}

def normalize_planner_cfg(planner_opts: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    cfg: Dict[str, Any] = deep_copy(_PLANNER_DEFAULTS)
    src = planner_opts or {}

    _merge_scalar(cfg, src, "SEED", int)
    _merge_scalar(cfg, src, "R_OPEN", int)
    _merge_scalar(cfg, src, "TAU_OPEN", float)

    _merge_scalar(cfg, src, "AUTO_DENSITY", bool)
    _merge_scalar(cfg, src, "DENSITY_K", float)
    _merge_scalar(cfg, src, "ALPHA_SPACING", float)
    _merge_scalar(cfg, src, "FORCE_PROPORTIONAL_SPACING", bool)

    _merge_scalar(cfg, src, "MIN_SPACING_GLOBAL", int)
    _merge_scalar(cfg, src, "SOFT_DECAY_RADIUS_MULT", float)
    _merge_scalar(cfg, src, "NEED_PRESSURE", float)
    _merge_scalar(cfg, src, "SATIATION_RATE", float)
    _merge_scalar(cfg, src, "STALL_CYCLES", int)
    _merge_scalar(cfg, src, "MAX_SITES", int)
    _merge_scalar(cfg, src, "IMPROVEMENT_CUTOFF", float)
    _merge_scalar(cfg, src, "EQUILIBRIUM_EPS", float)

    _merge_scalar(cfg, src, "LINK_R_FOOD", int)
    _merge_scalar(cfg, src, "LINK_R_JOB", int)
    _merge_scalar(cfg, src, "LINK_R_TRADE", int)
    _merge_scalar(cfg, src, "LINK_R_HUB", int)
    _merge_scalar(cfg, src, "R_ASSIGN", int)

    _merge_scalar(cfg, src, "BOUNDARY_MARGIN", int)
    if "BOUNDARY_POLICY" in src:
        pol = str(src["BOUNDARY_POLICY"]).lower()
        if pol in ("mask", "penalize"):
            cfg["BOUNDARY_POLICY"] = pol
    _merge_scalar(cfg, src, "BOUNDARY_PENALTY_STRENGTH", float)
    _merge_scalar(cfg, src, "FLOW_FEEDBACK_K", int)
    _merge_scalar(cfg, src, "RANDOM_PULSE", float)

    if "CONNECTIVITY_STRATEGY" in src:
        st = str(src["CONNECTIVITY_STRATEGY"]).lower()
        if st in ("knn_mst",):
            cfg["CONNECTIVITY_STRATEGY"] = st
    _merge_scalar(cfg, src, "KNN_K", int)
    if "EDGES_FORCE_CONNECTED" in src:
        cfg["EDGES_FORCE_CONNECTED"] = bool(src["EDGES_FORCE_CONNECTED"])

    if "FLOWS_TO_HUB" in src:
        cfg["FLOWS_TO_HUB"] = bool(src["FLOWS_TO_HUB"])

    if isinstance(src.get("SELF_SUFF"), Mapping):
        SS = dict(_PLANNER_DEFAULTS["SELF_SUFF"])
        ssrc = src["SELF_SUFF"]
        if "enable" in ssrc:        SS["enable"] = bool(ssrc["enable"])
        if "prob_base" in ssrc:     SS["prob_base"] = float(ssrc["prob_base"])
        if "min_isolation" in ssrc: SS["min_isolation"] = int(ssrc["min_isolation"])
        cfg["SELF_SUFF"] = SS

    cfg["HUB_WEIGHTS"] = _merge_nested_dict(
        base=_PLANNER_DEFAULTS["HUB_WEIGHTS"],
        override=src.get("HUB_WEIGHTS"),
        value_type=float,
    )
    cfg["WATER_RING"] = _merge_nested_dict(
        base=_PLANNER_DEFAULTS["WATER_RING"],
        override=src.get("WATER_RING"),
        value_type=float,
    )
    cfg["WATER_RING"]["near"] = int(round(cfg["WATER_RING"]["near"]))
    cfg["WATER_RING"]["far"] = int(round(cfg["WATER_RING"]["far"]))
    cfg["WATER_RING"]["shore_penalty"] = float(cfg["WATER_RING"]["shore_penalty"])

    cfg["LAMBDA_TERRAIN"] = _merge_nested_dict(
        base=_PLANNER_DEFAULTS["LAMBDA_TERRAIN"],
        override=src.get("LAMBDA_TERRAIN"),
        value_type=float,
    )

    if isinstance(src.get("MIN_SPACING_SAME_ROLE"), Mapping):
        cfg["MIN_SPACING_SAME_ROLE"] = {
            **_PLANNER_DEFAULTS["MIN_SPACING_SAME_ROLE"],
            **{k: int(v) for k, v in src["MIN_SPACING_SAME_ROLE"].items()},
        }

    if "ANCHOR_MODE" in src:
        mode = str(src["ANCHOR_MODE"]).lower()
        if mode in ("staged", "free"):
            cfg["ANCHOR_MODE"] = mode
    if isinstance(src.get("ANCHOR_TYPES"), Sequence) and not isinstance(src["ANCHOR_TYPES"], (str, bytes)):
        cfg["ANCHOR_TYPES"] = [str(x) for x in src["ANCHOR_TYPES"]]

    _merge_scalar(cfg, src, "ANCHOR_ASSIGN_R", int)
    _merge_scalar(cfg, src, "ANCHOR_SOFT_R", int)
    _merge_scalar(cfg, src, "ANCHOR_SOFT_R_ALPHA", float)
    _merge_scalar(cfg, src, "ANCHOR_MIN_SPACING", int)
    _merge_scalar(cfg, src, "PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR", float)

    _merge_scalar(cfg, src, "MIN_ANCHORS", int)
    _merge_scalar(cfg, src, "ANCHOR_GLOBAL_EVERY", int)
    _merge_scalar(cfg, src, "ANCHOR_REPULSION_R", int)
    _merge_scalar(cfg, src, "ANCHOR_REPULSION_STRENGTH", float)

    try:
        ms = int(cfg["MIN_SPACING_SAME_ROLE"].get("shelter", 0))
        cfg["MIN_SPACING_SAME_ROLE"]["shelter"] = max(ms, int(cfg["ANCHOR_MIN_SPACING"]))
    except Exception:
        pass

    if isinstance(src.get("PROVIDERS_PER_ANCHOR_CAP"), Mapping):
        caps = {**_DEFAULT_PROVIDERS_PER_ANCHOR_CAP}
        for k, v in src["PROVIDERS_PER_ANCHOR_CAP"].items():
            try:
                caps[str(k)] = int(v)
            except Exception:
                pass
        cfg["PROVIDERS_PER_ANCHOR_CAP"] = caps

    if isinstance(src.get("PROVIDER_DIMINISHING"), Mapping):
        pd = {**_DEFAULT_PROVIDER_DIMINISHING}
        if "base" in src["PROVIDER_DIMINISHING"]:
            pd["base"] = float(src["PROVIDER_DIMINISHING"]["base"])
        if "drop" in src["PROVIDER_DIMINISHING"]:
            pd["drop"] = float(src["PROVIDER_DIMINISHING"]["drop"])
        cfg["PROVIDER_DIMINISHING"] = pd

    _merge_scalar(cfg, src, "TARGET_PROVIDER_PER_ANCHOR", float)
    _merge_scalar(cfg, src, "STOP_AT_CAPACITY", bool)

    _merge_scalar(cfg, src, "BRANCH_PROB_AFTER_ANCHOR", float)
    _merge_scalar(cfg, src, "GO_DEEP_PROB", float)
    _merge_scalar(cfg, src, "MAX_DEPTH", int)

    if isinstance(src.get("ISOLATED_OUTPOST"), Mapping):
        iso = {**_DEFAULT_ISOLATED_OUTPOST}
        ssrc = src["ISOLATED_OUTPOST"]
        if "enable" in ssrc:        iso["enable"] = bool(ssrc["enable"])
        if "prob" in ssrc:          iso["prob"] = float(ssrc["prob"])
        if "min_isolation" in ssrc: iso["min_isolation"] = int(ssrc["min_isolation"])
        cfg["ISOLATED_OUTPOST"] = iso

    if isinstance(src.get("CAPACITY"), Mapping):
        cap = {**_DEFAULT_CAPACITY}
        ssrc = src["CAPACITY"]
        if "enable" in ssrc:         cap["enable"] = bool(ssrc["enable"])
        if "role_spacing" in ssrc and isinstance(ssrc["role_spacing"], Mapping):
            rs = {k: int(v) for k, v in ssrc["role_spacing"].items()}
            cap["role_spacing"] = {**_DEFAULT_CAPACITY["role_spacing"], **rs}
        if "safety_margin" in ssrc:  cap["safety_margin"] = float(ssrc["safety_margin"])
        cfg["CAPACITY"] = cap

    _merge_scalar(cfg, src, "LOCAL_FILL_QUOTA", int)
    _merge_scalar(cfg, src, "ANCHOR_ROLE_CAP", int)
    _merge_scalar(cfg, src, "BRANCH_PROB", float)
    _merge_scalar(cfg, src, "BRANCH_DIST_MIN", int)
    _merge_scalar(cfg, src, "BRANCH_DIST_MAX", int)
    _merge_scalar(cfg, src, "REQUIRE_EARLY_SHELTER", bool)
    _merge_scalar(cfg, src, "EARLY_SHELTER_MIN", int)
    _merge_scalar(cfg, src, "EARLY_SHELTER_MAX", int)

    vis_src = src.get("Visualization")
    if isinstance(vis_src, Mapping):
        vis = {**_PLANNER_DEFAULTS["Visualization"]}
        if "Render PNG" in vis_src:
            vis["Render PNG"] = bool(vis_src["Render PNG"])
        if "Show Influence" in vis_src:
            vis["Show Influence"] = bool(vis_src["Show Influence"])
        if "Background" in vis_src:
            bg = str(vis_src["Background"]).lower()
            if bg in ("biome", "elevation", "none"):
                vis["Background"] = {"biome": "biome", "elevation": "elevation", "none": "none"}[bg]
        cfg["Visualization"] = vis

    _assert_between(cfg["TAU_OPEN"], 0.0, 1.0, "TAU_OPEN")
    _assert_between(cfg["IMPROVEMENT_CUTOFF"], 0.0, 1.0, "IMPROVEMENT_CUTOFF")
    _assert_between(cfg["EQUILIBRIUM_EPS"], 0.0, 1.0, "EQUILIBRIUM_EPS")

    for k, v in cfg["HUB_WEIGHTS"].items():
        _assert_between(float(v), 0.0, 1.0, f"HUB_WEIGHTS[{k}]")
    for k, v in cfg["LAMBDA_TERRAIN"].items():
        _assert_between(float(v), 0.0, 1.0, f"LAMBDA_TERRAIN[{k}]")

    if cfg["WATER_RING"]["near"] < 0 or cfg["WATER_RING"]["far"] <= cfg["WATER_RING"]["near"]:
        raise ValueError("WATER_RING distances invalid: expected 0 <= near < far.")

    _assert_between(float(cfg["ANCHOR_SOFT_R_ALPHA"]), 0.0, 5.0, "ANCHOR_SOFT_R_ALPHA")
    _assert_between(float(cfg["PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR"]), 0.0, 1.0, "PROVIDER_MAX_FRAC_OF_NEXT_ANCHOR")
    _assert_between(float(cfg["BRANCH_PROB_AFTER_ANCHOR"]), 0.0, 1.0, "BRANCH_PROB_AFTER_ANCHOR")
    _assert_between(float(cfg["GO_DEEP_PROB"]), 0.0, 1.0, "GO_DEEP_PROB")
    _assert_between(float(cfg["CAPACITY"]["safety_margin"]), 0.0, 1.0, "CAPACITY.safety_margin")
    _assert_between(float(cfg["PROVIDER_DIMINISHING"]["drop"]), 0.0, 1.0, "PROVIDER_DIMINISHING.drop")
    _assert_between(float(cfg["ANCHOR_REPULSION_STRENGTH"]), 0.0, 2.0, "ANCHOR_REPULSION_STRENGTH")

    try:
        if int(cfg["R_ASSIGN"]) > int(cfg["ANCHOR_ASSIGN_R"]) * 2:
            cfg["R_ASSIGN"] = int(cfg["ANCHOR_ASSIGN_R"])
    except Exception:
        pass

    try:
        if int(cfg["ANCHOR_SOFT_R"]) > int(cfg["ANCHOR_ASSIGN_R"]):
            cfg["ANCHOR_SOFT_R"] = int(cfg["ANCHOR_ASSIGN_R"])
    except Exception:
        pass

    if isinstance(cfg.get("ROLE_DEGREE_CAPS"), Mapping):
        caps = {}
        for k, v in cfg["ROLE_DEGREE_CAPS"].items():
            try:
                caps[str(k)] = int(v)
            except Exception:
                continue
        cfg["ROLE_DEGREE_CAPS"] = {**_DEFAULT_ROLE_DEGREE_CAPS, **caps}

    return cfg

def deep_copy(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: deep_copy(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        t = [deep_copy(v) for v in obj]
        return type(obj)(t) if isinstance(obj, tuple) else t
    return obj

def _merge_scalar(dst: MutableMapping[str, Any], src: Mapping[str, Any], key: str, cast: type) -> None:
    if key in src:
        try:
            dst[key] = cast(src[key])
        except Exception:
            pass

def _merge_nested_dict(base: Mapping[str, Any], override: Optional[Mapping[str, Any]], value_type: type) -> Dict[str, Any]:
    out = {k: value_type(v) for k, v in base.items()}
    if isinstance(override, Mapping):
        for k, v in override.items():
            try:
                out[k] = value_type(v)
            except Exception:
                pass
    return out

def _assert_between(value: float, lo: float, hi: float, name: str) -> None:
    if not (lo <= float(value) <= hi):
        raise ValueError(f"{name} must be in [{lo},{hi}], got {value}")

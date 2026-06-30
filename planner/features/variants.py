from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple, Dict, Any, Optional
import numpy as np
import logging

log = logging.getLogger(__name__)


@dataclass
class VariantResolution:
    name: str
    ij: Tuple[int, int]
    notes: Dict[str, Any]

def _mean(a: Optional[np.ndarray]) -> float:
    if a is None:
        return 0.0
    a = np.asarray(a, dtype=np.float32)
    if a.size == 0:
        return 0.0
    return float(np.nanmean(a))


def _window(slc: np.ndarray, i: int, j: int, r: int, H: int, W: int) -> np.ndarray:
    i0, i1 = max(0, i - r), min(H, i + r + 1)
    j0, j1 = max(0, j - r), min(W, j + r + 1)
    return slc[i0:i1, j0:j1]


def _get_layer_any(env, name: str) -> Optional[np.ndarray]:
    sig = getattr(env, "signals", None)
    if sig is not None and hasattr(sig, name):
        arr = getattr(sig, name)
        if isinstance(arr, np.ndarray):
            return arr

    layers = getattr(env, "layers", None)
    if isinstance(layers, dict) and isinstance(layers.get(name), np.ndarray):
        return layers[name]

    for attr in ("tm", "terrain"):
        obj = getattr(env, attr, None)
        if obj is None:
            continue
        if hasattr(obj, "layers") and isinstance(obj.layers, dict) and isinstance(obj.layers.get(name), np.ndarray):
            return obj.layers[name]
        if isinstance(obj, dict):
            L = obj.get("layers", obj)
            if isinstance(L, dict) and isinstance(L.get(name), np.ndarray):
                return L[name]

    return None


def _hash01(i: int, j: int, key: str) -> float:
    h = 2166136261  # FNV offset
    for c in key.encode("utf8"):
        h ^= c
        h = (h * 16777619) & 0xFFFFFFFF
    h ^= (i * 374761393) & 0xFFFFFFFF
    h = (h * 668265263) & 0xFFFFFFFF
    h ^= (j * 2246822519) & 0xFFFFFFFF
    h = (h * 3266489917) & 0xFFFFFFFF
    return h / 0xFFFFFFFF


def _chance(i: int, j: int, key: str, p: float) -> bool:
    p = max(0.0, min(1.0, p))
    return _hash01(i, j, key) < p

def resolve(role: str, env, ij: Tuple[int, int], cfg) -> VariantResolution:
    s = getattr(env, "signals", None)
    assert s is not None, "Signals required for variant resolution."

    i, j = int(ij[0]), int(ij[1])
    H, W = getattr(env, "H", None), getattr(env, "W", None)
    if H is None or W is None:
        if hasattr(env, "H_W"):
            H, W = env.H_W
        else:
            H, W = s.height.shape

    r = 2  

    shore_mask      = s.shore_mask
    fert_smooth     = s.fertility_smooth
    slope           = s.slope
    height_pct      = s.height_pct
    valley_bonus    = s.valley_bonus
    water_ring_pref = s.water_ring_pref
    flatness_layer  = s.flatness
    open_zone_layer = s.open_zone  

    tree_density      = _get_layer_any(env, "tree_density")
    ore_density       = _get_layer_any(env, "ore_density")
    mountain_mask     = _get_layer_any(env, "mountain_mask")
    rock_density_arr  = _get_layer_any(env, "rock_density")
    rock_mask_arr     = _get_layer_any(env, "rock_mask")
    moisture_arr      = _get_layer_any(env, "moisture")
    water_depth_norm  = _get_layer_any(env, "water_depth_norm")
    biome_simple_arr  = _get_layer_any(env, "biome_simplified")  

    shore_pct     = float(np.mean(_window(shore_mask, i, j, r, H, W)))
    fert_mean     = _mean(_window(fert_smooth,    i, j, r, H, W))
    tree_mean     = _mean(_window(tree_density,   i, j, r, H, W)) if tree_density   is not None else 0.0
    ore_mean      = _mean(_window(ore_density,    i, j, r, H, W)) if ore_density    is not None else 0.0
    slope_mean    = _mean(_window(slope,          i, j, r, H, W))
    flat_mean     = _mean(_window(flatness_layer, i, j, r, H, W))
    open_mean     = _mean(_window(open_zone_layer, i, j, r, H, W))
    mountain_pct  = float(np.mean(_window(mountain_mask, i, j, r, H, W))) if isinstance(mountain_mask, np.ndarray) else 0.0
    rock_mean     = _mean(_window(rock_density_arr, i, j, r, H, W)) if rock_density_arr is not None else 0.0
    rock_mask_pct = float(np.mean(_window(rock_mask_arr, i, j, r, H, W))) if isinstance(rock_mask_arr, np.ndarray) else 0.0
    moisture_mean = _mean(_window(moisture_arr, i, j, r, H, W)) if moisture_arr is not None else 0.0
    depth_mean    = _mean(_window(water_depth_norm, i, j, r, H, W)) if water_depth_norm is not None else 0.0

    height_here  = float(height_pct[i, j])
    valley_here  = float(valley_bonus[i, j])
    near_water   = float(water_ring_pref[i, j])

    if tree_density is not None:
        forest_biome_like = (tree_mean >= 0.55 and open_mean <= 0.35)
    else:
        forest_biome_like = False

    if H > 0 and W > 0:
        dist_edge_ij = float(min(i, H - 1 - i, j, W - 1 - j))
        max_edge = float(max(1, min(H, W) // 2))
        border_pref = 1.0 - np.clip(dist_edge_ij / max_edge, 0.0, 1.0)
    else:
        border_pref = 0.0

    notes: Dict[str, Any] = {
        "shore_pct": round(shore_pct, 3),
        "fert_mean": round(fert_mean, 3),
        "tree_mean": round(tree_mean, 3),
        "ore_mean": round(ore_mean, 3),
        "slope_mean": round(slope_mean, 3),
        "flat_mean": round(flat_mean, 3),
        "open_mean": round(open_mean, 3),
        "mountain_pct": round(mountain_pct, 3),
        "rock_mean": round(rock_mean, 3),
        "rock_mask_pct": round(rock_mask_pct, 3),
        "moisture_mean": round(moisture_mean, 3),
        "water_depth_mean": round(depth_mean, 3),
        "height_pct": round(height_here, 3),
        "valley": round(valley_here, 3),
        "near_water": round(near_water, 3),
        "border_pref": round(border_pref, 3),
        "forest_biome_like": bool(forest_biome_like),
    }

    # HUB (kept for completeness; engine usually sets variant="hub")
    if role == "hub":
        notes["variant_role"] = "hub:capital_town"
        return VariantResolution("capital_town", (i, j), notes)

    # -------------------------------------------------------------------------
    # SUSTENANCE variants
    # -------------------------------------------------------------------------
    if role == "sustenance":
        # 1) Fishery: clearly on/near shore or river, gentle slopes.
        if shore_pct >= 0.22 and near_water >= 0.55 and slope_mean <= 0.45:
            notes["variant_role"] = "sustenance:fishery"
            return VariantResolution("fishery", (i, j), notes)

        # 2) Farmstead: fertile, fairly flat/open, not too rocky, not high peaks.
        if (
            fert_mean >= 0.65 and flat_mean >= 0.55 and
            slope_mean <= 0.28 and rock_mean <= 0.35 and
            height_here <= 0.75
        ):
            notes["variant_role"] = "sustenance:farmstead"
            return VariantResolution("farmstead", (i, j), notes)

        # 3) Orchard: decent fertility, tree presence, gentle-moderate slopes, somewhat open.
        if (
            tree_mean >= 0.40 and fert_mean >= 0.45 and
            slope_mean <= 0.50 and open_mean >= 0.25
        ):
            notes["variant_role"] = "sustenance:orchard"
            return VariantResolution("orchard", (i, j), notes)

        # 4) Hunting grounds: forested / dense trees, less open, not prime farmland.
        if (
            tree_mean >= 0.50 and
            (forest_biome_like or open_mean <= 0.40) and
            fert_mean <= 0.65
        ):
            notes["variant_role"] = "sustenance:hunting_grounds"
            return VariantResolution("hunting_grounds", (i, j), notes)

        # 5) Pasture: open, rolling, okay fertility, low rock; default grazing land.
        notes["variant_role"] = "sustenance:pasture"
        return VariantResolution("pasture", (i, j), notes)

    # -------------------------------------------------------------------------
    # MATERIALS variants
    # -------------------------------------------------------------------------
    if role == "materials":
        # 4) Quarry outpost: exposed rock dominates.
        if (rock_mean >= 0.35 or rock_mask_pct >= 0.25) and near_water < 0.3:
            notes["variant_role"] = "materials:quarry_outpost"
            return VariantResolution("quarry_outpost", (i, j), notes)
        
        # 1) Lumberyard: strong tree presence, gentle-ish slopes, some openness.
        if tree_mean >= 0.45 and slope_mean <= 0.55 and open_mean >= 0.20:
            notes["variant_role"] = "materials:lumberyard"
            return VariantResolution("lumberyard", (i, j), notes)

        # 2) Clay pit: near water, gentle banks, not dominated by rock.
        if (
            shore_pct >= 0.16 and near_water >= 0.50 and
            slope_mean <= 0.40 and rock_mean <= 0.55
        ):
            notes["variant_role"] = "materials:clay_pit"
            return VariantResolution("clay_pit", (i, j), notes)

        # 3) Mining outpost: high ore OR mountainous and high.
        if (ore_mean >= 0.45) or (mountain_pct >= 0.30 and height_here >= 0.55):
            notes["variant_role"] = "materials:mining_outpost"
            return VariantResolution("mining_outpost", (i, j), notes)

        

        # Default: generic extraction / work site (still uses quarry assets for now).
        notes["variant_role"] = "materials:quarry_outpost_default"
        return VariantResolution("quarry_outpost", (i, j), notes)

    # -------------------------------------------------------------------------
    # SHELTER variants
    # -------------------------------------------------------------------------
    if role == "shelter":
        plateau = 0.5 * flat_mean + 0.5 * (1.0 - slope_mean)

        # 1) Royal residence: big flat/open, fertile, gently sloped, not on extreme peaks/edges.
        # Also rarity-gated so you don't get six of them per map.
        if (
            flat_mean >= 0.75 and open_mean >= 0.65 and
            fert_mean >= 0.65 and slope_mean <= 0.22 and
            0.30 <= height_here <= 0.80 and
            border_pref <= 0.6 and
            _chance(i, j, "royal_residence", 0.25)
        ):
            notes["variant_role"] = "shelter:royal_residence"
            return VariantResolution("royal_residence", (i, j), notes)

        # 2) Church/monastery: either high serene plateau or deep valley sanctuary.
        if (
            (
                height_here >= 0.78 and plateau >= 0.52 and
                near_water <= 0.65
            )
            or (
                valley_here >= 0.75 and
                near_water <= 0.65 and
                slope_mean <= 0.45
            )
        ) and _chance(i, j, "church_monastery", 0.40):
            notes["variant_role"] = "shelter:church_monastery"
            return VariantResolution("church_monastery", (i, j), notes)

        # 3) Mountain town: high altitude, mountain presence, reasonably buildable.
        if height_here >= 0.72 and mountain_pct >= 0.25 and plateau >= 0.45:
            notes["variant_role"] = "shelter:mountain_town"
            return VariantResolution("hill_town", (i, j), notes)

        # 4) River town (shelter flavor): near water, flat, comfortable slopes.
        if near_water >= 0.60 and slope_mean <= 0.32 and flat_mean >= 0.45:
            notes["variant_role"] = "shelter:river_town"
            return VariantResolution("river_town", (i, j), notes)

        # 5) Forest town: forested but with some openness.
        if tree_mean >= 0.45 and open_mean >= 0.25 and slope_mean <= 0.50:
            notes["variant_role"] = "shelter:forest_town"
            return VariantResolution("forest_town", (i, j), notes)

        # 6) Valley/plains town: open, fertile-ish, valley-ish, general case.
        if valley_here >= 0.45 or fert_mean >= 0.50:
            notes["variant_role"] = "shelter:valley_town"
            return VariantResolution("valley_town", (i, j), notes)

        # 7) Hillside homes: moderate slopes, more constrained flatness.
        if slope_mean >= 0.35 and flat_mean <= 0.65:
            notes["variant_role"] = "shelter:hillside_homes"
            return VariantResolution("hillside_homes", (i, j), notes)

        # Fallback: generic residential quarter / town.
        notes["variant_role"] = "shelter:residential_quarters"
        return VariantResolution("residential_quarters", (i, j), notes)

    # -------------------------------------------------------------------------
    # DEFENSE variants
    # -------------------------------------------------------------------------
    if role == "defense":
        plateau = 0.5 * flat_mean + 0.5 * (1.0 - slope_mean)

        if shore_pct >= 0.20 and near_water >= 0.40:
            notes["variant_role"] = "defense:coastal_watchtower"
            return VariantResolution("coastal_watchtower", (i, j), notes)

        # 1) Castle: very strong, prime high plateau.
        if (
            height_here >= 0.86 and plateau >= 0.55 and
            (mountain_pct >= 0.20 or border_pref >= 0.30)
        ):
            notes["variant_role"] = "defense:castle"
            return VariantResolution("castle", (i, j), notes)

        # 2) Fort: high ground, decent plateau, good for a larger defensive structure.
        if (
            height_here >= 0.75 and plateau >= 0.45 and
            (mountain_pct >= 0.15 or border_pref >= 0.25)
        ):
            notes["variant_role"] = "defense:fort"
            return VariantResolution("fort", (i, j), notes)

        # 3) Watchtower: elevated positions that aren't quite plateau-scale.
        if height_here >= 0.58:
            if shore_pct >= 0.20 and near_water >= 0.50:
                notes["variant_role"] = "defense:coastal_watchtower"
                return VariantResolution("coastal_watchtower", (i, j), notes)
            notes["variant_role"] = "defense:watchtower"
            return VariantResolution("watchtower", (i, j), notes)

        # 4) Ground-level defenses: barracks / training grounds.
        if shore_pct >= 0.20 and near_water >= 0.50:
            notes["variant_role"] = "defense:coastal_barracks"
            return VariantResolution("coastal_barracks", (i, j), notes)

        notes["variant_role"] = "defense:barracks"
        return VariantResolution("barracks", (i, j), notes)

    # -------------------------------------------------------------------------
    # TRADE variants
    # -------------------------------------------------------------------------
    if role == "trade":
        # 1) Dockyard / port: strong shoreline, reasonably deep water, flat/open enough.
        if (
            shore_pct >= 0.25 and near_water >= 0.55 and
            slope_mean <= 0.35 and flat_mean >= 0.40
        ):
            if depth_mean >= 0.35:
                notes["variant_role"] = "trade:dockyard"
                return VariantResolution("dockyard", (i, j), notes)
            notes["variant_role"] = "trade:market_port"
            return VariantResolution("market_port", (i, j), notes)

        # 2) River-oriented trade: near water but not necessarily coastal.
        if near_water >= 0.60 and slope_mean <= 0.32:
            if fert_mean >= 0.50:
                notes["variant_role"] = "trade:river_town"
                return VariantResolution("river_town", (i, j), notes)
            notes["variant_role"] = "trade:river_market"
            return VariantResolution("river_market", (i, j), notes)

        # 3) Forest-edge trading camp: trees + some openness.
        if tree_mean >= 0.40 and open_mean >= 0.25 and slope_mean <= 0.45:
            notes["variant_role"] = "trade:trading_camp"
            return VariantResolution("trading_camp", (i, j), notes)

        # 4) Inland bazaar / crossroads: open, relatively flat, often in valleys/plains.
        if flat_mean >= 0.50 and open_mean >= 0.50 and valley_here >= 0.35:
            notes["variant_role"] = "trade:bazaar"
            return VariantResolution("bazaar", (i, j), notes)

        # Fallback: generic inland commercial hub.
        notes["variant_role"] = "trade:bazaar_default"
        return VariantResolution("bazaar", (i, j), notes)

    # -------------------------------------------------------------------------
    # Fallback for unknown roles
    # -------------------------------------------------------------------------
    notes["variant_role"] = f"{role}:fallback_residential"
    return VariantResolution("residential_quarters", (i, j), notes)


# ---- public shim expected by engine ----------------------------------------


def assign_variant(role: str, env, ij: Tuple[int, int]) -> Tuple[str, Dict[str, Any]]:
    """
    Engine-facing helper: returns (variant_name, notes_dict).
    """
    res = resolve(role, env, ij, cfg=None)
    return res.name, res.notes

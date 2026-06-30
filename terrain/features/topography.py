from __future__ import annotations
from typing import Any, Dict
import numpy as np

from ..utils.filters import (
    box_mean_and_var,
    median3x3_reflect,
    ensure_odd,
    box_blur_reflect,
    gaussian_blur_reflect,
)
from ..utils.gridops import remove_small_regions, binary_dilate_4, binary_erode_4
from ..utils.constants import (
    FLATNESS_PCTL,       # percentile used to normalize local variance
    MIN_PROM_REGION,     # min mountain region size (cells)
    MIN_STEEP_REGION,    # min steep region size (cells)
    MOUNTAIN_Z,          # z-score threshold for mountains
    MOUNTAIN_MIN_HEIGHT, # absolute height lower bound (blocks)
    VALLEY_Z,            # z-score threshold for valleys
    VALLEY_MAX_SLOPE_DEG # slope cap (deg) for valleys
)

def build(
    H: np.ndarray,
    cfg: Dict[str, Any],
    *,
    water_mask: np.ndarray | None = None,
) -> Dict[str, Any]:
    """
    Compute slope, flatness, prominence (z), mountain/valley/steep masks, and elev_norm.
    """
    H = np.asarray(H)
    assert H.ndim == 2, "H must be 2D"
    Hf = H.astype(np.float32, copy=False)

    # ---- Tunables ---------------------------------------------------
    steep_cut = float(cfg.get("steep_slope_deg_cutoff", 45.0))
    k_flat_cfg = int(cfg.get("flatness_kernel", 25))
    k_prom_cfg = int(cfg.get("prominence_window", 65))
    k_flat = ensure_odd(max(1, k_flat_cfg))
    k_prom = ensure_odd(max(1, k_prom_cfg))

    valley_min_flatness = float(cfg.get("valley_min_flatness", 0.40))
    valley_min_flatness = float(np.clip(valley_min_flatness, 0.0, 1.0))
    valley_min_region = int(cfg.get("valley_min_region", 320))
    valley_min_region = max(1, valley_min_region)

    # Valley smoothing & morphology knobs
    k_valley_smooth    = ensure_odd(int(cfg.get("valley_smooth_kernel", 9)))
    valley_sigma_raw   = cfg.get("valley_gaussian_sigma", 1.4)  
    valley_sigma       = None if valley_sigma_raw is None else float(valley_sigma_raw)
    valley_passes      = int(cfg.get("valley_blur_passes", 2))
    pre_dilate         = int(cfg.get("valley_pre_mask_dilate", 3))
    edge_tau           = float(cfg.get("valley_edge_stop_tau", 1e9))  
    valley_thresh      = float(cfg.get("valley_threshold", 0.43))
    valley_close_iters = int(cfg.get("valley_close_iters", 4))
    valley_open_iters  = int(cfg.get("valley_open_iters", 0))

    mdil = int(cfg.get("mountain_dilate", 2))
    mero = int(cfg.get("mountain_erode", 1))
    mdil = max(0, mdil)
    mero = max(0, mero)

    # ---------------- Elevation normalization -----------------------
    hmin, hmax = float(Hf.min()), float(Hf.max())
    if hmax <= hmin:
        elev_norm = np.zeros_like(Hf, dtype=np.float32)
    else:
        elev_norm = ((Hf - hmin) / (hmax - hmin)).astype(np.float32)

    # ---------------- Slope -----------------------------------------
    g_row, g_col = np.gradient(Hf)
    slope_deg = np.degrees(np.arctan(np.hypot(g_row, g_col))).astype(np.float32)
    slope_deg = median3x3_reflect(slope_deg)  # denoise gradients
    slope = np.clip(slope_deg / 90.0, 0.0, 1.0).astype(np.float32)

    steep_mask = (slope_deg > steep_cut)
    steep_mask = remove_small_regions(steep_mask, int(MIN_STEEP_REGION))

    # ---------------- Flatness --------------------------------------
    _, local_var = box_mean_and_var(Hf, k_flat)
    vmax = float(np.percentile(local_var, float(FLATNESS_PCTL))) if local_var.size else 0.0
    if vmax <= 0.0:
        flatness = np.ones_like(Hf, np.float32)
    else:
        flatness = 1.0 - np.clip(local_var / vmax, 0.0, 1.0)
    # subtle gamma to separate flats vs non-flats
    flatness = np.power(flatness.astype(np.float32, copy=False), 0.6, dtype=np.float32)

    # ---------------- Relative height & prominence (z) --------------
    meanK, varK = box_mean_and_var(Hf, k_prom)
    rel_height = (Hf - meanK).astype(np.float32, copy=False)
    stdK = np.sqrt(varK).astype(np.float32, copy=False)
    stdK[stdK < 1e-3] = 1e-3  # numerical guard
    rel_height_z = (rel_height / stdK).astype(np.float32, copy=False)

    # ---------------- Mountains -------------------------------------
    mountain_mask = (
        (rel_height_z >= float(MOUNTAIN_Z))
        & (elev_norm > 0.55)
        & (Hf >= float(MOUNTAIN_MIN_HEIGHT))
    )
    if mdil > 0:
        mountain_mask = binary_dilate_4(mountain_mask, mdil)
    if mero > 0:
        mountain_mask = binary_erode_4(mountain_mask, mero)
    mountain_mask = remove_small_regions(mountain_mask, int(MIN_PROM_REGION))

    # ---------------- Valleys (granular smoothing) ------------------
    wm = water_mask.astype(bool, copy=False) if water_mask is not None else np.zeros_like(Hf, dtype=bool)

    # Logical cues (before smoothing)
    base_flat_ok   = (flatness >= valley_min_flatness)
    base_slope_ok  = (slope_deg <= float(VALLEY_MAX_SLOPE_DEG))
    base_not_steep = (~steep_mask)
    z_low          = (rel_height_z <= float(VALLEY_Z))

    # Soft score in [0,1] combining cues
    valley_score = (
        0.5 * z_low.astype(np.float32) +
        0.5 * (base_flat_ok & base_slope_ok & base_not_steep).astype(np.float32)
    )

    # Build a region mask to LIMIT smoothing (prevents cross-ridge bleeding)
    pre_mask = (z_low | (base_flat_ok & base_slope_ok & base_not_steep))
    if pre_dilate > 0:
        pre_mask = binary_dilate_4(pre_mask, pre_dilate)
    R = pre_mask.astype(np.float32)

    # Optional edge-aware stop: reduce smoothing where slope is high
    if edge_tau < 1e8:  
        # slope is 0..1; smaller tau => stronger edge preservation
        edge_w = np.exp(- (slope / max(edge_tau, 1e-6)) ** 2).astype(np.float32)
        valley_score = valley_score * edge_w

    # Masked, normalized blur: blur(score*R) / blur(R)
    passes = max(1, valley_passes)
    for _ in range(passes):
        if valley_sigma is not None:
            num = gaussian_blur_reflect(valley_score * R, sigma=valley_sigma)
            den = gaussian_blur_reflect(R,                sigma=valley_sigma) + 1e-6
        else:
            num = box_blur_reflect(valley_score * R, k_valley_smooth)
            den = box_blur_reflect(R,                k_valley_smooth) + 1e-6
        valley_score = num / den

    # Threshold the smoothed score; exclude water
    valley_mask = (valley_score >= valley_thresh) & (~wm)

    # Morphological cleanup (closing then optional opening)
    if valley_close_iters > 0:
        valley_mask = binary_dilate_4(valley_mask, valley_close_iters)
        valley_mask = binary_erode_4(valley_mask, valley_close_iters)
    if valley_open_iters > 0:
        valley_mask = binary_erode_4(valley_mask, valley_open_iters)
        valley_mask = binary_dilate_4(valley_mask, valley_open_iters)

    # Prune tiny islands
    valley_mask = remove_small_regions(valley_mask, valley_min_region)

    return {
        "layers": {
            "elev_norm": elev_norm.astype(np.float32, copy=False),
            "slope": slope.astype(np.float32, copy=False),
            "steep_mask": steep_mask.astype(bool, copy=False),
            "flatness": flatness.astype(np.float32, copy=False),
            "rel_height_z": rel_height_z.astype(np.float32, copy=False),
            "mountain_mask": mountain_mask.astype(bool, copy=False),
            "valley_mask": valley_mask.astype(bool, copy=False),
        },
        "extras": {
            "rel_height": rel_height.astype(np.float32, copy=False),
        },
        "metadata": {},
    }

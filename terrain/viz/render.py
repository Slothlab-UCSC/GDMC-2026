from __future__ import annotations
import os
import numpy as np
import logging

from ..core.model import TerrainMap

logger = logging.getLogger(__name__)

def _ensure_dir(path: str) -> None:
    """Create the directory for a file or directory path, if needed."""
    # If a file path is passed, use its parent; if a dir path, use it directly.
    target = path if os.path.splitext(path)[1] == "" else os.path.dirname(path)
    if target:
        os.makedirs(target, exist_ok=True)

def write_ppm(path: str, img: np.ndarray) -> None:
    """
    Save an RGB uint8 numpy array as a .ppm file (P6 binary format).
    """
    assert img.ndim == 3 and img.shape[2] == 3, "img must be (H, W, 3)"
    H, W, _ = img.shape
    _ensure_dir(path)
    with open(path, "wb") as f:
        f.write(f"P6\n{W} {H}\n255\n".encode("ascii"))
        f.write(img.astype(np.uint8).tobytes())

def _normalize_to_byte(a: np.ndarray) -> np.ndarray:
    """Normalize numeric array to 0-255 and cast to uint8."""
    af = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32, copy=False)
    a_min, a_max = float(np.min(af)), float(np.max(af))
    if not np.isfinite(a_min) or not np.isfinite(a_max) or a_max <= a_min:
        return np.zeros_like(af, dtype=np.uint8)
    norm = (af - a_min) / (a_max - a_min)
    return (norm * 255.0 + 0.5).astype(np.uint8)

def _mask_to_color(mask: np.ndarray, color: tuple[int, int, int]) -> np.ndarray:
    """Render boolean mask to solid RGB color."""
    m = mask.astype(bool, copy=False)
    H, W = m.shape
    img = np.zeros((H, W, 3), dtype=np.uint8)
    if m.any():
        img[m] = np.array(color, dtype=np.uint8)
    return img

TOPOGRAPHY_COLOR_MAP = {
    "steep_mask": (40, 40, 40),
    "mountain_mask": (190, 190, 255),
    "valley_mask": (250, 220, 190),
    "flatness": (180, 255, 180),
    "rel_height_z": (255, 180, 160),
    "slope": (255, 255, 255),
    "height": (200, 200, 200),
    "elev_norm": (200, 200, 200),
    "prominence_pos": (255, 180, 160),
    "prominence_neg": (160, 180, 255),
}

WATER_COLOR_MAP = {
    "water_mask": (0, 120, 255),
    "shore_mask": (220, 220, 120),
    "water_depth": (0, 60, 200),
    "water_depth_norm": (0, 60, 200),
    "water_dist": (160, 200, 255),
}

VEGETATION_COLOR_MAP = {
    "tree_mask": (50, 150, 50),
    "tree_density": (80, 255, 80),
    "forest_id": (0, 200, 0),
}

ORE_COLOR_MAP = {
    "ore_mask": (200, 180, 60),
    "ore_density": (240, 220, 120),
    "rock_mask": (120, 120, 120),
    "rock_density": (180, 180, 180),
    "ore_count": (200, 200, 200),
}

SOIL_COLOR_MAP = {
    "fertility": (200, 255, 160),
    "moisture": (180, 220, 255),
}

BIOME_COLOR_MAP = {
    "plains": (180, 255, 120),
    "forest": (50, 160, 50),
    "mountain": (160, 160, 200),
    "desert": (240, 220, 100),
    "taiga": (100, 180, 160),
    "snow": (240, 240, 255),
    "jungle": (20, 180, 60),
    "swamp": (90, 110, 70),
    "ocean": (0, 90, 180),
    "river": (0, 140, 220),
    "shore": (235, 220, 160),
}

def render_biome_map_codes(simplified_codes: np.ndarray, palette: list[str], out_path: str) -> None:
    """Render biome_simplified (int codes) to color-coded PPM using names in palette."""
    codes = np.asarray(simplified_codes)
    H, W = codes.shape
    img = np.zeros((H, W, 3), dtype=np.uint8)
    for code, name in enumerate(palette):
        color = BIOME_COLOR_MAP.get(name, (200, 200, 200))
        img[codes == code] = color
    write_ppm(out_path, img)

def render_layer_ppm(tm: TerrainMap, layer: str, out_path: str) -> None:
    """Render a TerrainMap layer to a PPM file with consistent color legend."""
    arr = tm.layers[layer]

    if arr.dtype == np.bool_:
        color = (
            TOPOGRAPHY_COLOR_MAP.get(layer)
            or WATER_COLOR_MAP.get(layer)
            or VEGETATION_COLOR_MAP.get(layer)
            or ORE_COLOR_MAP.get(layer)
            or SOIL_COLOR_MAP.get(layer)
            or (255, 255, 255)
        )
        img = _mask_to_color(arr, color)

    elif np.issubdtype(arr.dtype, np.integer):
        img = np.stack([_normalize_to_byte(arr)] * 3, axis=2)

    elif np.issubdtype(arr.dtype, np.floating):
        a = np.asarray(arr, dtype=np.float32)
        finite = np.isfinite(a)
        if finite.any() and (a.min() >= -1e-6) and (a.max() <= 1.0 + 1e-6):
            v = np.clip(a, 0.0, 1.0)
        else:
            aa = a[finite]
            if aa.size == 0:
                v = np.zeros_like(a, dtype=np.float32)
            else:
                lo, hi = np.percentile(aa, [2.0, 98.0])
                if hi <= lo:
                    v = np.zeros_like(a, dtype=np.float32)
                else:
                    v = (a - lo) / (hi - lo)
                    v = np.clip(v, 0.0, 1.0)
        v = np.power(v, 0.5, dtype=np.float32)
        g = (v * 255.0 + 0.5).astype(np.uint8)
        img = np.stack([g, g, g], axis=2)
    else:
        raise TypeError(f"Unsupported dtype for visualization: {arr.dtype}")

    write_ppm(out_path, img)

# -------------------------------------------------------------
# Quick exports (subset of layers, handy during dev)
# -------------------------------------------------------------
def export_quick_ppms(tm: TerrainMap, out_dir: str) -> None:
    """Writes a bunch of PPMs."""
    _ensure_dir(out_dir)
    layers = [
        "height", "elev_norm", "slope", "flatness",
        "rel_height_z", "prominence_pos", "prominence_neg",
        "steep_mask", "mountain_mask", "valley_mask",
        "water_mask", "shore_mask", "water_depth_norm", "water_dist",
        "tree_density", "ore_density", "rock_density",
        "fertility", "moisture",
    ]
    for layer in layers:
        if layer in tm.layers:
            render_layer_ppm(tm, layer, os.path.join(out_dir, f"{layer}.ppm"))

    # Biomes (optional)
    simp = tm.layers.get("biome_simplified")
    simp_palette = tm.extras.get("biome_simplified_palette")
    if isinstance(simp_palette, list) and isinstance(simp, np.ndarray):
        render_biome_map_codes(simp, simp_palette, os.path.join(out_dir, "biomes.ppm"))

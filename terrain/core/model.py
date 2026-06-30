from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple, List

import numpy as np
from ..utils import gridops

from .schema import REQUIRED_CORE_LAYERS, DTYPE_SCHEMA, CONTINUOUS_01_KEYS


@dataclass
class TerrainMap:
    layers: Dict[str, np.ndarray]
    extras: Dict[str, Any]
    metadata: Dict[str, Any]

    # Ensure metadata/orientation consistency even if someone bypasses the assembler
    def __post_init__(self) -> None:
        if "origin" not in self.metadata or "shape" not in self.metadata:
            raise ValueError("TerrainMap.metadata must include 'origin' and 'shape'.")
        H, W = tuple(self.metadata["shape"])
        for k, v in self.layers.items():
            if v.ndim != 2 or v.shape != (H, W):
                raise ValueError(f"Layer '{k}' has shape {v.shape}, expected {(H, W)}.")

    # --- Basic access ---------------------------------------------------------
    def __getitem__(self, key: str) -> np.ndarray:
        return self.layers[key]

    # World (x,z) → local (row, col) = (i, j), SOUTH-UP
    def _ij(self, x: int, z: int) -> Optional[Tuple[int, int]]:
        xmin = int(self.metadata["origin"][0])
        zmin = int(self.metadata["origin"][1])
        # rows index Z, cols index X
        i = z - zmin  # row
        j = x - xmin  # col
        H, W = self.metadata["shape"]
        if 0 <= i < H and 0 <= j < W:
            return i, j
        return None

    # --- Queries --------------------------------------------------------------
    def sample(self, x: int, z: int, layer: str) -> Any:
        """
        Sample a single value from 'layer' at world (x, z). Returns None if out of bounds.
        """
        pos = self._ij(x, z)
        if pos is None:
            return None
        i, j = pos
        return self.layers[layer][i, j]

    def average(self, x: int, z: int, r: int, layer: str) -> Optional[float]:
        """
        Average values within a circular radius r (in cells) around (x, z).
        Returns None if the circle contains no in-bounds cells.
        """
        pos = self._ij(x, z)
        if pos is None:
            return None
        i0, j0 = pos
        arr = self.layers[layer]
        H, W = arr.shape
        r = max(0, int(r))

        # bounding box in array coords (rows=z, cols=x)
        i_min = max(0, i0 - r)
        i_max = min(H - 1, i0 + r)
        j_min = max(0, j0 - r)
        j_max = min(W - 1, j0 + r)

        ys, xs = np.ogrid[i_min:i_max + 1, j_min:j_max + 1]
        mask = (ys - i0) ** 2 + (xs - j0) ** 2 <= r * r
        vals = arr[i_min:i_max + 1, j_min:j_max + 1][mask]
        if vals.size == 0:
            return None
        return float(vals.mean())

    def nearest_feature(self, x: int, z: int, mask_key: str) -> Optional[Tuple[int, int, float]]:
        """
        Find the nearest True in the boolean mask layer 'mask_key' to world (x, z).
        """
        pos = self._ij(x, z)
        if pos is None:
            return None
        mask = self.layers[mask_key].astype(bool, copy=False)
        if not mask.any():
            return None
        i0, j0 = pos

        result = gridops.nearest_true_bfs(mask, i0, j0)
        if result is None:
            return None

        ni, nj, dist = result
        xmin, zmin = self.metadata["origin"]
        # Convert array (row=z, col=x) back to world (x, z)
        return (int(xmin + nj), int(zmin + ni), float(dist))

    def distance_to_feature(self, x: int, z: int, mask_key: str) -> Optional[float]:
        nf = self.nearest_feature(x, z, mask_key)
        return nf[2] if nf else None

    def count_features_in_radius(self, x: int, z: int, r: int, mask_key: str) -> int:
        """
        Count True cells in boolean mask 'mask_key' within circular radius r around (x, z).
        Out-of-bounds cells are ignored.
        """
        pos = self._ij(x, z)
        if pos is None:
            return 0
        i0, j0 = pos
        mask = self.layers[mask_key].astype(bool, copy=False)
        H, W = mask.shape
        r = max(0, int(r))

        i_min = max(0, i0 - r)
        i_max = min(H - 1, i0 + r)
        j_min = max(0, j0 - r)
        j_max = min(W - 1, j0 + r)

        ys, xs = np.ogrid[i_min:i_max + 1, j_min:j_max + 1]
        circ = (ys - i0) ** 2 + (xs - j0) ** 2 <= r * r
        return int(mask[i_min:i_max + 1, j_min:j_max + 1][circ].sum())

    # --- Persistence convenience (delegates to io_npz) ------------------------
    def save(self, path: str) -> None:
        """Write this TerrainMap to disk (NPZ + JSON)."""
        from .io_npz import save_npz  # local import to avoid cycles
        save_npz(self, path)

    @staticmethod
    def load(path: str) -> "TerrainMap":
        """Load a TerrainMap from disk (NPZ + JSON)."""
        from .io_npz import load_npz
        return load_npz(path)


# ---- Assembly & Validation ---------------------------------------------------
def assemble_terrain_map(
    *,
    layers: Dict[str, np.ndarray],
    extras: Optional[Dict[str, Any]] = None,
    origin: Tuple[int, int] = (0, 0),
    params: Optional[Dict[str, Any]] = None,
    biome_palette: Optional[List[str]] = None,
) -> TerrainMap:
    extras = extras or {}
    _validate_shapes_and_origin(layers, origin)
    _coerce_and_validate_dtypes(layers)
    _validate_required_layers(layers)
    _validate_continuous_bounds(layers)

    layer_minmax: Dict[str, Tuple[float, float]] = {}
    for k, v in layers.items():
        if v.dtype == np.bool_:
            layer_minmax[k] = (0.0, 1.0)
        else:
            vmin = float(np.nanmin(v))
            vmax = float(np.nanmax(v))
            layer_minmax[k] = (vmin, vmax)

    H, W = _shape_of_any(layers)
    md: Dict[str, Any] = {
        "origin": (int(origin[0]), int(origin[1])),
        "shape": (H, W),
        "layer_minmax": layer_minmax,
        "params": params or {},
    }
    if biome_palette is not None:
        md["biome_palette"] = list(biome_palette)

    return TerrainMap(layers=layers, extras=extras, metadata=md)


# ---- Helpers -----------------------------------------------------------------
def _shape_of_any(layers: Dict[str, np.ndarray]) -> Tuple[int, int]:
    for v in layers.values():
        if v.ndim != 2:
            raise ValueError("All layers must be 2D arrays (H, W).")
        return int(v.shape[0]), int(v.shape[1])
    raise ValueError("No layers provided")

def _validate_shapes_and_origin(layers: Dict[str, np.ndarray], origin: Tuple[int, int]) -> None:
    shapes = {k: v.shape for k, v in layers.items()}
    if len(set(shapes.values())) != 1:
        raise ValueError(f"All layers must share the same shape. Got: {shapes}")
    if not (isinstance(origin, tuple) and len(origin) == 2):
        raise ValueError("origin must be a 2-tuple (xmin, zmin)")

def _coerce_and_validate_dtypes(layers: Dict[str, np.ndarray]) -> None:
    for k, v in list(layers.items()):
        if k in DTYPE_SCHEMA:
            target = np.dtype(DTYPE_SCHEMA[k])
            if v.dtype != target:
                if np.issubdtype(target, np.floating):
                    layers[k] = v.astype(target, copy=False)
                elif target == np.bool_:
                    layers[k] = v.astype(bool, copy=False)
                else:
                    layers[k] = v.astype(target, copy=False)

def _validate_required_layers(layers: Dict[str, np.ndarray]) -> None:
    missing = [k for k in REQUIRED_CORE_LAYERS if k not in layers]
    if missing:
        raise ValueError(f"Missing required core layers: {missing}")

def _validate_continuous_bounds(layers: Dict[str, np.ndarray]) -> None:
    for k in CONTINUOUS_01_KEYS:
        if k in layers:
            a = layers[k].astype(np.float32, copy=False)
            if not np.isfinite(a).all():
                raise ValueError(f"Layer {k} contains NaN/Inf")
            mn, mx = float(a.min()), float(a.max())
            if mn < -1e-5 or mx > 1 + 1e-5:
                raise ValueError(f"Layer {k} expected in [0,1], got min={mn}, max={mx}")

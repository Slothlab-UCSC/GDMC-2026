from __future__ import annotations
import json
import pathlib
from typing import Any, Dict, Tuple

import numpy as np

from .model import TerrainMap


FORMAT_VERSION = 2  


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, (np.generic,)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, set):
        return list(obj)
    if isinstance(obj, (bytes, bytearray)):
        return obj.decode("utf-8", errors="ignore")
    return obj


def save_npz(tm: TerrainMap, path: str | pathlib.Path) -> None:
    path = pathlib.Path(path)
    pack: Dict[str, Any] = {}

    # layers
    for k, v in tm.layers.items():
        pack[f"L:{k}"] = v

    # extras (numpy only); anything else goes to JSON sidecar
    extras_np = {k: v for k, v in tm.extras.items() if isinstance(v, np.ndarray)}
    for k, v in extras_np.items():
        pack[f"E:{k}"] = v

    # ensure parent exists for both npz and json
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **pack)

    # metadata + non-numpy extras into JSON (force v2, strip legacy flags)
    clean_md = dict(tm.metadata)
    clean_md["format_version"] = FORMAT_VERSION
    clean_md.pop("north_up", None)
    clean_md.pop("z_limits", None)

    meta_blob = {
        "metadata": clean_md,
        "extras_json": {k: v for k, v in tm.extras.items() if not isinstance(v, np.ndarray)},
    }
    json_path = path.with_suffix(".json")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_json_safe(meta_blob), indent=2), encoding="utf-8")


def _normalize_meta_shape(md: Dict[str, Any], layers: Dict[str, np.ndarray]) -> Tuple[int, int]:
    shape = md.get("shape")
    if shape is None:
        # infer from first layer if missing
        for v in layers.values():
            if v.ndim != 2:
                raise ValueError("All layers must be 2D arrays (H, W).")
            md["shape"] = (int(v.shape[0]), int(v.shape[1]))
            return md["shape"]
        raise ValueError("Cannot infer shape: no layers present.")
    # normalize to tuple[int, int]
    h, w = int(shape[0]), int(shape[1])
    md["shape"] = (h, w)
    return md["shape"]


def _normalize_meta_origin(md: Dict[str, Any]) -> Tuple[int, int]:
    origin = md.get("origin")
    if origin is None:
        # Fall back to (0,0) if not present; caller may override later.
        md["origin"] = (0, 0)
        return (0, 0)
    ox, oz = int(origin[0]), int(origin[1])
    md["origin"] = (ox, oz)
    return md["origin"]


def _flip_for_legacy_v1(
    layers: Dict[str, np.ndarray],
    extras_np: Dict[str, np.ndarray],
    shape: Tuple[int, int],
) -> None:
    H, W = shape

    for k, v in list(layers.items()):
        if v.ndim == 2 and v.shape == (H, W):
            layers[k] = np.flipud(v)

    for k, v in list(extras_np.items()):
        if v.ndim >= 2 and int(v.shape[0]) == H and int(v.shape[1]) == W:
            extras_np[k] = v[::-1, ...]  # flip along rows


def load_npz(path: str | pathlib.Path) -> TerrainMap:
    path = pathlib.Path(path)
    with np.load(path, allow_pickle=False) as npz:
        layers: Dict[str, np.ndarray] = {}
        extras_np: Dict[str, np.ndarray] = {}
        for key in npz.files:
            if key.startswith("L:"):
                layers[key[2:]] = npz[key]
            elif key.startswith("E:"):
                extras_np[key[2:]] = npz[key]

    meta_path = path.with_suffix(".json")
    meta_blob = {"metadata": {}, "extras_json": {}}
    if meta_path.exists():
        meta_blob = json.loads(meta_path.read_text(encoding="utf-8"))

    md: Dict[str, Any] = dict(meta_blob.get("metadata", {}))

    # Normalize and validate metadata (origin/shape)
    _normalize_meta_origin(md)
    shape = _normalize_meta_shape(md, layers)

    # Decide whether migration is needed
    fmt = int(md.get("format_version", 1))
    legacy_north = bool(md.get("north_up", False))
    needs_flip = (fmt < 2) or legacy_north

    if needs_flip:
        # Flip core layers and numpy extras once to convert north-up → south-up
        _flip_for_legacy_v1(layers, extras_np, shape)
        # Update metadata: mark as v2 and strip legacy flags
        md["format_version"] = FORMAT_VERSION
        md.pop("north_up", None)
        md.pop("z_limits", None)

    # Validate all layer shapes against metadata.shape
    for k, v in layers.items():
        if v.ndim != 2:
            raise ValueError(f"Layer '{k}' is not 2D: shape={v.shape}")
        if (int(v.shape[0]), int(v.shape[1])) != tuple(shape):
            raise ValueError(
                f"Layer '{k}' shape {v.shape} does not match metadata.shape {shape}"
            )

    # Merge numpy and json extras (numpy arrays may have been flipped above)
    extras = {**extras_np, **meta_blob.get("extras_json", {})}

    return TerrainMap(layers=layers, extras=extras, metadata=md)

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from amulet.api.level import BaseLevel
from amulet.api.data_types import Dimension

from terrain.core.model import TerrainMap
from planner.core.model import Plan


@dataclass
class Parcel:
    region_index: int
    site_index: int
    bbox: Tuple[int, int, int, int]
    y: int
    usage: str = "house" 

@dataclass
class BuildRegion:
    site_index: int
    role: str
    center_xz: Tuple[int, int]
    bbox: Tuple[int, int, int, int]  

    parcels: List[Parcel] = field(default_factory=list)
    road_cells: List[Tuple[int, int]] = field(default_factory=list)  

@dataclass
class RoadSegment:
    cells: List[Tuple[int, int]]       
    kind: str = "local"

@dataclass
class GenerationContext:
    world: BaseLevel
    dimension: Dimension
    terrain: TerrainMap
    plan: Plan
    gv: Tuple[Any, Any]
    cfg: Dict[str, Any]

    _xmin: int = field(init=False, repr=False)
    _zmin: int = field(init=False, repr=False)
    _H: int = field(init=False, repr=False)
    _W: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        md = getattr(self.terrain, "metadata", {}) or {}
        origin = md.get("origin")
        shape = md.get("shape")
        if origin is None or shape is None:
            raise ValueError("GenerationContext.terrain.metadata must include 'origin' and 'shape'.")
        self._xmin, self._zmin = int(origin[0]), int(origin[1])
        self._H, self._W = int(shape[0]), int(shape[1])

    def origin(self) -> Tuple[int, int]:
        return self._xmin, self._zmin

    def shape(self) -> Tuple[int, int]:
        return self._H, self._W

    def in_bounds(self, x: int, z: int) -> bool:
        xmin, zmin = self.origin()
        H, W = self.shape()
        return (xmin <= x < xmin + W) and (zmin <= z < zmin + H)

    def height_at(self, x: int, z: int) -> int | None:
        v = self.terrain.sample(int(x), int(z), "height")
        if v is None:
            return None
        return int(v) + 1

    def is_water(self, x: int, z: int) -> bool:
        v = self.terrain.sample(int(x), int(z), "water_mask")
        return bool(v) if v is not None else False

    def slope_at(self, x: int, z: int) -> float:
        v = self.terrain.sample(int(x), int(z), "slope")
        if v is None:
            return 0.0
        try:
            return float(v)
        except Exception:
            return 0.0

    def is_steep(self, x: int, z: int) -> bool:
        v = self.terrain.sample(int(x), int(z), "steep_mask")
        if v is not None:
            return bool(v)
        return self.slope_at(x, z) >= 0.6

    def steep_at(self, x: int, z: int) -> bool:
        return self.is_steep(x, z)

__all__ = [
    "Parcel",
    "BuildRegion",
    "RoadSegment",
    "GenerationContext",
]

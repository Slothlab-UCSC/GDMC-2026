from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple, List
import numpy as np

@dataclass
class Environment:
    terrain: Any                    
    xmin: int
    zmin: int
    H: int
    W: int

    signals: Optional[Any] = None      
    cfg: Optional[Dict[str, Any]] = None 
    hub_ij: Optional[Tuple[int, int]] = None

    _boundary_penalty: Optional[np.ndarray] = field(default=None, repr=False)

    @property
    def H_W(self) -> Tuple[int, int]:
        return int(self.H), int(self.W)

    @property
    def layers(self) -> Dict[str, np.ndarray]:
        if hasattr(self.terrain, "layers") and isinstance(self.terrain.layers, dict):
            return self.terrain.layers
        if isinstance(self.terrain, dict):
            L = self.terrain.get("layers", None)
            return L if isinstance(L, dict) else self.terrain
        raise TypeError("Environment.terrain must be dict-like or expose a .layers dict.")

    def xz_to_ij(self, x: int, z: int) -> Tuple[int, int]:
        """World (x,z) -> raster (i,j)."""
        return int(z - self.zmin), int(x - self.xmin)

    def ij_to_xz(self, i: int, j: int) -> Tuple[int, int]:
        """Raster (i,j) -> world (x,z)."""
        return int(self.xmin + j), int(self.zmin + i)

    def set_hub(self, ij: Tuple[int, int]) -> None:
        self.hub_ij = (int(ij[0]), int(ij[1]))

    def hub_prox_l1(self) -> np.ndarray:
        H, W = self.H, self.W
        if self.hub_ij is None:
            return np.zeros((H, W), np.float32)

        (hi, hj) = self.hub_ij
        ii = np.arange(H, dtype=np.int32)[:, None]
        jj = np.arange(W, dtype=np.int32)[None, :]
        d = np.abs(ii - hi) + np.abs(jj - hj)
        dmax = float((H - 1) + (W - 1))
        prox = 1.0 - (d.astype(np.float32) / (dmax + 1e-6))
        return np.clip(prox, 0.0, 1.0)

    @staticmethod
    def dist_l1(a_xz: Tuple[int, int], b_xz: Tuple[int, int]) -> int:
        """Manhattan distance in world (x,z)."""
        (ax, az), (bx, bz) = a_xz, b_xz
        return abs(int(ax) - int(bx)) + abs(int(az) - int(bz))

    @staticmethod
    def dist_l2(a_xz: Tuple[int, int], b_xz: Tuple[int, int]) -> float:
        """Euclidean distance in world (x,z)."""
        (ax, az), (bx, bz) = a_xz, b_xz
        dx, dz = float(ax) - float(bx), float(az) - float(bz)
        return float(np.hypot(dx, dz))

    def nearest_anchor_distance(
        self,
        anchors_xz: List[Tuple[int, int]],
        idx: int,
        metric: str = "l1",
        return_index: bool = False,
    ) -> float | Tuple[float, int] | None:
        n = len(anchors_xz)
        if n < 2 or not (0 <= idx < n):
            return None

        src = anchors_xz[idx]
        best_d: float | None = None
        best_j: int = -1

        for j, other in enumerate(anchors_xz):
            if j == idx:
                continue
            if metric == "l2":
                d = self.dist_l2(src, other)
            else:
                d = float(self.dist_l1(src, other))
            if best_d is None or d < best_d:
                best_d, best_j = d, j

        if best_d is None:
            return None
        return (best_d, best_j) if return_index else best_d

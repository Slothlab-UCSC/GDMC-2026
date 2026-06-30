from __future__ import annotations
import logging
import numpy as np
from typing import Iterable, Dict, Tuple, Optional

from ..signals.kernels import gaussian1d

log = logging.getLogger(__name__)

class FieldBank:
    def __init__(self, H: int, W: int,
                 roles: Iterable[str] = ("sustenance","materials","shelter","defense","trade")):
        self.roles = tuple(roles)
        self._H, self._W = int(H), int(W)
        self.bank: Dict[str, np.ndarray] = {r: np.zeros((H, W), dtype=np.float32) for r in self.roles}

    @property
    def H_W(self) -> Tuple[int, int]:
        return self._H, self._W

    def field(self, role: str) -> np.ndarray:
        return self.bank[role]

    def for_role(self, role: str) -> Optional[np.ndarray]:
        return self.bank.get(role, None)

    def stamp(self, role: str, ij: Tuple[int, int], *, radius: int, strength: float = 1.0) -> None:
        i, j = int(ij[0]), int(ij[1])
        self.add_site(role, i, j, score=1.0, radius=int(radius), gain=float(strength))

    def add_site(self, role: str, i: int, j: int, *, score: float, radius: int, gain: float = 1.0) -> None:
        H, W = self._H, self._W
        if role not in self.bank:
            log.warning("add_site ignored unknown role: %s", role)
            return
        if not (0 <= i < H and 0 <= j < W):
            log.warning("add_site ignored OOB: role=%s ij=(%d,%d) shape=(%d,%d)", role, i, j, H, W)
            return

        r = max(0, int(radius))
        if r == 0:
            return
        k = gaussian1d(r) 
        s = float(gain) * float(score)

        i0 = max(0, i - r); i1 = min(H, i + r + 1)
        j0 = max(0, j - r); j1 = min(W, j + r + 1)

        patch = self.bank[role][i0:i1, j0:j1]
        ph, pw = patch.shape
        ci, cj = i - i0, j - j0
        kr_start = r - ci
        kc_start = r - cj
        kr = k[kr_start: kr_start + ph]
        kc = k[kc_start: kc_start + pw]

        if log.isEnabledFor(logging.DEBUG):
            log.debug(
                "add_site: role=%s ij=(%d,%d) r=%d patch=(%d,%d) ci=%d cj=%d kr[%d:%d] kc[%d:%d]",
                role, i, j, r, ph, pw, ci, cj, kr_start, kr_start+ph, kc_start, kc_start+pw
            )

        patch += s * (kr[:, None] * kc[None, :])

    def combined(self) -> np.ndarray:
        out = np.zeros((self._H, self._W), dtype=np.float32)
        for r in self.roles:
            out += self.bank[r]
        return out

from __future__ import annotations
import numpy as np

ROLES = ("sustenance","materials","shelter","defense","trade")

class Needs:
    def __init__(self, *, seed: int, pressure: float = 0.8, satiation: float = 0.7):
        self.rng = np.random.default_rng(int(seed))
        self.satiation = float(satiation)
        base = np.array([0.8, 0.6, 1.0, 0.5, 0.6], dtype=np.float32)
        self.vec = base * float(pressure)

        self._cross = {
            "sustenance": {"shelter": +0.10},
            "materials":  {"trade": +0.10, "shelter": +0.05},
            "shelter":    {"sustenance": +0.12, "materials": +0.08},
            "defense":    {"trade": +0.08},
            "trade":      {"defense": +0.06, "shelter": +0.05},
        }

    def as_vec(self) -> np.ndarray:
        return self.vec

    def choose_next(self) -> str:
        g = self.rng.gumbel(size=self.vec.shape) * 1e-3
        idx = int(np.argmax(self.vec + g))
        return ROLES[idx]

    def on_place(self, role: str) -> None:
        gain = 1.0  
        sat = float(self.satiation)
        r_idx = ROLES.index(role)
        self.vec[r_idx] = max(0.0, self.vec[r_idx] * (1.0 - sat * gain))
        for k, dv in self._cross.get(role, {}).items():
            i = ROLES.index(k)
            self.vec[i] = float(np.clip(self.vec[i] + float(dv) * gain, 0.0, 2.0))

    def bump(self, role: str, delta: float, *, cap: float = 2.0, minv: float = 0.0) -> None:
        try:
            i = ROLES.index(role)
        except ValueError:
            return
        v = float(self.vec[i]) + float(delta)
        self.vec[i] = float(np.clip(v, minv, cap))

    def at_equilibrium(self, eps: float) -> bool:
        return bool(np.all(self.vec < float(eps)))

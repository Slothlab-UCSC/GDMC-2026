from __future__ import annotations
import numpy as np

def _midband(h01: np.ndarray, mu: float = 0.5, sigma: float = 0.18) -> np.ndarray:
    h = np.clip(h01.astype(np.float32, copy=False), 0.0, 1.0)
    z = (h - float(mu)) / max(float(sigma), 1e-6)
    return np.exp(-0.5 * (z * z)).astype(np.float32)

def score_hub(env, cfg, signals=None) -> np.ndarray:
    s = signals if signals is not None else getattr(env, "signals", None)
    assert s is not None, "Signals must be built before scoring hub."

    w = cfg.get("HUB_WEIGHTS", {})
    w_open   = float(w.get("open",   0.25))
    w_flat   = float(w.get("flat",   0.25))
    w_valley = float(w.get("valley", 0.20))
    w_fert   = float(w.get("fert",   0.15))
    w_water  = float(w.get("water",  0.13))
    w_hgt    = float(w.get("height", 0.02))

    tau_open = float(cfg.get("TAU_OPEN", 0.55))

    eligible = (~s.steep_mask) & (s.open_zone >= tau_open)
    hazard = getattr(s, "hazard_mask", None)
    if isinstance(hazard, np.ndarray):
        eligible &= (~hazard)

    mid = _midband(s.height_pct, 0.5, 0.18)
    hub = (w_open   * s.open_zone
         + w_flat   * s.flatness
         + w_valley * s.valley_bonus
         + w_fert   * s.fertility_smooth
         + w_water  * s.water_ring_pref
         + w_hgt    * mid)

    return hub.astype(np.float32) * eligible.astype(np.float32)

def pick_hub(env, cfg, signals=None) -> tuple[int, int]:
    base = score_hub(env, cfg, signals=signals)
    rng = np.random.default_rng(int(cfg.get("SEED", 12345)) + 101)
    eps = rng.uniform(0.0, 1e-6, size=base.shape).astype(np.float32)

    scores = base + eps
    if float(scores.max()) <= 0.0:
        tau0 = float(cfg.get("TAU_OPEN", 0.55))
        tau_try = max(0.0, tau0 - 0.02)
        if tau_try != tau0:
            cfg_relax = dict(cfg)
            cfg_relax["TAU_OPEN"] = tau_try
            scores = score_hub(env, cfg_relax, signals=signals) + eps

        if float(scores.max()) <= 0.0:
            for tau in (0.50, 0.45, 0.40):
                cfg_relax = dict(cfg)
                cfg_relax["TAU_OPEN"] = tau
                scores = score_hub(env, cfg_relax, signals=signals) + eps
                if float(scores.max()) > 0.0:
                    break

    i, j = np.unravel_index(int(np.argmax(scores)), scores.shape)
    if hasattr(env, "set_hub") and callable(env.set_hub):
        env.set_hub((int(i), int(j)))
    return int(i), int(j)

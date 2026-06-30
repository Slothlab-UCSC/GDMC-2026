#/planner/utils/rng.py
from __future__ import annotations
from typing import Optional, Dict, Iterable
import numpy as np

def make_rng(seed: Optional[int] = None, stream: Optional[str] = None) -> np.random.Generator:
    if seed is None:
        return np.random.default_rng()
    s = int(seed)
    if stream:
        for ch in stream.encode("utf-8"):
            s ^= ch
            s *= 0x01000193
            s &= 0xFFFFFFFF
    return np.random.default_rng(s)

def make_stream_rngs(seed: Optional[int], streams: Iterable[str]) -> Dict[str, np.random.Generator]:
    return {name: make_rng(seed, stream=name) for name in streams}

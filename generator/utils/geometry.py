# generator/utils/geometry.py
from __future__ import annotations
from typing import List


def lateral_offsets(width: int) -> List[int]:
    width = max(1, int(width))
    if width == 1:
        return [0]
    radius = width // 2
    if width % 2 == 1:
        # Odd width: symmetric around the center.
        return list(range(-radius, radius + 1))
    # Even width: keep the center cell and extend to the +side.
    return list(range(-(radius - 1), radius + 1))

from __future__ import annotations

from typing import Dict, Iterable, List

from ..utils.constants import REGION_RADIUS_DEFAULTS, DEFAULT_ROLES_WITH_REGIONS


def roles_with_regions(cfg: Dict[str, object]) -> List[str]:
    val = cfg.get("roles_with_regions", None)
    if isinstance(val, (list, tuple)):
        roles = [str(r).strip() for r in val if str(r).strip()]
    elif isinstance(val, str):
        roles = [r.strip() for r in val.split(",") if r.strip()]
    else:
        roles = list(DEFAULT_ROLES_WITH_REGIONS)
    return roles


def region_radius_for_role(role: str, cfg: Dict[str, object]) -> int:
    key = f"region_radius_{role}"
    if key in cfg:
        try:
            return int(cfg[key])
        except Exception:
            pass
    base = REGION_RADIUS_DEFAULTS.get(role, 18)
    return int(cfg.get("region_radius_default", base))

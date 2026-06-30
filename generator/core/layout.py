from __future__ import annotations

from typing import Dict, List
import logging

from ..features.profiles import roles_with_regions, region_radius_for_role
from ..utils.constants import REGION_RADIUS_DEFAULTS
from .model import BuildRegion, GenerationContext

logger = logging.getLogger(__name__)


def make_build_regions(ctx: GenerationContext) -> List[BuildRegion]:
    (xmin, zmin) = ctx.origin()
    H, W = ctx.shape()
    xmax = xmin + W - 1
    zmax = zmin + H - 1

    allowed_roles = set(roles_with_regions(ctx.cfg))
    logger.info(
        "[layout] origin=(%d,%d) shape=(H=%d,W=%d) allowed_roles=%s",
        xmin, zmin, H, W, sorted(allowed_roles)
    )

    regions: List[BuildRegion] = []
    for site in ctx.plan.sites:
        if site.role not in allowed_roles:
            logger.debug(
                "[layout] Skipping site idx=%d role=%s (not in allowed_roles).",
                site.idx, site.role,
            )
            continue

        radius = region_radius_for_role(site.role, ctx.cfg)
        sx, sz = site.xz

        bx_min = max(xmin, sx - radius)
        bx_max = min(xmax, sx + radius)
        bz_min = max(zmin, sz - radius)
        bz_max = min(zmax, sz + radius)

        if bx_min >= bx_max or bz_min >= bz_max:
            logger.info(
                "[layout] Skipping site idx=%d role=%s at xz=%s: degenerate bbox=%s",
                site.idx, site.role, site.xz, (bx_min, bz_min, bx_max, bz_max),
            )
            continue

        region = BuildRegion(
            site_index=site.idx,
            role=site.role,
            center_xz=(sx, sz),
            bbox=(bx_min, bz_min, bx_max, bz_max),
        )
        regions.append(region)

        logger.info(
            "[layout] Region for site idx=%d role=%s center=%s radius=%d bbox=%s",
            site.idx, site.role, site.xz, radius, region.bbox,
        )

    logger.info("[layout] Total build regions created: %d", len(regions))
    return regions

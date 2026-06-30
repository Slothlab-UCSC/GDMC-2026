from __future__ import annotations

import logging
import random
from collections import Counter
from typing import Dict, List, Tuple

from amulet.api.selection.group import SelectionGroup
from amulet.api.selection.box import SelectionBox


import numpy as np

from .model import GenerationContext, Parcel
from ..features.palette import (
    BuildingType,
    building_palette_for_role,
    building_palette_for_role_and_placement,
    total_weight,
)
from ..utils.constants import FOUNDATION_FILL_BLOCK
from ..utils.world_edit import set_block

logger = logging.getLogger(__name__)


def _pick_weighted(types: List[BuildingType]) -> BuildingType | None:
    if not types:
        return None
    w_total = total_weight(types)
    if w_total <= 0:
        return None

    r = random.randint(1, w_total)
    acc = 0
    choice: BuildingType | None = None
    for b in types:
        w = max(0, int(b.weight))
        if w == 0:
            continue
        acc += w
        if r <= acc:
            choice = b
            break
    return choice


def _pick_building_type(role: str) -> BuildingType | None:
    palette = building_palette_for_role(role)
    return _pick_weighted(palette)


def _patch_stats(
    ctx: GenerationContext,
    px1: int,
    pz1: int,
    fx: int,
    fz: int,
) -> Tuple[bool, int, int, int, int] | None:
    heights: List[int] = []
    steep_cnt = 0
    water_cnt = 0
    n = 0

    for x in range(px1, px1 + fx):
        for z in range(pz1, pz1 + fz):
            h = ctx.height_at(x, z)
            if h is None:
                return None
            heights.append(int(h))
            n += 1
            if ctx.is_steep(x, z):
                steep_cnt += 1
            if ctx.is_water(x, z):
                water_cnt += 1

    if not heights or n == 0:
        return None

    min_h = min(heights)
    max_h = max(heights)
    ok = (
        (max_h - min_h) <= 6
        and steep_cnt <= n // 3
        and water_cnt <= (n * 2) // 3
    )
    return ok, min_h, max_h, steep_cnt, n


def _choose_provider_patch_center(
    ctx: GenerationContext,
    plan,
    site_index: int,
    sx: int,
    sz: int,
    fx: int,
    fz: int,
) -> Tuple[int, int, int] | None:
    dx_dir, dz_dir = 1, 0
    edges = list(getattr(plan, "edges", []))
    sites = list(getattr(plan, "sites", []))

    for (u, v, _kind) in edges:
        if u == site_index or v == site_index:
            other = v if u == site_index else u
            if 0 <= other < len(sites):
                try:
                    ox, oz = sites[other].xz
                    ox, oz = int(ox), int(oz)
                except Exception:
                    continue
                dx = ox - sx
                dz = oz - sz
                if dx == 0 and dz == 0:
                    continue
                dx_dir, dz_dir = dx, dz
                break


    if abs(dx_dir) >= abs(dz_dir):
        step_dx = 1 if dx_dir >= 0 else -1
        step_dz = 0
    else:
        step_dx = 0
        step_dz = 1 if dz_dir >= 0 else -1

    side_dx, side_dz = -step_dz, step_dx
    if side_dx == 0 and side_dz == 0:
        side_dx, side_dz = 1, 0

    half_fx = fx // 2
    half_fz = fz // 2
    min_side = max(half_fx, half_fz) + 1

    candidate_centres: List[Tuple[int, int]] = []

    candidate_centres.append((sx + side_dx * min_side, sz + side_dz * min_side))
    candidate_centres.append((sx - side_dx * min_side, sz - side_dz * min_side))
    candidate_centres.append((sx + step_dx * min_side, sz + step_dz * min_side))
    candidate_centres.append((sx - step_dx * min_side, sz - step_dz * min_side))

    best_choice: Tuple[int, int, int] | None = None  

    def covers_site(px1: int, pz1: int) -> bool:
        return (px1 <= sx < px1 + fx) and (pz1 <= sz < pz1 + fz)

    for (cx, cz) in candidate_centres:
        px1 = cx - half_fx
        pz1 = cz - half_fz
        if covers_site(px1, pz1):
            continue

        stats = _patch_stats(ctx, px1, pz1, fx, fz)
        if stats is None:
            continue
        ok, min_h, max_h, _steep, _n = stats
        if not ok:
            continue

        sample_heights: List[int] = []
        for x in range(px1, px1 + fx):
            for z in range(pz1, pz1 + fz):
                h = ctx.height_at(x, z)
                if h is not None:
                    sample_heights.append(int(h))
        if not sample_heights:
            continue
        base_y = int(np.median(sample_heights)) + 1

        flatness = max_h - min_h
        if best_choice is None or flatness < best_choice[2]:
            best_choice = (cx, cz, flatness)
            best_base_y = base_y

    if best_choice is None:
        return None
    cx, cz, _ = best_choice
    return cx, cz, best_base_y


def place_structures(ctx: GenerationContext, parcels: List[Parcel]) -> Dict[str, int]:
    if not parcels and not getattr(ctx.plan, "sites", None):
        logger.debug(
            "[buildings] place_structures called with 0 parcels and no sites; nothing to do."
        )
        return {}

    try:
        from GrammarBox import BoundingBox  
        from MCSplitGrammar import start_symbol  
    except Exception as e: 
        logger.warning(
            "Could not import GrammarBox/MCSplitGrammar; skipping structures: %s",
            e,
        )
        return {}

    world = ctx.world
    dim = ctx.dimension
    gv = ctx.gv

    counts: Counter[str] = Counter()
    parcels_by_site: Dict[int, List[Parcel]] = {}
    for parcel in parcels:
        parcels_by_site.setdefault(parcel.site_index, []).append(parcel)

    logger.info(
        "[buildings] Starting placement: %d parcels across %d site(s) with parcels",
        len(parcels),
        len(parcels_by_site),
    )

    def _backfill_under_footprint(
        bx1: int,
        bz1: int,
        width: int,
        depth: int,
        base_y: int,
    ) -> None:
        for x in range(bx1, bx1 + width):
            for z in range(bz1, bz1 + depth):
                ground = ctx.height_at(x, z)
                if ground is None:
                    continue
                ground_y = int(ground)
                if ground_y >= base_y:
                    continue
                for y in range(ground_y + 1, base_y):
                    set_block(world, gv, dim, x, y, z, FOUNDATION_FILL_BLOCK)

    def build_in_parcel(parcel: Parcel, btype: BuildingType) -> None:
        if btype is None or btype.module is None:
            logger.debug(
                "[buildings] Skipping parcel %s because BuildingType %s has no module",
                parcel,
                getattr(btype, "name", "<none>"),
            )
            return

        func_name = btype.function_name or ""
        op = getattr(btype.module, func_name, None)
        if op is None:
            logger.warning(
                "Building module %s has no '%s'; skipping",
                getattr(btype.module, "__name__", btype.name),
                func_name,
            )
            return

        x1, z1, x2, z2 = parcel.bbox
        parcel_w = max(1, int(x2 - x1))
        parcel_d = max(1, int(z2 - z1))
        base_y = max(0, int(parcel.y) + btype.y_offset)

        if btype.min_footprint is not None and btype.max_footprint is not None:
            min_fx, min_fz = btype.min_footprint
            max_fx, max_fz = btype.max_footprint
            side_x = min(max_fx, max(min_fx, parcel_w))
            side_z = min(max_fz, max(min_fz, parcel_d))
        else:
            side_x = parcel_w
            side_z = parcel_d

        cx = (x1 + x2) // 2
        cz = (z1 + z2) // 2
        bx1 = cx - side_x // 2
        bz1 = cz - side_z // 2
        bx2 = bx1 + side_x
        bz2 = bz1 + side_z

        if bx1 < x1:
            bx1 = x1
            bx2 = bx1 + side_x
        if bz1 < z1:
            bz1 = z1
            bz2 = bz1 + side_z
        if bx2 > x2:
            bx2 = x2
            bx1 = bx2 - side_x
        if bz2 > z2:
            bz2 = z2
            bz1 = bz2 - side_z

        width = max(1, int(bx2 - bx1))
        depth = max(1, int(bz2 - bz1))

        h_min = max(1, int(btype.min_height))
        h_max = max(h_min, int(btype.max_height))
        height_y = random.randint(h_min, h_max)

        logger.debug(
            "[buildings] Placing %s in parcel site=%d bbox=%s footprint=(%dx%dx%d) base_y=%d",
            btype.name,
            parcel.site_index,
            parcel.bbox,
            width,
            depth,
            height_y,
            base_y,
        )

        bbox = BoundingBox(
            (bx1, base_y, bz1),
            (width, height_y, depth),
        )
        
        if btype.function_type == "subsystem":
            op(world, dim, SelectionGroup(SelectionBox((bx1, base_y, bz1), (bx1+width, base_y+height_y, bz1 + depth))), btype.function_options)
        else:
            try:
                sc = start_symbol(bbox, world, dim)
            except Exception as e:  
                logger.warning(
                    "start_symbol failed for %s on parcel %s: %s",
                    btype.name,
                    parcel,
                    e,
                )
                return

            if btype.name != "park" and sc is None:
                logger.debug(
                    "start_symbol returned None for %s on parcel %s; skipping",
                    btype.name,
                    parcel,
                )
                return

            try:
                if btype.name == "park":
                    PATH = getattr(btype.module, "PATH", None)
                    COBBLESTONE = getattr(btype.module, "COBBLESTONE", None)
                    if PATH is not None and COBBLESTONE is not None:
                        path_decide = random.randint(1, 2)
                        path_mat = PATH if path_decide == 1 else COBBLESTONE
                        op(path_mat)
                    else:
                        op()
                else:
                    op()

                counts[btype.name] += 1
            except Exception as e:  
                logger.warning(
                    "Error while placing %s on parcel %s: %s",
                    btype.name,
                    parcel,
                    e,
                )
                return

            _backfill_under_footprint(bx1, bz1, width, depth, base_y)

    plan_sites = list(getattr(ctx.plan, "sites", []))

    for site_index, site in enumerate(plan_sites):
        site_parcels = parcels_by_site.get(site_index, [])

        role = getattr(site, "role", "shelter")
        role_norm = (role or "shelter").lower()

        logger.info(
            "[buildings] Site %d role=%s has %d parcel(s)",
            site_index,
            role_norm,
            len(site_parcels),
        )

        per_parcel_types = building_palette_for_role_and_placement(
            role_norm, site.variant, "per_parcel"
        )
        far_types = building_palette_for_role_and_placement(
            role_norm, site.variant, "one_per_site_far"
        )

        logger.debug(
            "[buildings] Site %d role=%s palette sizes: per_parcel=%d, one_per_site_far=%d",
            site_index,
            role_norm,
            len(per_parcel_types),
            len(far_types),
        )

        if per_parcel_types and site_parcels:
            for parcel in site_parcels:
                usage = getattr(parcel, "usage", None)

                if usage == "park":
                    park_types = [b for b in per_parcel_types if b.name == "park"]
                    candidates = park_types or per_parcel_types
                elif usage == "house":
                    non_parks = [b for b in per_parcel_types if b.name != "park"]
                    candidates = non_parks or per_parcel_types
                else:
                    candidates = per_parcel_types

                btype = _pick_weighted(candidates)
                if btype is None:
                    logger.debug(
                        "[buildings] No BuildingType picked for per_parcel at site %d parcel=%s",
                        site_index,
                        parcel,
                    )
                    continue
                build_in_parcel(parcel, btype)
        elif per_parcel_types and not site_parcels:
            logger.debug(
                "[buildings] Site %d role=%s has per_parcel types but no parcels; nothing to place.",
                site_index,
                role_norm,
            )

        if far_types:
            btype_far = _pick_weighted(far_types)
            if btype_far is None:
                logger.debug(
                    "[buildings] Site %d role=%s has far_types but pick_weighted returned None",
                    site_index,
                    role_norm,
                )
                continue

            if site_parcels:
                sx_val, sz_val = getattr(site, "xz", (None, None))
                if sx_val is not None:

                    def dist2(p: Parcel) -> float:
                        px1, pz1, px2, pz2 = p.bbox
                        cxp = (px1 + px2) / 2.0
                        czp = (pz1 + pz2) / 2.0
                        return (cxp - sx_val) ** 2 + (czp - sz_val) ** 2

                    far_parcel = max(site_parcels, key=dist2)
                else:

                    def area(p: Parcel) -> int:
                        px1, pz1, px2, pz2 = p.bbox
                        return max(1, (px2 - px1) * (pz2 - pz1))

                    far_parcel = max(site_parcels, key=area)

                logger.info(
                    "[buildings] Site %d role=%s placing 'one_per_site_far' building %s in parcel %s",
                    site_index,
                    role_norm,
                    btype_far.name,
                    far_parcel.bbox,
                )
                build_in_parcel(far_parcel, btype_far)
                continue

            if role_norm not in {"hub", "shelter"}:
                try:
                    sx, sz = site.xz
                    sx, sz = int(sx), int(sz)
                except Exception:
                    logger.warning(
                        "[buildings] Site %d role=%s has no xz; cannot place central tower.",
                        site_index,
                        role_norm,
                    )
                    continue

                if btype_far.min_footprint is not None:
                    fx, fz = btype_far.min_footprint
                elif btype_far.max_footprint is not None:
                    fx, fz = btype_far.max_footprint
                else:
                    fx = fz = 7  

                fx = max(3, int(fx))
                fz = max(3, int(fz))

                best = _choose_provider_patch_center(
                    ctx, ctx.plan, site_index, sx, sz, fx, fz
                )

                if best is None:
                    base_y = ctx.height_at(sx, sz)
                    if base_y is None:
                        logger.warning(
                            "[buildings] Site %d role=%s centre at (%d,%d) has no valid height; skipping tower.",
                            site_index,
                            role_norm,
                            sx,
                            sz,
                        )
                        continue
                    cx, cz = sx, sz
                    base_y_int = int(base_y) + 1
                else:
                    cx, cz, base_y_int = best

                px1 = cx - fx // 2
                pz1 = cz - fz // 2
                px2 = px1 + fx
                pz2 = pz1 + fz

                synth_parcel = Parcel(
                    region_index=-1,
                    site_index=site_index,
                    bbox=(px1, pz1, px2, pz2),
                    y=base_y_int,
                    usage="tower",
                )

                logger.info(
                    "[buildings] Site %d role=%s has no parcels → placing single '%s' near centre (%d,%d) bbox=%s",
                    site_index,
                    role_norm,
                    btype_far.name,
                    cx,
                    cz,
                    synth_parcel.bbox,
                )
                build_in_parcel(synth_parcel, btype_far)
            else:
                logger.debug(
                    "[buildings] Site %d role=%s has far_types but no parcels and is hub/shelter; skipping.",
                    site_index,
                    role_norm,
                )
        else:
            logger.debug(
                "[buildings] Site %d role=%s has no one_per_site_far types.",
                site_index,
                role_norm,
            )

    logger.info(
        "[buildings] Placement complete. Totals by building type: %s",
        dict(counts),
    )

    return dict(counts)

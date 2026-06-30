from __future__ import annotations

import time
import logging
from typing import Dict, Any, Tuple, List
import numpy as np
from amulet.api.errors import ChunkDoesNotExist

from ..utils.helpers import (
    is_air,
    is_tree,
    is_water,
    is_lava,
    is_heightmap_ignorable,
)
from ..utils.constants import (
    ORE_TOKENS,
    ROCK_BASENAMES,
)

logger = logging.getLogger(__name__)

def _get_sections_and_slab(chunk, y_min_sec: int, y_max_sec: int):
    """
    Return (available_section_indices, slab_3d, slab_min_y).
    slab has shape (16, Y, 16) with consecutive sections concatenated along Y.
    """
    blocks = chunk.blocks
    has_sections = hasattr(blocks, "sections") and hasattr(blocks, "get_section")
    has_sub = hasattr(blocks, "sub_chunks") and hasattr(blocks, "get_sub_chunk")

    if has_sections:
        available = [sy for sy in range(y_min_sec, y_max_sec + 1) if sy in blocks.sections]
        if not available:
            return [], None, None
        available.sort()
        parts = [blocks.get_section(sy) for sy in available]
    elif has_sub:
        available = [sy for sy in getattr(blocks, "sub_chunks", []) if y_min_sec <= sy <= y_max_sec]
        if not available:
            return [], None, None
        available.sort()
        parts = [blocks.get_sub_chunk(sy) for sy in available]
    else:
        return [], None, None

    slab = parts[0] if len(parts) == 1 else np.concatenate(parts, axis=1)
    slab_min_y = available[0] * 16
    return available, slab, slab_min_y


def _canonical_ore_token(base_name: str) -> str | None:
    """
    Map a block base_name to a canonical ore token aligned with utils.constants.ORE_TOKENS.
    """
    bn = (base_name or "")

    # Ancient debris is not *_ore shaped; keep as its own token if present.
    if "ancient_debris" in bn:
        return "ancient_debris" if "ancient_debris" in ORE_TOKENS else None

    # Redstone special-cased because of lit/unlit variants in some versions
    if "redstone_ore" in bn:
        return "redstone" if "redstone" in ORE_TOKENS else None

    # Quartz / nether quartz
    if "nether_quartz_ore" in bn or (bn.endswith("_ore") and "nether_quartz" in bn):
        return "nether_quartz" if "nether_quartz" in ORE_TOKENS else None

    # Nether gold → normalize to gold
    if "nether_gold_ore" in bn:
        return "gold" if "gold" in ORE_TOKENS else None

    # Generic *_ore (optionally deepslate_ prefix)
    if bn.endswith("_ore"):
        core = bn[:-4]
        if core.startswith("deepslate_"):
            core = core[len("deepslate_"):]
        # e.g., iron, copper, lapis, diamond, emerald, coal, gold
        return core if core in ORE_TOKENS else None

    return None

def scan_world_selection(
    world,
    dimension: str,
    selection,
    cfg: Dict[str, Any],
) -> Tuple[
    np.ndarray,                            # H
    np.ndarray,                            # surface_blocks
    Dict[str, List[Tuple[int, int, int]]], # hits
    np.ndarray,                            # biome_ids (global palette indices)
    Dict[str, Any],                        # meta
]:
    """
    Build a heightmap and raw feature hits for the selected region.
    """
    collect_trees = True
    collect_water = True
    collect_lava = True

    # ore scan depth now comes from options; fallback kept here for safety
    scan_depth = int(cfg.get("ore_scan_depth", 8))

    box = selection[0]
    xmin, xmax = box.min_x, box.max_x - 1
    zmin, zmax = box.min_z, box.max_z - 1

    HH = zmax - zmin + 1
    WW = xmax - xmin + 1

    # Use a sentinel that is not a valid world height if possible.
    H = np.full((HH, WW), fill_value=-1, dtype=np.int16)
    surface_blocks = np.full((HH, WW), "", dtype=object)

    # Ore/rock primitives
    rock_surface_mask = np.zeros((HH, WW), dtype=bool)
    ore_count = np.zeros((HH, WW), dtype=np.int32)

    water_positions: list[tuple[int, int, int]] = []
    lava_positions: list[tuple[int, int, int]] = []
    tree_positions: list[tuple[int, int, int]] = []

    # --- Biomes: always on ---
    biome_at_surface: np.ndarray = np.full((HH, WW), -1, dtype=np.int32)
    _biome_name_to_gid: dict[str, int] = {}
    biome_palette: list[str] = []

    def gid_for(raw_name: str) -> int:
        """Map a raw biome name to a contiguous global id and grow the palette."""
        name = raw_name.replace("universal_minecraft:", "minecraft:")
        gid = _biome_name_to_gid.get(name)
        if gid is None:
            gid = len(biome_palette)
            _biome_name_to_gid[name] = gid
            biome_palette.append(name)
        return gid

    start_time = time.perf_counter()

    cx0, cx1 = xmin // 16, xmax // 16
    cz0, cz1 = zmin // 16, zmax // 16

    # Palette classification cache:
    # (air_idx, water_idx, lava_idx, heightmap_ignore_idx, tree_idx, ore_index_to_token, rock_indices)
    palette_cache: dict[
        tuple,
        tuple[set[int], set[int], set[int], set[int], set[int], dict[int, str], set[int]]
    ] = {}

    y_min_sec = box.min_y // 16
    y_max_sec = box.max_y // 16

    for cx in range(cx0, cx1 + 1):
        for cz in range(cz0, cz1 + 1):
            try:
                chunk = world.get_chunk(cx, cz, dimension)
            except ChunkDoesNotExist:
                continue

            # ---------- palette caching ----------
            palette = tuple(chunk.block_palette)  # hashable for dict key
            cached = palette_cache.get(palette)
            if cached is None:
                air_idx: set[int] = set()
                water_idx: set[int] = set()
                lava_idx: set[int] = set()
                heightmap_ignore_idx: set[int] = set()
                tree_idx: set[int] = set()
                ore_index_to_token: dict[int, str] = {}
                rock_indices: set[int] = set()

                for i, b in enumerate(palette):
                    bn = getattr(b, "base_name", "") or ""

                    if is_air(b):
                        air_idx.add(i)

                    if is_water(b):
                        water_idx.add(i)

                    if is_lava(b):
                        lava_idx.add(i)

                    if is_heightmap_ignorable(b) or i in air_idx:
                        heightmap_ignore_idx.add(i)

                    if is_tree(b):
                        tree_idx.add(i)

                    # ore + rocks
                    tok = _canonical_ore_token(bn)
                    if tok:
                        ore_index_to_token[i] = tok
                    if bn in ROCK_BASENAMES:
                        rock_indices.add(i)

                palette_cache[palette] = (
                    air_idx, water_idx, lava_idx,
                    heightmap_ignore_idx, tree_idx,
                    ore_index_to_token, rock_indices,
                )
                cached = palette_cache[palette]

            (air_idx, water_idx, lava_idx,
             heightmap_ignore_idx, tree_idx,
             ore_index_to_token, rock_indices) = cached

            # ---------- slab ----------
            _, slab, slab_min_y = _get_sections_and_slab(chunk, y_min_sec, y_max_sec)
            if slab is None:
                continue
            slab_height = slab.shape[1]

            # ---------- masks ----------
            ignore_m = np.isin(slab, list(heightmap_ignore_idx))
            water_m = np.isin(slab, list(water_idx)) if collect_water else np.zeros_like(slab, dtype=bool)
            lava_m = np.isin(slab, list(lava_idx)) if collect_lava else np.zeros_like(slab, dtype=bool)
            ground_m = ~(ignore_m | water_m | lava_m)
            tree_m = np.isin(slab, list(tree_idx)) if collect_trees else np.zeros_like(slab, dtype=bool)

            # ---------- top-of-column ys ----------
            rev = slice(None, None, -1)
            ground_any = ground_m.any(axis=1)
            ground_ys = slab_min_y + (slab_height - 1) - ground_m[:, rev, :].argmax(axis=1)
            water_ys = slab_min_y + (slab_height - 1) - water_m[:, rev, :].argmax(axis=1)
            lava_ys = slab_min_y + (slab_height - 1) - lava_m[:, rev, :].argmax(axis=1)
            tree_ys = slab_min_y + (slab_height - 1) - tree_m[:, rev, :].argmax(axis=1)

            # ---------- tree positions ----------
            if collect_trees:
                tree_cols = np.argwhere(tree_m.any(axis=1))
                for lx, lz in tree_cols:
                    gx, gz = cx * 16 + int(lx), cz * 16 + int(lz)
                    if (xmin <= gx <= xmax) and (zmin <= gz <= zmax):
                        yt = int(tree_ys[int(lx), int(lz)])
                        tree_positions.append((gx, yt, gz))

            # ---------- fill heightmap + ore primitives ----------
            for lx in range(16):
                gx = cx * 16 + lx
                j = gx - xmin
                if not (0 <= j < WW):
                    continue

                for lz in range(16):
                    gz = cz * 16 + lz

                    # SOUTH-UP STORAGE: row i corresponds to z - zmin
                    i = gz - zmin
                    if not (0 <= i < HH):
                        continue

                    g_any = bool(ground_any[lx, lz])
                    has_water = bool(water_m[lx, :, lz].any())
                    yg = int(ground_ys[lx, lz]) if g_any else None
                    yw = int(water_ys[lx, lz]) if has_water else None
                    yl = int(lava_ys[lx, lz])

                    # choose final surface height
                    if g_any:
                        if collect_water and has_water and yw is not None and yw >= yg:
                            H[i, j] = np.int16(yw)
                            water_positions.append((gx, yw, gz))
                            bid = int(slab[lx, yw - slab_min_y, lz])
                            blk = chunk.block_palette[bid]
                            surface_blocks[i, j] = getattr(blk, "base_name", "")
                        else:
                            H[i, j] = np.int16(yg)
                            bid = int(slab[lx, yg - slab_min_y, lz])
                            blk = chunk.block_palette[bid]
                            surface_blocks[i, j] = getattr(blk, "base_name", "")
                    elif collect_water and has_water and yw is not None:
                        H[i, j] = np.int16(yw)
                        water_positions.append((gx, yw, gz))
                        bid = int(slab[lx, yw - slab_min_y, lz])
                        blk = chunk.block_palette[bid]
                        surface_blocks[i, j] = getattr(blk, "base_name", "")
                    else:
                        continue

                    # lava (record if at/above ground)
                    if collect_lava and lava_m[lx, :, lz].any() and (yg is None or yl >= yg):
                        lava_positions.append((gx, yl, gz))

                    # biome sample (best-effort)
                    try:
                        biomes = chunk.biomes
                        biomes.convert_to_3d()
                        y = int(H[i, j])
                        section_y = y // 4
                        local_x = (gx % 16) // 4
                        local_y = (y % 4)
                        local_z = (gz % 16) // 4
                        section = biomes.get_section(section_y)
                        local_biome_idx = int(section[local_x, local_y, local_z])
                        raw = str(chunk.biome_palette[local_biome_idx])
                        biome_at_surface[i, j] = gid_for(raw)
                    except Exception:
                        # best-effort; leave as -1
                        pass

                    # -------- rock_surface_mask + ore_count ----------
                    y_top = int(H[i, j])
                    slab_y_idx = y_top - slab_min_y
                    if 0 <= slab_y_idx < slab_height:
                        bid_top = int(slab[lx, slab_y_idx, lz])
                        # mark surface rock (avoid water surfaces)
                        if (bid_top in rock_indices) and (bid_top not in water_idx):
                            rock_surface_mask[i, j] = True

                    # ore window [y_top - scan_depth, y_top]
                    y0 = max(y_top - scan_depth, slab_min_y)
                    y1 = min(y_top, slab_min_y + slab_height - 1)
                    if y0 <= y1:
                        col_ids = slab[lx, (y0 - slab_min_y):(y1 - slab_min_y + 1), lz]
                        if col_ids.size:
                            found: set[str] = set()
                            # uniq per column window avoids double-counting variants
                            for bid in np.unique(col_ids):
                                tok = ore_index_to_token.get(int(bid))
                                if tok:
                                    found.add(tok)
                            if found:
                                ore_count[i, j] = int(len(found))

    elapsed = time.perf_counter() - start_time
    logger.debug(
        "scan_world_selection %dx%d in %.3fs - %d trees, %d waters, %d lavas (south-up)",
        HH, WW, elapsed, len(tree_positions), len(water_positions), len(lava_positions)
    )

    hits: Dict[str, List[Tuple[int, int, int]]] = {
        "water": water_positions,
        "lava": lava_positions,
        "trees": tree_positions,
    }
    meta: Dict[str, Any] = {
        # Origin is (xmin, zmin); all rasters are south-up with i = z - zmin, j = x - xmin
        "origin": (xmin, zmin),
        "elapsed_sec": elapsed,
        "biome_palette": biome_palette,  # always a list; may be empty
        # ore primitives for features/ore.py:
        "rock_surface_mask": rock_surface_mask,
        "ore_count": ore_count,
        # optional: slot the pipeline may fill later:
        "out_npz_path": cfg.get("out_npz_path"),
    }

    return H, surface_blocks, hits, biome_at_surface, meta

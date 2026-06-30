from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, List, Tuple

try:
    import MakeFarm
except Exception: 
    MakeFarm = None

try:
    import MakeBarn
except Exception: 
    MakeBarn = None

try:
    import MakeFishHouse
except Exception: 
    MakeFishHouse = None

try:
    import MakeHouse
except Exception:  
    MakeHouse = None

try:
    import MakeLighthouse
except Exception:  
    MakeLighthouse = None

try:
    import MakeMedievalHouse
except Exception:  
    MakeMedievalHouse = None

try:
    import MakeOceanHouse
except Exception:  
    MakeOceanHouse = None

try:
    import MakePark
except Exception: 
    MakePark = None

try:
    import MakeTower
except Exception:  
    MakeTower = None

try:
    import MakeWell
except Exception:  
    MakeWell = None
    
try:
    import MakeMiningSettlement
except Exception:  
    MakeMiningSettlement = None

@dataclass
class BuildingType:
    name: str
    module: Any
    function_name: str
    function_type: str = "grammar" # grammar = split grammar rule; subsystem = provide full amulet context
    function_options: dict = field(default_factory=dict) # passed direclty to the subsystem function
    weight: int = 1
    roles: tuple[str, ...] = ("shelter", "hub")
    min_height: int = 6
    max_height: int = 12
    y_offset: int = 0 # allow buildings that are partially underground!
    min_footprint: Tuple[int, int] | None = None
    max_footprint: Tuple[int, int] | None = None
    placement: str = "per_parcel"


# ---------------------------------------------------------------------------
# Default palette
# ---------------------------------------------------------------------------

BUILDING_TYPES: List[BuildingType] = []

if MakeWell is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="well",
            module=MakeWell,
            function_name="well",
            weight=1,
            roles=("materials", "sustenance"),
            min_height=5,
            max_height=6,
            min_footprint=(5, 5),
            max_footprint=(6, 6),
            placement="one_per_site_far",
        )
    )

if MakeFarm is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="farm",
            module=MakeFarm,
            function_name="farm",
            weight=5,
            roles=("materials", "sustenance"),
            min_height=5,
            max_height=10,
            min_footprint=(10, 10),
            max_footprint=(20, 20),
            placement="one_per_site_far",
        )
    )

if MakeBarn is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="barn",
            module=MakeBarn,
            function_name="barn",
            weight=20,
            roles=("materials", "sustenance"),
            min_height=15,
            max_height=20,
            min_footprint=(20, 25),
            max_footprint=(30, 35),
            placement="one_per_site_far",
        )
    )

if MakeHouse is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="house",
            module=MakeHouse,
            function_name="house",
            weight=20,
            roles=("shelter", "hub"),
            min_height=10,
            max_height=15,
            min_footprint=(10, 10),
            max_footprint=(20, 20),
            placement="per_parcel",
        )
    )

if MakeMedievalHouse is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="medieval_house",
            module=MakeMedievalHouse,
            function_name="medieval_house",
            weight=20,
            roles=("shelter", "hub"),
            min_height=15,
            max_height=30,
            min_footprint=(10, 10),
            max_footprint=(20, 20),
            placement="per_parcel",
        )
    )

if MakePark is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="park",
            module=MakePark,
            function_name="full_park",
            weight=3,  # low weight so houses dominate
            roles=("shelter", "hub"),
            min_height=1,
            max_height=1,
            # Designed to sit on the 14x14 hub pads.
            min_footprint=(14, 14),
            max_footprint=(14, 14),
            placement="per_parcel",
        )
    )

if MakeTower is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="tower",
            module=MakeTower,
            function_name="tower",
            weight=2,
            roles="defense",
            min_height=20,
            max_height=30,
            min_footprint=(8, 8),
            max_footprint=(9, 9),
            placement="one_per_site_far",
        )
    )

if MakeLighthouse is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="lighthouse",
            module=MakeLighthouse,
            function_name="make_lighthouse",
            weight=10,
            roles=("defense:coastal_*",),
            min_height=20,
            max_height=30,
            min_footprint=(8, 8),
            max_footprint=(9, 9),
            placement="one_per_site_far",
        )
    )


if MakeOceanHouse is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="oceanhouse",
            module=MakeOceanHouse,
            function_name="make_house",
            weight=10,
            roles=("sustenance:fishery"),
            min_height=8,
            max_height=12,
            min_footprint=(20, 20),
            max_footprint=(30, 30),
            placement="one_per_site_far",
        )
    )

if MakeFishHouse is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="fishhouse",
            module=MakeFishHouse,
            function_name="house_start",
            weight=10,
            roles=("sustenance:fishery"),
            min_height=20,
            max_height=30,
            min_footprint=(10, 15),
            max_footprint=(20, 25),
            placement="one_per_site_far",
        )
    )

if MakeMiningSettlement is not None:
    BUILDING_TYPES.append(
        BuildingType(
            name="mine",
            module=MakeMiningSettlement,
            function_name="performOperation",
            function_type="subsystem",
            weight=5,
            roles=("materials:quarry*", "materials:mining*"),
            min_height=18,
            max_height=20,
            y_offset=-10,
            min_footprint=(30, 30),
            max_footprint=(34, 34),
            placement="one_per_site_far",
        )
    )

# ---------------------------------------------------------------------------
# Palette helpers
# ---------------------------------------------------------------------------

import fnmatch

def _normalize(rolename):
    if ":" not in rolename:
        return rolename + ":*"
    return rolename
    
def _make_many(roles):
    if isinstance(roles, str):
        return [roles]
    return roles

def building_palette_for_role(role: str, variant:str) -> List[BuildingType]:
    role = (role or "shelter").lower()
    if variant:
        query = role + ":" + variant
        return [b for b in BUILDING_TYPES if any(map(lambda r: fnmatch.fnmatch(query, _normalize(r)), _make_many(b.roles)))]
    return [b for b in BUILDING_TYPES if any(map(lambda r: _normalize(r).startswith(role), _make_many(b.roles)))]


def building_palette_for_role_and_placement(
    role: str,
    variant: str,
    placement: str,
) -> List[BuildingType]:
    role = (role or "shelter").lower()
    placement = placement or "per_parcel"
    if variant:
        query = role + ":" + variant
        return [b for b in BUILDING_TYPES if any(map(lambda r: fnmatch.fnmatch(query, _normalize(r)), _make_many(b.roles))) and (b.placement == placement)]
    return [
        b for b in BUILDING_TYPES
        if any(map(lambda r: _normalize(r).startswith(role), _make_many(b.roles))) and (b.placement == placement)
    ]


def total_weight(types: Iterable[BuildingType]) -> int:
    return sum(max(0, int(t.weight)) for t in types)


__all__ = [
    "BuildingType",
    "BUILDING_TYPES",
    "building_palette_for_role",
    "building_palette_for_role_and_placement",
    "total_weight",
]

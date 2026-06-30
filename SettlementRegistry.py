from MakeMineEntrance import entrance_start
from MakeMineShaft    import shaft_start
from MakeMiningTower  import tower_start
from MakeSmeltery     import smeltery_start
from MakeStonePile    import pile_start

STRUCTURE_REGISTRY = [
    {
        "name":             "Mine Entrance + Shaft",
        "footprint_x":      6,
        "footprint_z":      7,
        "height":           5,
        "builder_rule":     entrance_start,
        "has_substructure": True,
        "sub_builder_rule": shaft_start,
        "sub_footprint_x":  4,
        "sub_footprint_z":  4,
        "sub_height":       10,
        "sub_offset_x":     1,
        "sub_offset_z":     1,
        "gap":              3,
        "count":            2,
    },
    {
        "name":          "Mining Tower",
        "footprint_x":   5,
        "footprint_z":   5,
        "height":        8,
        "builder_rule":  tower_start,
        "gap":           2,
        "count":         2,
    },
    {
        "name":          "Smeltery",
        "footprint_x":   7,
        "footprint_z":   7,
        "height":        6,
        "builder_rule":  smeltery_start,
        "gap":           2,
        "count":         2,
    },
    {
        "name":          "Stone Pile",
        "footprint_x":   3,
        "footprint_z":   3,
        "height":        3,
        "builder_rule":  pile_start,
        "gap":           1,
        "count":         8,
    },
]
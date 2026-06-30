# Minecraft Settlement Generator

This repository contains [Slothlab](https://slothlab.info)'s entry in the [Generative Design in Minecraft Competition](https://gendesignmc.wikidot.com/) for 2026. 

The majority of the work on this generator was performed by undergraduate students at [UCSC](https://engineering.ucsc.edu/departments/computational-media/) and [CPP](https://www.cpp.edu/sci/computer-science/index.shtml) under the guidance of [Dr. Markus Eger](https://campusdirectory.ucsc.edu/cd_detail?uid=meger).

Individual contributions:

- Overall submission preparation by Michael Dudzinski
- Settlement planner by Conner Tuso
- Road grid by Raymon Sadhra
- Fountain and additional material management by Manu Jhawar
- Medieval houses and material gradient by Ethan Duong
- Houses by M. Valmonte, based on work by Janista Gitbumrungsin
- House interiors by Michael Dudzinski and Victoria Morgan
- Barn and Well by Vanessa Phan
- Mining outpost by Madhav Ramakrishnan
- Lighthouse and park by Jaren Kawai
- [Framework](https://slothlab.info/assets/pdf/eger2022fdg.pdf) by Markus Eger, with contributions by [Nicholas Baron](https://ojs.aaai.org/index.php/AIIDE/article/view/27515/27288); Amulet port by Kevin Kwik and Antoine Si

## Outline and Usage

Our generator works in phases:

1. A complete analysis of the given Minecraft region is performed, measuring a wide range of metrics such as slope, elevation, ore density, distance from water, etc.
2. The settlement is planned as a graph starting with a hub node containing shelter/houses, and inducing needs (sustenance, materials, defense); these needs are met by placing other nodes, which in turn may produce their own needs, etc.
3. Once the graph has been determined, individual nodes are realized depending on their roles, and filled with the corresponding buildings
4. The individual nodes in the graph are then connected with terrain-aware pathing 

To apply the generator to a region, select a box in Amulet (recommended size is at least 200x200 in x,z; make sure the y-range contains the world surface), and run the "Terrain Aware Settlement Generator" operation.

## Adding buildings 

Buildings can be implemented using the [Box-Split Grammar framework](https://slothlab.info/assets/pdf/eger2022fdg.pdf) or as standalone Amulet plugins. To add a new building, open `operations/generator/features/palette.py` and add the building to the list. Buildings have several properties that control when and how they are placed:

- `name`: To identify the building type in output 
- `module`: The python module the building function lives in
- `function_name`: The name of the function in this module to call to construct the building
- `function_type`: `"grammar"` for buildings using the box split grammar framework (default), or `"subsystem"` for buildings that are provided as complete Amulet plugins. Note that the function for `"grammar"`-type buildings should be the start symbol of the grammar (the module may *additonally* contain an Amulet operations function for easier standalone testing
- `weight`: The relative weight the building should get when performing the random determination for which building to place
- `roles`: Which roles the building can appear in. Roles can either be node types, or a combination of node types and variants, or use `*` wildcards in any place (see below for a list of valid node types and variants)
- `min_height`: The minimum `y` allocation for the building
- `max_height`: The maximum `y` allocation for the building
- `min_footprint`: The minimum (x,z) allocation for the building
- `max_footprint`: The maximum (x,z) allocation for the building
- `placement`: Either `"per_parcel"` to allow the building to be placed in a grid with other buildings, or `"one_per_site_far"` for buildings that make up an entire output by themself

Valid roles and variants are:
- `"hub:capital_town"`
- `"sustenance:fishery"`
- `"sustenance:farmstead"`
- `"sustenance:orchard"`
- `"sustenance:hunting_grounds"`
- `"sustenance:pasture"`
- `"materials:lumberyard"`
- `"materials:clay_pit"`
- `"materials:mining_outpost"`
- `"materials:quarry_outpost"`
- `"materials:quarry_outpost_default"`
- `"shelter:royal_residence"`
- `"shelter:church_monastery"`
- `"shelter:mountain_town"`
- `"shelter:river_town"`
- `"shelter:forest_town"`
- `"shelter:valley_town"`
- `"shelter:hillside_homes"`
- `"shelter:residential_quarters"`
- `"defense:castle"`
- `"defense:fort"`
- `"defense:coastal_watchtower"`
- `"defense:watchtower"`
- `"defense:coastal_barracks"`
- `"defense:barracks"`
- `"trade:dockyard"`
- `"trade:market_port"`
- `"trade:river_town"`
- `"trade:river_market"`
- `"trade:trading_camp"`
- `"trade:bazaar"`
- `"trade:bazaar_default"`

(Note that variants are more specific than the list of buildings we have currently implemented, leaving room for future extensions)

To control where each role/variant can appear, please refer to `operations/planner/features/variants.py`




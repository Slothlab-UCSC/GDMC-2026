from terrain.pipeline.analyze import TerrainAnalyzerOperation 

operation_options = {
    "Save NPZ":               ["bool", True],
    "Export Quick PPMs":      ["bool", False],
    "Generate Visuals":       ["bool", True],

    "Water: Depth Scan":      ["bool", False],
    "Water: Depth Limit":     ["int", 12],
    "Water: Min Lake Area":   ["int", 80],

    "Trees: Kernel":          ["int", 9],
    "Forest: Dense Threshold":["float", 0.5],
    "Forest: Min Area":       ["int", 80],

    "Ore: Scan Depth":        ["int", 8],

    "Soil: Fertility Kernel": ["int", 5],
}

export = {
    "name":      "Terrain Analyzer",
    "operation": TerrainAnalyzerOperation,  
    "options":   operation_options,
}

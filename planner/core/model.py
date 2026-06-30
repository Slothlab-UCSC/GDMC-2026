from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Any, Optional

@dataclass
class Site:
    idx: int
    role: str
    variant: str
    xz: Tuple[int, int]             
    y: float                         
    score: float                       
    influence_radius: int              
    breakdown: Dict[str, float] = field(default_factory=dict)  
    notes: Dict[str, Any] = field(default_factory=dict)      

@dataclass
class Plan:
    theme: str
    seed: int
    bounds: Dict[str, int]           
    config: Dict[str, Any]
    sites: List[Site] = field(default_factory=list)

    edges: List[Tuple[int, int, Any]] = field(default_factory=list)

    _signals: Optional[Any] = field(default=None, repr=False)  
    _flows: Optional[Any] = field(default=None, repr=False)  
    _clusters: Optional[Any] = field(default=None, repr=False)

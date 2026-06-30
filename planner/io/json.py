from __future__ import annotations
import json
from typing import Any, Dict, List
from ..core.model import Plan, Site


# -------------------------------------------------------------------
# Full-detail helpers (existing behavior)
# -------------------------------------------------------------------

def _site_to_dict(s: Site) -> Dict[str, Any]:
    return {
        "idx": s.idx,
        "role": s.role,
        "variant": s.variant,
        "xz": list(s.xz),
        "y": s.y,
        "score": s.score,
        "influence_radius": s.influence_radius,
        "breakdown": s.breakdown,
        "notes": s.notes,
    }


def _flows_to_dict(plan: Plan) -> Dict[str, Any] | None:
    fr = getattr(plan, "_flows", None)
    if fr is None:
        return None

    # Convert dataclasses into plain dicts/lists
    def _flow_list(lst) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for f in lst:
            out.append({
                "kind": f.kind,
                "src": int(f.src),
                "dst": int(f.dst),
                "amount": float(f.amount),
                "dist_l1": float(f.dist_l1),
            })
        return out

    out: Dict[str, Any] = {
        "totals": dict(fr.totals),
        "unmet_by_cluster": [
            [int(i), float(uf), float(uj)]
            for (i, uf, uj) in fr.unmet_by_cluster
        ],
        "food": _flow_list(fr.food),
        "jobs": _flow_list(fr.jobs),
        "trade": _flow_list(fr.trade),
    }

    # Optional: anchor→hub straight-line links (for viz / later pathing)
    hub_links = getattr(fr, "hub_links", None)
    if hub_links:
        # format: [ [anchor_idx, hub_idx, dist_l1], ... ]
        out["hub_links"] = [
            [int(a), int(h), float(d)] for (a, h, d) in hub_links
        ]

    return out


def save_plan_json(plan: Plan, path: str) -> None:
    """
    Original rich JSON export (plan.json): full config, sites, edges, flows.
    """
    data: Dict[str, Any] = {
        "theme": plan.theme,
        "seed": plan.seed,
        "bounds": plan.bounds,
        "config": plan.config,
        "sites": [_site_to_dict(s) for s in plan.sites],
        "edges": plan.edges,  # (u, v, kind) tuples become JSON lists
    }
    flows_dict = _flows_to_dict(plan)
    if flows_dict is not None:
        data["flows"] = flows_dict

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# -------------------------------------------------------------------
# Compact summary export (new)
# -------------------------------------------------------------------

def _site_to_summary_dict(s: Site) -> Dict[str, Any]:
    """
    Minimal per-site record for debugging / analysis:

    - idx, role, variant
    - xz, y, score
    - a couple of tiny flags derived from notes (if present)
    """
    notes = getattr(s, "notes", {}) or {}
    return {
        "idx": int(s.idx),
        "role": str(s.role),
        "variant": str(s.variant),
        "xz": [int(s.xz[0]), int(s.xz[1])],
        "y": float(s.y),
        "score": float(s.score),
        # Very small “extra” fields that are often useful in analysis:
        "is_anchor": bool(s.role in ("hub", "shelter")),
        "isolated_outpost": bool(notes.get("isolated_outpost", False)),
    }


def save_plan_summary(plan: Plan, path: str) -> None:
    """
    Compact summary export (plan_summary.json):

    - high-level metadata (theme, seed, bounds)
    - counts per role and by variant
    - minimal site records (idx, role, variant, position, score)
    - edges as [u, v, kind] triples

    This is designed to stay small enough to paste into chat.
    """
    sites = getattr(plan, "sites", []) or []
    edges = getattr(plan, "edges", []) or []

    # Counts by role / variant
    by_role: Dict[str, int] = {}
    by_variant: Dict[str, int] = {}
    for s in sites:
        by_role[s.role] = by_role.get(s.role, 0) + 1
        key = f"{s.role}:{s.variant}"
        by_variant[key] = by_variant.get(key, 0) + 1

    data: Dict[str, Any] = {
        "theme": getattr(plan, "theme", None),
        "seed": getattr(plan, "seed", None),
        "bounds": getattr(plan, "bounds", {}),
        "counts": {
            "total_sites": len(sites),
            "by_role": by_role,
            "by_role_variant": by_variant,
            "edges": len(edges),
        },
        "sites": [_site_to_summary_dict(s) for s in sites],
        "edges": [
            [int(u), int(v), str(kind)]
            for (u, v, kind) in edges
        ],
    }

    with open(path, "w", encoding="utf-8") as f:
        # No indent (or a tiny one) to keep this as compact as possible
        json.dump(data, f, separators=(",", ":"))

from __future__ import annotations

import json
import os
from typing import Any, Dict


def write_summary_json(
    out_dir: str,
    summary: Dict[str, Any],
    filename: str = "generation_summary.json",
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
    return path

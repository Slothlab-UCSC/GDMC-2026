from __future__ import annotations
import numpy as np
from typing import Any, Optional, Tuple, Dict, List

ROLE_COLOR = {
    "hub":        (255, 255, 255),
    "sustenance": ( 40, 180,  40),
    "materials":  (200, 160,  60),
    "shelter":    (176, 120, 255),   
    "defense":    (200,  60,  60),
    "trade":      (180, 120, 200),
}

FLOW_COLOR = {
    "food":  ( 40, 200,  40),
    "jobs":  ( 70, 140, 255),
    "trade": (240, 170,  50),
}

EDGE_COLOR = {
    "road":  (176, 120, 255),  
    "job":   FLOW_COLOR["jobs"],
    "food":  FLOW_COLOR["food"],
    "trade": FLOW_COLOR["trade"],
}

BACKBONE_COLOR = (230, 230, 230)  
HUB_LINK_COLOR = (245, 245, 245) 
OVERLAY_LINE_COLOR = (240, 240, 240)  
OVERLAY_RING_COLOR = (220, 220, 255) 

def _get_tm(env: Any) -> Optional[Any]:
    for attr in ("tm", "terrain"):
        tm = getattr(env, attr, None)
        if tm is not None:
            return tm
    if isinstance(getattr(env, "layers", None), dict):
        return {"layers": env.layers}
    return None

def _get_layers(env: Any) -> dict:
    layers = getattr(env, "layers", None)
    if isinstance(layers, dict):
        return layers
    tm = _get_tm(env)
    if tm is None:
        return {}
    if hasattr(tm, "layers") and isinstance(tm.layers, dict):
        return tm.layers
    if isinstance(tm, dict):
        if "layers" in tm and isinstance(tm["layers"], dict):
            return tm["layers"]
        return tm
    return {}

def _get_HW(env: Any, layers: Optional[dict] = None) -> Tuple[int, int]:
    H_W = getattr(env, "H_W", None)
    if isinstance(H_W, tuple) and len(H_W) == 2:
        return int(H_W[0]), int(H_W[1])
    H = getattr(env, "H", None); W = getattr(env, "W", None)
    if isinstance(H, int) and isinstance(W, int):
        return H, W
    layers = layers or _get_layers(env)
    for arr in layers.values():
        if isinstance(arr, np.ndarray) and arr.ndim >= 2:
            return int(arr.shape[0]), int(arr.shape[1])
    raise ValueError("Unable to determine (H, W).")

# ---------- colormaps / backgrounds ----------
def _turbo_colormap_256() -> np.ndarray:
    xs = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    def t(x, c0, c1, c2, c3, c4, c5):
        return np.clip(c0 + c1*x + c2*x**2 + c3*x**3 + c4*x**4 + c5*x**5, 0.0, 1.0)
    r = t(xs, 0.13572138,  4.61539260, -42.66032258, 132.13108234, -152.94239396, 59.28637943)
    g = t(xs, 0.09140261,  2.19418839,   4.84296658, -14.18503333,   4.27729857, 2.82956604)
    b = t(xs, 0.10667330, 12.64194608, -60.58204836, 129.69963000, -115.23137170, 35.23982880)
    lut = np.stack([r, g, b], axis=1)
    return (lut * 255.0 + 0.5).astype(np.uint8)
_TURBO = _turbo_colormap_256()

def _colorize_01(a01: np.ndarray) -> np.ndarray:
    idx = np.clip((a01 * 255.0).round().astype(np.int16), 0, 255)
    return _TURBO[idx]

_SIMPLIFIED_COLORS = np.array([
    (170, 215, 110), (35,120,55), (160,160,160), (235,215,150), (70,115,85),
    (232,236,242), (45,130,60), (95,110,80), (20,45,140), (120,175,235), (232,224,170)
], dtype=np.uint8)

def _label_lut(n: int) -> np.ndarray:
    n = max(int(n), 1)
    i = np.arange(n, dtype=np.float32)
    hue = (0.61803398875 * i) % 1.0
    sat = 0.55 + 0.35 * ((i * 0.37) % 1.0)
    val = 0.65 + 0.30 * ((i * 0.73) % 1.0)
    h = hue * 6.0
    c = val * sat
    x = c * (1 - np.abs((h % 2) - 1))
    z = val - c
    z0 = np.zeros_like(c)
    seg = (h.astype(int) % 6)
    rgb = np.zeros((n, 3), dtype=np.float32)
    bank = [
        np.stack([c,  x,  z0], axis=-1),
        np.stack([x,  c,  z0], axis=-1),
        np.stack([z0, c,  x ], axis=-1),
        np.stack([z0, x,  c ], axis=-1),
        np.stack([x,  z0, c ], axis=-1),
        np.stack([c,  z0, x ], axis=-1),
    ]
    for s, rgb_s in enumerate(bank):
        m = (seg == s)
        if m.any():
            rgb[m, :] = rgb_s[m, :]
    return np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)

def _simplified_biome_bg(env: Any, H: int, W: int) -> np.ndarray:
    layers = _get_layers(env)
    simp = layers.get("biome_simplified")
    if isinstance(simp, np.ndarray):
        simp = np.clip(simp.astype(np.int16), 0, len(_SIMPLIFIED_COLORS)-1)
        return _SIMPLIFIED_COLORS[simp]
    ids = layers.get("biome_id")
    if isinstance(ids, np.ndarray):
        ids = ids.astype(np.int32)
        ids = np.where(ids >= 0, ids, 0)
        n = int(ids.max()) + 1
        lut = _label_lut(n)
        return lut[np.clip(ids, 0, n-1)]
    return np.full((H, W, 3), 12, np.uint8)

def _elevation_bg(env: Any, H: int, W: int) -> np.ndarray:
    layers = _get_layers(env)
    elev01 = layers.get("elev_norm")
    if isinstance(elev01, np.ndarray):
        elev01 = elev01.astype(np.float32)
    else:
        h = layers.get("height")
        if isinstance(h, np.ndarray):
            h = h.astype(np.float32)
            elev01 = (h - h.min()) / (h.max() - h.min() + 1e-9)
        else:
            elev01 = np.zeros((H, W), np.float32)
    return _colorize_01(np.clip(elev01, 0, 1))

def _blend_px(dst: np.ndarray, i: int, j: int, color: Tuple[int,int,int], alpha: float) -> None:
    H, W, _ = dst.shape
    if not (0 <= i < H and 0 <= j < W):
        return
    a = float(np.clip(alpha, 0.0, 1.0))
    if a <= 0.0:
        return
    if a >= 1.0:
        dst[i, j] = color
        return
    base = dst[i, j].astype(np.float32)
    over = np.array(color, dtype=np.float32)
    dst[i, j] = np.clip(base * (1.0 - a) + over * a + 0.5, 0, 255).astype(np.uint8)

def _draw_line(img: np.ndarray, i0: int, j0: int, i1: int, j1: int, color: Tuple[int,int,int], alpha: float = 1.0) -> None:
    di = abs(i1 - i0); dj = abs(j1 - j0)
    si = 1 if i0 < i1 else -1
    sj = 1 if j0 < j1 else -1
    err = dj - di
    i, j = i0, j0
    while True:
        _blend_px(img, i, j, color, alpha)
        if i == i1 and j == j1:
            break
        e2 = 2 * err
        if e2 > -di:
            err -= di; j += sj
        if e2 < dj:
            err += dj; i += si

def _draw_circle(img: np.ndarray, ic: int, jc: int, r: int, color: Tuple[int,int,int], alpha: float = 1.0) -> None:
    if r <= 0: return
    i = r
    j = 0
    d = 1 - r
    def plot(o_i, o_j):
        _blend_px(img, ic + o_i, jc + o_j, color, alpha)
        _blend_px(img, ic - o_i, jc + o_j, color, alpha)
        _blend_px(img, ic + o_i, jc - o_j, color, alpha)
        _blend_px(img, ic - o_i, jc - o_j, color, alpha)
        _blend_px(img, ic + o_j, jc + o_i, color, alpha)
        _blend_px(img, ic - o_j, jc + o_i, color, alpha)
        _blend_px(img, ic + o_j, jc - o_i, color, alpha)
        _blend_px(img, ic - o_j, jc - o_i, color, alpha)
    while j <= i:
        plot(i, j)
        j += 1
        if d <= 0:
            d += 2 * j + 1
        else:
            i -= 1
            d += 2 * (j - i) + 1

def _draw_dot(img: np.ndarray, i: int, j: int, color: Tuple[int,int,int], r: int = 2) -> None:
    H, W, _ = img.shape
    i0, i1 = max(0, i - r), min(H, i + r + 1)
    j0, j1 = max(0, j - r), min(W, j + r + 1)
    if i0 >= i1 or j0 >= j1:
        return
    yy, xx = np.ogrid[i0:i1, j0:j1]
    mask = (xx - j)**2 + (yy - i)**2 <= r*r + 0.25
    img[i0:i1, j0:j1][mask] = color

def _dim_rect(img: np.ndarray, top: int, left: int, bottom: int, right: int, dim: float = 0.85) -> None:
    H, W, _ = img.shape
    top = max(0, top); left = max(0, left)
    bottom = min(H, bottom); right = min(W, right)
    if top >= bottom or left >= right:
        return
    sub = img[top:bottom, left:right].astype(np.float32)
    img[top:bottom, left:right] = np.clip(sub * float(dim) + 0.5, 0, 255).astype(np.uint8)

_GLYPHS: Dict[str, List[str]] = {
    "0":[
        " ### ",
        "#   #",
        "#  ##",
        "# # #",
        "##  #",
        "#   #",
        " ### ",
    ],
    "1":[
        "  #  ",
        " ##  ",
        "# #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "#####",
    ],
    "2":[
        " ### ",
        "#   #",
        "    #",
        "   # ",
        "  #  ",
        " #   ",
        "#####",
    ],
    "3":[
        " ### ",
        "#   #",
        "    #",
        " ### ",
        "    #",
        "#   #",
        " ### ",
    ],
    "4":[
        "   # ",
        "  ## ",
        " # # ",
        "#  # ",
        "#####",
        "   # ",
        "   # ",
    ],
    "5":[
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "    #",
        "#   #",
        " ### ",
    ],
    "6":[
        " ### ",
        "#   #",
        "#    ",
        "#### ",
        "#   #",
        "#   #",
        " ### ",
    ],
    "7":[
        "#####",
        "    #",
        "   # ",
        "  #  ",
        " #   ",
        "#    ",
        "#    ",
    ],
    "8":[
        " ### ",
        "#   #",
        "#   #",
        " ### ",
        "#   #",
        "#   #",
        " ### ",
    ],
    "9":[
        " ### ",
        "#   #",
        "#   #",
        " ####",
        "    #",
        "#   #",
        " ### ",
    ],
    "=":[
        "     ",
        "#####",
        "     ",
        "#####",
        "     ",
        "     ",
        "     ",
    ],
    "/":[
        "    #",
        "   # ",
        "   # ",
        "  #  ",
        " #   ",
        "#    ",
        "#    ",
    ],
    ".":[
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        " ##  ",
        " ##  ",
    ],
    ":":[
        "     ",
        " ##  ",
        " ##  ",
        "     ",
        " ##  ",
        " ##  ",
        "     ",
    ],
    " ":[
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
    ],
}
for ch, pat in {
    "A":[
        " ### ",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
    ],
    "C":[
        " ### ",
        "#   #",
        "#    ",
        "#    ",
        "#    ",
        "#   #",
        " ### ",
    ],
    "D":[
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
    ],
    "E":[
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "#    ",
        "#    ",
        "#####",
    ],
    "H":[
        "#   #",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
    ],
    "I":[
        " ### ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        " ### ",
    ],
    "L":[
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#####",
    ],
    "N":[
        "##  #",
        "##  #",
        "# # #",
        "# # #",
        "#  ##",
        "#  ##",
        "#   #",
    ],
    "O":[
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ],
    "P":[
        "#### ",
        "#   #",
        "#   #",
        "#### ",
        "#    ",
        "#    ",
        "#    ",
    ],
    "R":[
        "#### ",
        "#   #",
        "#   #",
        "#### ",
        "# #  ",
        "#  # ",
        "#   #",
    ],
    "S":[
        " ####",
        "#    ",
        "#    ",
        " ### ",
        "    #",
        "    #",
        "#### ",
    ],
    "T":[
        "#####",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ],
    "V":[
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " # # ",
        " # # ",
        "  #  ",
    ],
    "Y":[
        "#   #",
        "#   #",
        " # # ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ],
}.items():
    _GLYPHS[ch] = pat

def _draw_text(img: np.ndarray, top: int, left: int, text: str, color: Tuple[int,int,int]=(255,255,255), alpha: float=0.9, spacing: int=1) -> None:
    text = (text or "").upper()
    i = int(top)
    j = int(left)
    for ch in text:
        pat = _GLYPHS.get(ch, _GLYPHS[" "])
        for r, row in enumerate(pat):
            for c, pix in enumerate(row):
                if pix != " ":
                    _blend_px(img, i + r, j + c, color, alpha)
        j += 5 + spacing 

def _write_ppm(path: str, rgb: np.ndarray) -> None:
    assert rgb.dtype == np.uint8 and rgb.ndim == 3 and rgb.shape[2] == 3
    H, W, _ = rgb.shape
    with open(path, "wb") as f:
        f.write(f"P6\n{W} {H}\n255\n".encode("ascii"))
        f.write(rgb.tobytes())

def render(plan, env, out_ppm: str, *, show_influence: bool = True, fields=None,
           influence_opacity: float = 0.5, background: str = "biome") -> None:
    layers = _get_layers(env)
    H, W = _get_HW(env, layers)

    if background in ("auto", "biome"):
        img = _simplified_biome_bg(env, H, W).copy()
    elif background == "elevation":
        img = _elevation_bg(env, H, W).copy()
    else:
        img = np.full((H, W, 3), 12, np.uint8)

    if show_influence and fields is not None and hasattr(fields, "combined"):
        combo = fields.combined()
        if isinstance(combo, np.ndarray) and combo.size and combo.max() > 1e-9:
            inf01 = np.clip(combo.astype(np.float32) / float(combo.max()), 0.0, 1.0)
            heat = _colorize_01(inf01).astype(np.float32)
            base = img.astype(np.float32)
            a = (inf01 * float(influence_opacity))[..., None]
            img = np.clip(base * (1.0 - a) + heat * a + 0.5, 0, 255).astype(np.uint8)

    cfg = getattr(plan, "config", {}) or {}
    M = int(cfg.get("BOUNDARY_MARGIN", 0) or 0)
    if M > 0:
        _dim_rect(img, 0, 0, M, W, dim=0.85)          
        _dim_rect(img, H - M, 0, H, W, dim=0.85)    
        _dim_rect(img, 0, 0, H, M, dim=0.85)        
        _dim_rect(img, 0, W - M, H, W, dim=0.85)   

    edges = getattr(plan, "edges", []) or []
    sites = getattr(plan, "sites", []) or []
    xz_to_ij = getattr(env, "xz_to_ij", None)

    def _ij_of_idx(idx: int) -> Optional[Tuple[int, int]]:
        if not (0 <= idx < len(sites)):
            return None
        s = sites[idx]
        return xz_to_ij(*s.xz) if callable(xz_to_ij) else (int(s.xz[1]), int(s.xz[0]))

    for e in edges:
        if not (isinstance(e, (list, tuple)) and len(e) >= 2):
            continue
        a, b = int(e[0]), int(e[1])
        pa = _ij_of_idx(a); pb = _ij_of_idx(b)
        if pa is None or pb is None:
            continue
        (ia, ja), (ib, jb) = pa, pb
        _draw_line(img, ia, ja, ib, jb, BACKBONE_COLOR, alpha=0.6)

    for e in edges:
        if not (isinstance(e, (list, tuple)) and len(e) >= 3):
            continue
        a, b, kind = int(e[0]), int(e[1]), str(e[2]).lower()
        col = EDGE_COLOR.get(kind)
        if not col:
            continue
        pa = _ij_of_idx(a); pb = _ij_of_idx(b)
        if pa is None or pb is None:
            continue
        (ia, ja), (ib, jb) = pa, pb
        _draw_line(img, ia, ja, ib, jb, col, alpha=1.0)

    overlays: Dict[str, Any] = getattr(plan, "_viz_overlays", {}) or {}

    pal = overlays.get("provider_anchor_lines") or {}
    for seg in pal.get("lines_ij", []):
        (i0, j0) = seg.get("ij0", (None, None))
        (i1, j1) = seg.get("ij1", (None, None))
        if None in (i0, j0, i1, j1): continue
        _draw_line(img, int(i0), int(j0), int(i1), int(j1), OVERLAY_LINE_COLOR, alpha=float(pal.get("style", {}).get("alpha", 0.35)))

    rings = overlays.get("anchor_soft_rings") or {}
    for circ in rings.get("circles_ij", []):
        (ci, cj) = circ.get("ij", (None, None))
        r = int(circ.get("r", 0) or 0)
        if None in (ci, cj) or r <= 0: continue
        _draw_circle(img, int(ci), int(cj), r, OVERLAY_RING_COLOR, alpha=float(rings.get("style", {}).get("alpha", 0.5)))

    for s in sites:
        p = _ij_of_idx(int(s.idx))
        if p is None:
            continue
        i, j = p
        c = ROLE_COLOR.get(getattr(s, "role", ""), (240, 240, 240))
        _draw_dot(img, i, j, c, r=2)

    fr = getattr(plan, "_flows", None)
    if fr is not None:
        def _draw_flows(flist, color):
            for f in flist:
                a = float(getattr(f, "amount", 0.0))
                n = int(np.clip(round(1 + 2 * a), 1, 3)) 
                p = _ij_of_idx(int(f.src)); q = _ij_of_idx(int(f.dst))
                if p is None or q is None:
                    continue
                (i0, j0), (i1, j1) = p, q
                for _ in range(n):
                    _draw_line(img, i0, j0, i1, j1, color, alpha=1.0)

        _draw_flows(getattr(fr, "food", []),  FLOW_COLOR["food"])
        _draw_flows(getattr(fr, "jobs", []),  FLOW_COLOR["jobs"])
        _draw_flows(getattr(fr, "trade", []), FLOW_COLOR["trade"])

        hub_links = getattr(fr, "hub_links", None)
        if hub_links:
            for a_idx, h_idx, _dist in hub_links:
                pa = _ij_of_idx(int(a_idx)); ph = _ij_of_idx(int(h_idx))
                if pa is None or ph is None:
                    continue
                (i0, j0), (i1, j1) = pa, ph
                _draw_line(img, i0, j0, i1, j1, HUB_LINK_COLOR, alpha=0.9)

    hud = (overlays.get("hud") or {}).get("text", "")
    if hud:
        pad = 4
        strip_h = 7 + pad * 2
        text_left = 6
        text_top = H - strip_h - 6
        _dim_rect(img, text_top, 0, text_top + strip_h, min(W, 480), dim=0.55)
        _draw_text(img, text_top + pad, text_left, hud, color=(255,255,255), alpha=0.95, spacing=1)

    _write_ppm(out_ppm, img)

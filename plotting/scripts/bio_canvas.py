#!/usr/bin/env python3
"""Open-source vector scientific schematic engine (0-cost BioRender alternative).

Combines local open-licensed SVG icon libraries (Bioicons / NIH BioArt / custom SVGs)
with a programmatic pure-vector SVG compositor and resvg high-DPI PNG renderer.

CLI usage:
    python bio_canvas.py index
    python bio_canvas.py search "dna" --limit 15
    python bio_canvas.py categories
    python bio_canvas.py render input.svg output.png --scale 2.0
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_ICON_ROOT = Path(os.environ.get("BIO_ICONS_DIR", "~/.local/share/bio-icons")).expanduser()
INDEX_FILE_NAME = "index.json"

# BioRender-inspired Nature/Cell clean biomedical palette
PALETTE = {
    "ink": "#1E293B",
    "sub": "#475569",
    "muted": "#64748B",
    "line": "#475569",
    "border": "#CBD5E1",
    "bg": "#FFFFFF",
    "panel_bg": "#F8FAFC",
    # Semantic soft fills + saturated strokes
    "blue": ("#EAF2FB", "#2B6CB0"),
    "teal": ("#E6F4F1", "#1D7A74"),
    "amber": ("#FEF3E2", "#C06C1B"),
    "rose": ("#FCE8EC", "#B83B5E"),
    "purple": ("#F1ECFA", "#6B46C1"),
    "green": ("#EAF6EC", "#2E7D32"),
    "slate": ("#F1F5F9", "#475569"),
    "coral": ("#FDECE8", "#C84B31"),
}

LICENSE_RANK = {
    "cc-0": 0,
    "cc0": 0,
    "public-domain": 0,
    "mit": 1,
    "bsd": 1,
    "cc-by-4.0": 2,
    "cc-by-3.0": 3,
    "cc-by": 3,
    "cc-by-sa-4.0": 4,
    "cc-by-sa-3.0": 5,
    "custom": 2,
}

WIN_FONT_FILES = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/ariali.ttf",
    "C:/Windows/Fonts/arialbi.ttf",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "/mnt/c/Windows/Fonts/arial.ttf",
    "/mnt/c/Windows/Fonts/arialbd.ttf",
    "/mnt/c/Windows/Fonts/ariali.ttf",
    "/mnt/c/Windows/Fonts/arialbi.ttf",
    "/mnt/c/Windows/Fonts/msyh.ttc",
    "/mnt/c/Windows/Fonts/msyhbd.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _parse_svg_dims(svg_head: str) -> tuple[str, float, float]:
    """Extract (viewBox, width, height) from the opening <svg> tag."""
    m_tag = re.search(r"<svg\b([^>]*)>", svg_head, re.IGNORECASE | re.DOTALL)
    if not m_tag:
        return ("0 0 100 100", 100.0, 100.0)
    attrs = m_tag.group(1)

    def _num(val: str | None) -> float | None:
        if not val:
            return None
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", val)
        return float(m.group(1)) if m else None

    m_vb = re.search(r'viewBox\s*=\s*["\']([^"\']+)["\']', attrs, re.IGNORECASE)
    m_w = re.search(r'\bwidth\s*=\s*["\']([^"\']+)["\']', attrs, re.IGNORECASE)
    m_h = re.search(r'\bheight\s*=\s*["\']([^"\']+)["\']', attrs, re.IGNORECASE)
    w = _num(m_w.group(1)) if m_w else None
    h = _num(m_h.group(1)) if m_h else None

    if m_vb:
        vb = " ".join(m_vb.group(1).replace(",", " ").split())
        parts = vb.split()
        if len(parts) == 4:
            try:
                vw, vh = float(parts[2]), float(parts[3])
                if vw > 0 and vh > 0:
                    return (vb, w or vw, h or vh)
            except ValueError:
                pass
    if w and h and w > 0 and h > 0:
        return (f"0 0 {w:g} {h:g}", w, h)
    return ("0 0 100 100", 100.0, 100.0)


def build_index(icon_root: Path = DEFAULT_ICON_ROOT) -> list[dict]:
    """Scan local open-source SVG repositories and write unified index.json."""
    icon_root = Path(icon_root).expanduser()
    entries: list[dict] = []

    # 1. Bioicons (static/icons/<license>/<category>/<author>/<name>.svg)
    bio_dir = icon_root / "bioicons" / "static" / "icons"
    bio_meta_map: dict[str, dict] = {}
    bio_json = icon_root / "bioicons" / "static" / "icons.json"
    if bio_json.exists():
        try:
            raw = json.loads(bio_json.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                for item in raw:
                    fname = item.get("file", "")
                    key = f"{item.get('license','')}/{item.get('category','')}/{item.get('author','')}/{fname}".lower()
                    bio_meta_map[key] = item
        except Exception:
            pass

    if bio_dir.exists():
        for svg_path in sorted(bio_dir.rglob("*.svg")):
            rel = svg_path.relative_to(bio_dir)
            parts = rel.parts
            if len(parts) >= 4:
                lic, cat, author = parts[0], parts[1], parts[2]
                fname = parts[-1]
            elif len(parts) == 3:
                lic, cat, author, fname = parts[0], parts[1], "unknown", parts[2]
            else:
                lic, cat, author, fname = "unknown", "misc", "unknown", parts[-1]
            stem = svg_path.stem
            head = svg_path.read_text(encoding="utf-8", errors="ignore")[:4096]
            vb, w, h = _parse_svg_dims(head)

            key = f"{lic}/{cat}/{author}/{fname}".lower()
            meta = bio_meta_map.get(key, {})
            tags = meta.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip() for t in re.split(r"[,;]+", tags) if t.strip()]
            display_name = meta.get("name") or stem.replace("_", " ").replace("-", " ")
            icon_id = f"bioicons/{cat}/{stem}".lower().replace(" ", "_")

            entries.append({
                "id": icon_id,
                "name": display_name,
                "stem": stem,
                "category": cat.replace("_", " "),
                "author": author.replace("_", " "),
                "license": lic.lower(),
                "source": "Bioicons",
                "tags": tags,
                "path": str(svg_path),
                "viewBox": vb,
                "width": round(w, 2),
                "height": round(h, 2),
            })

    # 2. Custom / NIH BioArt / SciDraw user drop-in SVGs
    custom_dir = icon_root / "custom"
    if custom_dir.exists():
        for svg_path in sorted(custom_dir.rglob("*.svg")):
            rel = svg_path.relative_to(custom_dir)
            cat = rel.parts[0] if len(rel.parts) > 1 else "custom"
            stem = svg_path.stem
            head = svg_path.read_text(encoding="utf-8", errors="ignore")[:4096]
            vb, w, h = _parse_svg_dims(head)
            entries.append({
                "id": f"custom/{cat}/{stem}".lower().replace(" ", "_"),
                "name": stem.replace("_", " ").replace("-", " "),
                "stem": stem,
                "category": cat.replace("_", " "),
                "author": "custom",
                "license": "cc-0",
                "source": "Custom",
                "tags": [],
                "path": str(svg_path),
                "viewBox": vb,
                "width": round(w, 2),
                "height": round(h, 2),
            })

    # Deduplicate IDs cleanly
    seen: dict[str, int] = {}
    for e in entries:
        base = e["id"]
        if base in seen:
            seen[base] += 1
            e["id"] = f"{base}_{seen[base]}"
        else:
            seen[base] = 1

    icon_root.mkdir(parents=True, exist_ok=True)
    idx_path = icon_root / INDEX_FILE_NAME
    idx_path.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    return entries


def load_index(icon_root: Path = DEFAULT_ICON_ROOT) -> list[dict]:
    idx_path = Path(icon_root).expanduser() / INDEX_FILE_NAME
    if not idx_path.exists():
        return build_index(icon_root)
    return json.loads(idx_path.read_text(encoding="utf-8"))


def search_icons(
    query: str,
    category: str | None = None,
    limit: int = 15,
    icon_root: Path = DEFAULT_ICON_ROOT,
) -> list[dict]:
    """Rank local open-source icons by multi-token relevance and license permissiveness."""
    entries = load_index(icon_root)
    tokens = [t.lower() for t in re.split(r"[\s_\-/]+", query.strip()) if t]
    cat_filter = category.lower().strip() if category else None

    scored: list[tuple[float, dict]] = []
    for e in entries:
        if cat_filter and cat_filter not in e["category"].lower():
            continue
        name_l = e["name"].lower()
        stem_l = e["stem"].lower()
        cat_l = e["category"].lower()
        tags_l = " ".join(str(t).lower() for t in e.get("tags", []))
        hay = f"{name_l} {stem_l} {cat_l} {tags_l} {e['id']}"

        if not tokens:
            score = 1.0
        else:
            hits = 0
            score = 0.0
            for tok in tokens:
                if tok in name_l or tok in stem_l:
                    hits += 1
                    score += 10.0
                    if name_l == tok or stem_l == tok:
                        score += 15.0
                    elif name_l.startswith(tok) or stem_l.startswith(tok):
                        score += 4.0
                elif tok in tags_l:
                    hits += 1
                    score += 6.0
                elif tok in cat_l:
                    hits += 1
                    score += 3.0
                elif tok in hay:
                    hits += 1
                    score += 2.0
            if hits == 0:
                continue
            if hits == len(tokens):
                score += 12.0

        # Prefer cleaner permissive licenses (CC0/MIT) slightly on ties
        lic_pen = LICENSE_RANK.get(e["license"], 6) * 0.4
        # Slightly prefer shorter/cleaner names
        len_pen = len(name_l) * 0.03
        scored.append((score - lic_pen - len_pen, e))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [e for _, e in scored[:limit]]


def _namespace_svg_fragment(svg_text: str, prefix: str) -> tuple[str, str]:
    """Strip outer <svg> wrapper and namespace all internal IDs to prevent collisions.

    Returns (viewBox, inner_svg_markup).
    """
    # Strip XML declaration, DOCTYPE, comments, metadata, and editor-specific tags
    text = re.sub(r"<\?xml[^>]*\?>", "", svg_text, flags=re.IGNORECASE)
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"<metadata\b[^>]*>.*?</metadata>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<(?:sodipodi|inkscape|i|pgf):[A-Za-z0-9_.-]+\b[^>]*/>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(
        r"<(sodipodi|inkscape|i|pgf):([A-Za-z0-9_.-]+)\b[^>]*>.*?</\1:\2\s*>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    vb, _, _ = _parse_svg_dims(text[:4096])

    m_open = re.search(r"<svg\b[^>]*>", text, flags=re.IGNORECASE | re.DOTALL)
    m_close = re.search(r"</svg\s*>\s*$", text, flags=re.IGNORECASE | re.DOTALL)
    if not m_open or not m_close:
        return vb, ""

    inner = text[m_open.end() : m_close.start()]

    # Remove non-standard namespaced attributes (keep only xlink:* and xml:*)
    inner = re.sub(
        r'\s+(?!(?:xlink|xml):)[A-Za-z_][A-Za-z0-9_.-]*:[A-Za-z_][A-Za-z0-9_.-]*\s*=\s*(?:"[^"]*"|\'[^\']*\')',
        "",
        inner,
    )
    # Remove any leftover unknown namespaced self-closing/opening/closing tags
    inner = re.sub(r"</?(?!(?:xlink|xml):)[A-Za-z_][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+\b[^>]*>", "", inner)

    # Namespace all id="..." and references to them in O(N) single-pass regexes
    ids = set(re.findall(r'\bid\s*=\s*["\']([^"\']+)["\']', inner))
    if ids:
        inner = re.sub(
            r'(\bid\s*=\s*["\'])([^"\']+)(["\'])',
            lambda m: f"{m.group(1)}{prefix}_{m.group(2)}{m.group(3)}" if m.group(2) in ids else m.group(0),
            inner,
        )
        inner = re.sub(
            r'(url\(\s*["\']?#)([^"\')\s]+)(["\']?\s*\))',
            lambda m: f"{m.group(1)}{prefix}_{m.group(2)}{m.group(3)}" if m.group(2) in ids else m.group(0),
            inner,
        )
        inner = re.sub(
            r'((?:xlink:)?href\s*=\s*["\']#)([^"\']+)(["\'])',
            lambda m: f"{m.group(1)}{prefix}_{m.group(2)}{m.group(3)}" if m.group(2) in ids else m.group(0),
            inner,
        )

    # Namespace simple CSS classes inside <style> blocks in O(N)
    style_classes: set[str] = set()
    for sm in re.finditer(r"<style[^>]*>(.*?)</style>", inner, flags=re.IGNORECASE | re.DOTALL):
        style_classes.update(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)\b", sm.group(1)))
    if style_classes:
        def _prefix_style(m: re.Match) -> str:
            css = re.sub(
                r"\.([A-Za-z_][A-Za-z0-9_-]*)\b",
                lambda cm: f".{prefix}_{cm.group(1)}" if cm.group(1) in style_classes else cm.group(0),
                m.group(1),
            )
            return f"<style>{css}</style>"

        inner = re.sub(r"<style[^>]*>(.*?)</style>", _prefix_style, inner, flags=re.IGNORECASE | re.DOTALL)
        inner = re.sub(
            r'(\bclass\s*=\s*["\'])([^"\']+)(["\'])',
            lambda cm: f"{cm.group(1)}{' '.join(f'{prefix}_{t}' if t in style_classes else t for t in cm.group(2).split())}{cm.group(3)}",
            inner,
        )

    # Normalize xlink:href -> href for clean SVG2 while keeping xlink namespace declared at root
    return vb, inner


def _wrap_text(text: str, max_chars: int) -> list[str]:
    """Word-wrap text respecting explicit newlines and CJK double-width chars."""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        cur = ""
        cur_w = 0.0
        # Split into tokens keeping spaces for Latin while allowing CJK break
        tokens = re.findall(r"[A-Za-z0-9_./:+→←↔\-()\[\],;']+|\s+|.", para)
        for tok in tokens:
            tw = sum(1.75 if ord(ch) > 127 else 1.0 for ch in tok)
            if cur and cur_w + tw > max_chars:
                lines.append(cur.rstrip())
                cur = tok.lstrip()
                cur_w = sum(1.75 if ord(ch) > 127 else 1.0 for ch in cur)
            else:
                cur += tok
                cur_w += tw
        if cur:
            lines.append(cur.rstrip())
    return lines or [""]


def _format_rich_tspans(line: str) -> str:
    """Convert minimal <sup>..</sup> and <sub>..</sub> markup into SVG tspans."""
    parts = re.split(r"(<sup>.*?</sup>|<sub>.*?</sub>)", line)
    out = []
    for p in parts:
        if p.startswith("<sup>") and p.endswith("</sup>"):
            inner = html.escape(p[5:-6])
            out.append(f'<tspan baseline-shift="super" font-size="72%">{inner}</tspan>')
        elif p.startswith("<sub>") and p.endswith("</sub>"):
            inner = html.escape(p[5:-6])
            out.append(f'<tspan baseline-shift="sub" font-size="72%">{inner}</tspan>')
        else:
            out.append(html.escape(p))
    return "".join(out)


def render_svg_to_png(
    svg_path: str | Path,
    png_path: str | Path,
    scale: float = 2.0,
    background: str = "#FFFFFF",
) -> Path:
    """Render an SVG to high-DPI PNG via resvg-py with Windows Arial + YaHei fonts."""
    import resvg_py

    svg_path = Path(svg_path)
    png_path = Path(png_path)
    fonts = [f for f in WIN_FONT_FILES if Path(f).exists()]
    png_bytes = resvg_py.svg_to_bytes(
        svg_path=str(svg_path),
        zoom=scale,
        background=background,
        skip_system_fonts=bool(fonts),
        font_files=fonts or None,
        sans_serif_family="Arial",
        shape_rendering="geometric_precision",
        text_rendering="geometric_precision",
    )
    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.write_bytes(png_bytes)
    return png_path


def write_interactive_preview_html(svg_path: str | Path, html_path: str | Path) -> Path:
    """Create a self-contained zoom/pan/background-switch HTML preview (per svg-preview.md)."""
    svg_path = Path(svg_path).resolve()
    html_path = Path(html_path)
    svg_markup = svg_path.read_text(encoding="utf-8")
    svg_markup = re.sub(r"<\?xml[^>]*\?>", "", svg_markup).strip()
    fname = html.escape(svg_path.name)
    raw_path = json.dumps(str(svg_path))

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{fname}</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; height: 100%; overflow: hidden; font-family: Arial, "Microsoft YaHei", sans-serif; background: #f3f4f6; color: #1f2937; }}
  #bar {{
    position: fixed; top: 0; left: 0; right: 0; height: 40px; z-index: 20;
    display: flex; align-items: center; gap: 8px; padding: 0 12px;
    background: rgba(255,255,255,0.94); border-bottom: 1px solid #e5e7eb; font-size: 12px;
  }}
  #bar .name {{ font-weight: 700; margin-right: auto; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  #bar button {{
    border: 1px solid #d1d5db; background: #fff; color: #111827; border-radius: 6px;
    padding: 4px 9px; font-size: 12px; cursor: pointer;
  }}
  #bar button:hover {{ background: #f3f4f6; }}
  #pct {{ min-width: 46px; text-align: center; font-variant-numeric: tabular-nums; color: #374151; }}
  #stage {{
    position: fixed; top: 40px; left: 0; right: 0; bottom: 0; overflow: hidden;
    cursor: grab; user-select: none; background: #ffffff;
  }}
  #stage.dragging {{ cursor: grabbing; }}
  #stage.bg-check {{
    background-color: #f8fafc;
    background-image: linear-gradient(45deg, #e2e8f0 25%, transparent 25%),
      linear-gradient(-45deg, #e2e8f0 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, #e2e8f0 75%),
      linear-gradient(-45deg, transparent 75%, #e2e8f0 75%);
    background-size: 20px 20px;
    background-position: 0 0, 0 10px, 10px -10px, -10px 0;
  }}
  #stage.bg-dark {{ background: #0f172a; }}
  #wrap {{ position: absolute; top: 0; left: 0; transform-origin: 0 0; }}
  #wrap > svg {{ display: block; width: 100%; height: 100%; }}
</style>
</head>
<body>
<div id="bar">
  <span class="name">{fname}</span>
  <button id="btnOut">-</button>
  <span id="pct">100%</span>
  <button id="btnIn">+</button>
  <button id="btnFit">适应</button>
  <button id="btnOne">1:1</button>
  <button id="btnBg">背景: 白</button>
  <button id="btnCopy">复制路径</button>
</div>
<div id="stage"><div id="wrap">{svg_markup}</div></div>
<script>
const stage = document.getElementById('stage');
const wrap = document.getElementById('wrap');
const svg = wrap.querySelector('svg');
const pct = document.getElementById('pct');
const vb = svg.viewBox.baseVal;
const baseW = (vb && vb.width) ? vb.width : (parseFloat(svg.getAttribute('width')) || 1200);
const baseH = (vb && vb.height) ? vb.height : (parseFloat(svg.getAttribute('height')) || 700);
let scale = 1, tx = 0, ty = 0;

function apply() {{
  wrap.style.width = (baseW * scale) + 'px';
  wrap.style.height = (baseH * scale) + 'px';
  wrap.style.transform = `translate(${{tx}}px, ${{ty}}px)`;
  pct.textContent = Math.round(scale * 100) + '%';
}}
function fit() {{
  const r = stage.getBoundingClientRect();
  const pad = 28;
  scale = Math.min((r.width - pad * 2) / baseW, (r.height - pad * 2) / baseH);
  scale = Math.max(0.1, Math.min(scale, 4));
  tx = (r.width - baseW * scale) / 2;
  ty = (r.height - baseH * scale) / 2;
  apply();
}}
function zoomAt(factor, cx, cy) {{
  const next = Math.max(0.15, Math.min(12, scale * factor));
  const k = next / scale;
  tx = cx - (cx - tx) * k;
  ty = cy - (cy - ty) * k;
  scale = next;
  apply();
}}
stage.addEventListener('wheel', e => {{
  e.preventDefault();
  const r = stage.getBoundingClientRect();
  zoomAt(e.deltaY < 0 ? 1.14 : 1 / 1.14, e.clientX - r.left, e.clientY - r.top);
}}, {{ passive: false }});

let dragging = false, sx = 0, sy = 0, ox = 0, oy = 0;
stage.addEventListener('pointerdown', e => {{
  dragging = true; sx = e.clientX; sy = e.clientY; ox = tx; oy = ty;
  stage.classList.add('dragging'); stage.setPointerCapture(e.pointerId);
}});
stage.addEventListener('pointermove', e => {{
  if (!dragging) return;
  tx = ox + (e.clientX - sx); ty = oy + (e.clientY - sy); apply();
}});
stage.addEventListener('pointerup', () => {{ dragging = false; stage.classList.remove('dragging'); }});
stage.addEventListener('dblclick', fit);

document.getElementById('btnIn').onclick = () => {{ const r = stage.getBoundingClientRect(); zoomAt(1.25, r.width/2, r.height/2); }};
document.getElementById('btnOut').onclick = () => {{ const r = stage.getBoundingClientRect(); zoomAt(0.8, r.width/2, r.height/2); }};
document.getElementById('btnFit').onclick = fit;
document.getElementById('btnOne').onclick = () => {{
  const r = stage.getBoundingClientRect(); scale = 1;
  tx = (r.width - baseW)/2; ty = (r.height - baseH)/2; apply();
}};
const bgs = [['', '背景: 白'], ['bg-check', '背景: 棋盘格'], ['bg-dark', '背景: 深色']];
let bgi = 0;
document.getElementById('btnBg').onclick = (e) => {{
  bgi = (bgi + 1) % bgs.length;
  stage.className = bgs[bgi][0];
  e.target.textContent = bgs[bgi][1];
}};
document.getElementById('btnCopy').onclick = async (e) => {{
  try {{ await navigator.clipboard.writeText({raw_path}); e.target.textContent = '已复制'; setTimeout(()=>e.target.textContent='复制路径', 1200); }}
  catch {{ prompt('SVG 路径:', {raw_path}); }}
}};
window.addEventListener('resize', fit);
fit();
</script>
</body>
</html>
"""
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(page, encoding="utf-8")
    return html_path


@dataclass
class BioCanvas:
    """Programmatic pure-vector SVG compositor for BioRender-style scientific schematics."""

    width: int = 1280
    height: int = 760
    background: str = "#FFFFFF"
    font_family: str = 'Arial, "Microsoft YaHei", Helvetica, sans-serif'
    icon_root: Path = field(default_factory=lambda: DEFAULT_ICON_ROOT)

    def __post_init__(self) -> None:
        self._defs: list[str] = []
        self._layers: dict[str, list[str]] = {
            "bg": [],
            "panels": [],
            "structures": [],
            "icons": [],
            "arrows": [],
            "text": [],
            "overlay": [],
        }
        self._icon_seq = 0
        self._marker_cache: set[str] = set()
        self._index_cache: list[dict] | None = None
        self.used_icons: list[dict] = []

        # Subtle soft drop shadow filter (BioRender-style elevation)
        self._defs.append(
            '<filter id="softShadow" x="-8%" y="-8%" width="116%" height="120%">'
            '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.08"/>'
            "</filter>"
        )
        self._defs.append(
            '<filter id="cardShadow" x="-6%" y="-6%" width="112%" height="118%">'
            '<feDropShadow dx="0" dy="1.5" stdDeviation="2.2" flood-color="#0F172A" flood-opacity="0.06"/>'
            "</filter>"
        )

    def _index(self) -> list[dict]:
        if self._index_cache is None:
            self._index_cache = load_index(self.icon_root)
        return self._index_cache

    def _ensure_marker(self, color: str, style: str = "arrow") -> str:
        safe = re.sub(r"[^A-Za-z0-9]", "", color)
        mid = f"mk_{style}_{safe}"
        if mid in self._marker_cache:
            return mid
        self._marker_cache.add(mid)
        if style == "arrow":
            self._defs.append(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="8.2" refY="5" '
                f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                f'<path d="M 0 1.2 L 9.2 5 L 0 8.8 z" fill="{color}"/></marker>'
            )
        elif style == "bar":
            self._defs.append(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="5" refY="5" '
                f'markerWidth="7" markerHeight="7" orient="auto">'
                f'<line x1="5" y1="1" x2="5" y2="9" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/></marker>'
            )
        return mid

    def add_raw(self, svg_snippet: str, layer: str = "structures") -> None:
        self._layers[layer].append(svg_snippet)

    def title_banner(
        self,
        title: str,
        subtitle: str = "",
        y: float = 28,
        legend: Sequence[tuple[str, str]] | None = None,
    ) -> None:
        self.text(32, y + 8, title, size=21, weight="bold", color=PALETTE["ink"], anchor="start")
        if subtitle:
            self.text(32, y + 31, subtitle, size=12.5, color=PALETTE["sub"], anchor="start")
        if legend:
            # Right-aligned compact legend pills
            rx = self.width - 32
            for label, color_key in reversed(list(legend)):
                fill, stroke = PALETTE[color_key] if color_key in PALETTE else (color_key, "#475569")
                est_w = max(76, sum(11.5 if ord(ch) > 127 else 6.8 for ch in label) + 32)
                rx -= est_w
                self._layers["overlay"].append(
                    f'<rect x="{rx:.1f}" y="{y - 4:.1f}" width="{est_w:.1f}" height="24" rx="12" '
                    f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
                )
                self._layers["overlay"].append(
                    f'<circle cx="{rx + 13:.1f}" cy="{y + 8:.1f}" r="4.0" fill="{stroke}"/>'
                )
                self.text(
                    rx + 23, y + 12.2, label, size=11.0, weight="bold", color=PALETTE["ink"], anchor="start", layer="overlay"
                )
                rx -= 10

    def panel(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        label: str = "",
        title: str = "",
        theme: str = "slate",
        header_h: float = 34,
        radius: float = 12,
        dashed: bool = False,
        shadow: bool = True,
    ) -> None:
        fill, stroke = PALETTE[theme] if theme in PALETTE else ("#F8FAFC", "#CBD5E1")
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        filt = ' filter="url(#softShadow)"' if shadow else ""
        self._layers["panels"].append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius}" '
            f'fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"{dash_attr}{filt}/>'
        )
        if title or label:
            # Header strip clipped cleanly via top rounded path
            r = radius
            d = (
                f"M {x+r:.1f},{y:.1f} H {x+w-r:.1f} Q {x+w:.1f},{y:.1f} {x+w:.1f},{y+r:.1f} "
                f"V {y+header_h:.1f} H {x:.1f} V {y+r:.1f} Q {x:.1f},{y:.1f} {x+r:.1f},{y:.1f} Z"
            )
            self._layers["panels"].append(
                f'<path d="{d}" fill="{fill}" stroke="none"/>'
                f'<line x1="{x:.1f}" y1="{y+header_h:.1f}" x2="{x+w:.1f}" y2="{y+header_h:.1f}" '
                f'stroke="{stroke}" stroke-width="1" stroke-opacity="0.45"/>'
            )
            tx = x + 14
            if label:
                self._layers["panels"].append(
                    f'<rect x="{tx:.1f}" y="{y + (header_h - 22)/2:.1f}" width="22" height="22" rx="6" fill="{stroke}"/>'
                )
                self.text(tx + 11, y + header_h / 2 + 4.5, label, size=13, weight="bold", color="#FFFFFF", anchor="middle")
                tx += 30
            if title:
                self.text(tx, y + header_h / 2 + 4.5, title, size=13.5, weight="bold", color=PALETTE["ink"], anchor="start")

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str = "",
        subtitle: str = "",
        theme: str = "blue",
        radius: float = 10,
        step_num: str | None = None,
        fill_override: str | None = None,
        title_y_offset: float = 22,
        shadow: bool = True,
    ) -> None:
        fill, stroke = PALETTE[theme] if theme in PALETTE else ("#F8FAFC", "#64748B")
        fc = fill_override or fill
        filt = ' filter="url(#cardShadow)"' if shadow else ""
        self._layers["structures"].append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius}" '
            f'fill="{fc}" stroke="{stroke}" stroke-width="1.4"{filt}/>'
        )
        if step_num is not None:
            cx, cy = x + 15, y + 17
            self._layers["overlay"].append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9.5" fill="{stroke}"/>'
            )
            self.text(cx, cy + 3.6, str(step_num), size=10.5, weight="bold", color="#FFFFFF", anchor="middle", layer="overlay")
        if title:
            tx = (x + w / 2 + 10) if step_num is not None else (x + w / 2)
            t_size = 11.8 if step_num is not None else 12.5
            self.text(tx, y + title_y_offset, title, size=t_size, weight="bold", color=PALETTE["ink"], anchor="middle")
        if subtitle:
            self.text(
                x + w / 2,
                y + title_y_offset + 16,
                subtitle,
                size=10.5,
                color=PALETTE["sub"],
                anchor="middle",
                max_chars=max(16, int(w / 6.8)),
            )

    def pill(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        theme: str = "slate",
        font_size: float = 10.5,
        bold: bool = True,
        layer: str = "overlay",
    ) -> None:
        fill, stroke = PALETTE[theme] if theme in PALETTE else ("#F1F5F9", "#475569")
        r = h / 2.0
        self._layers[layer].append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
        )
        self.text(
            x + w / 2,
            y + h / 2 + font_size * 0.35,
            label,
            size=font_size,
            weight="bold" if bold else "normal",
            color=stroke if theme != "slate" else PALETTE["ink"],
            anchor="middle",
            layer=layer,
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        size: float = 12,
        weight: str = "normal",
        color: str = "#1E293B",
        anchor: str = "middle",
        max_chars: int | None = None,
        line_height: float = 1.28,
        italic: bool = False,
        layer: str = "text",
    ) -> None:
        lines = _wrap_text(s, max_chars) if max_chars else s.split("\n")
        style_attr = ' font-style="italic"' if italic else ""
        if len(lines) == 1:
            body = _format_rich_tspans(lines[0])
            self._layers[layer].append(
                f'<text x="{x:.1f}" y="{y:.1f}" font-family=\'{self.font_family}\' '
                f'font-size="{size}" font-weight="{weight}" fill="{color}" '
                f'text-anchor="{anchor}"{style_attr}>{body}</text>'
            )
            return
        dy = size * line_height
        spans = []
        for idx, line in enumerate(lines):
            body = _format_rich_tspans(line)
            if idx == 0:
                spans.append(f'<tspan x="{x:.1f}" dy="0">{body}</tspan>')
            else:
                spans.append(f'<tspan x="{x:.1f}" dy="{dy:.1f}">{body}</tspan>')
        self._layers[layer].append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family=\'{self.font_family}\' '
            f'font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}"{style_attr}>{"".join(spans)}</text>'
        )

    def arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = "#475569",
        width: float = 2.0,
        dashed: bool = False,
        end: str = "arrow",
        start: str | None = None,
        label: str = "",
        label_dy: float = -8,
    ) -> None:
        m_end = f' marker-end="url(#{self._ensure_marker(color, end)})"' if end else ""
        m_start = f' marker-start="url(#{self._ensure_marker(color, start)})"' if start else ""
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        self._layers["arrows"].append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"{dash}{m_start}{m_end}/>'
        )
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + label_dy
            self._label_chip(mx, my, label, color)

    def curved_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        curve: float = -0.22,
        color: str = "#475569",
        width: float = 2.0,
        dashed: bool = False,
        end: str = "arrow",
        label: str = "",
    ) -> None:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        cx = mx - dy * curve
        cy = my + dx * curve
        m_end = f' marker-end="url(#{self._ensure_marker(color, end)})"' if end else ""
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        self._layers["arrows"].append(
            f'<path d="M {x1:.1f},{y1:.1f} Q {cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"{dash}{m_end}/>'
        )
        if label:
            lx = 0.25 * x1 + 0.5 * cx + 0.25 * x2
            ly = 0.25 * y1 + 0.5 * cy + 0.25 * y2 - 6
            self._label_chip(lx, ly, label, color)

    def poly_arrow(
        self,
        pts: Sequence[tuple[float, float]],
        color: str = "#475569",
        width: float = 2.0,
        dashed: bool = False,
        end: str = "arrow",
        radius: float = 8.0,
        label: str = "",
        label_pos: tuple[float, float] | None = None,
    ) -> None:
        if len(pts) < 2:
            return
        d_parts = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
        for i in range(1, len(pts) - 1):
            p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
            v1 = (p1[0] - p0[0], p1[1] - p0[1])
            v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            r = min(radius, l1 / 2.5, l2 / 2.5) if l1 > 0 and l2 > 0 else 0
            if r > 0.5:
                a = (p1[0] - v1[0] / l1 * r, p1[1] - v1[1] / l1 * r)
                b = (p1[0] + v2[0] / l2 * r, p1[1] + v2[1] / l2 * r)
                d_parts.append(f"L {a[0]:.1f},{a[1]:.1f} Q {p1[0]:.1f},{p1[1]:.1f} {b[0]:.1f},{b[1]:.1f}")
            else:
                d_parts.append(f"L {p1[0]:.1f},{p1[1]:.1f}")
        d_parts.append(f"L {pts[-1][0]:.1f},{pts[-1][1]:.1f}")
        m_end = f' marker-end="url(#{self._ensure_marker(color, end)})"' if end else ""
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        self._layers["arrows"].append(
            f'<path d="{" ".join(d_parts)}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"{dash}{m_end}/>'
        )
        if label:
            lx, ly = label_pos if label_pos else pts[len(pts) // 2]
            self._label_chip(lx, ly, label, color)

    def _label_chip(self, cx: float, cy: float, label: str, color: str) -> None:
        w = max(36, sum(10.5 if ord(c) > 127 else 6.2 for c in label) + 14)
        h = 18
        self._layers["overlay"].append(
            f'<rect x="{cx - w/2:.1f}" y="{cy - h/2:.1f}" width="{w:.1f}" height="{h}" rx="9" '
            f'fill="#FFFFFF" stroke="{color}" stroke-width="1" stroke-opacity="0.5"/>'
        )
        self.text(cx, cy + 3.6, label, size=10, weight="bold", color=color, anchor="middle", layer="overlay")

    def place_icon(
        self,
        icon_ref: str,
        x: float,
        y: float,
        w: float,
        h: float,
        flip_x: bool = False,
        rotate: float = 0.0,
        opacity: float = 1.0,
        layer: str = "icons",
    ) -> dict | None:
        """Embed a real open-source SVG icon losslessly by ID, search query, or file path."""
        entry: dict | None = None
        p = Path(icon_ref)
        if p.exists() and p.suffix.lower() == ".svg":
            svg_path = p
            entry = {
                "id": p.stem,
                "name": p.stem.replace("_", " "),
                "author": "local",
                "license": "custom",
                "source": "Local SVG",
                "path": str(p),
            }
        else:
            idx = self._index()
            for e in idx:
                if e["id"] == icon_ref.lower() or e["stem"].lower() == icon_ref.lower():
                    entry = e
                    break
            if entry is None:
                hits = search_icons(icon_ref, limit=1, icon_root=self.icon_root)
                if hits:
                    entry = hits[0]
            if entry is None:
                raise FileNotFoundError(f"Icon not found in local library: {icon_ref!r}")
            svg_path = Path(entry["path"])

        self._icon_seq += 1
        prefix = f"ic{self._icon_seq}"
        vb, inner = _namespace_svg_fragment(svg_path.read_text(encoding="utf-8", errors="ignore"), prefix)
        if not inner.strip():
            return entry

        # Record for attribution
        if all(u["path"] != entry["path"] for u in self.used_icons):
            self.used_icons.append(entry)

        transforms: list[str] = []
        cx, cy = x + w / 2, y + h / 2
        if rotate:
            transforms.append(f"rotate({rotate:.1f} {cx:.1f} {cy:.1f})")
        if flip_x:
            transforms.append(f"translate({2 * cx:.1f} 0) scale(-1 1)")
        t_attr = f' transform="{" ".join(transforms)}"' if transforms else ""
        op_attr = f' opacity="{opacity:.2f}"' if opacity < 0.999 else ""

        snippet = (
            f'<g{t_attr}{op_attr}>'
            f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'viewBox="{vb}" preserveAspectRatio="xMidYMid meet">{inner}</svg>'
            f"</g>"
        )
        self._layers[layer].append(snippet)
        return entry

    def dna_fragments_glyph(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        damaged: bool = True,
        udg_repaired: bool = False,
        layer: str = "icons",
    ) -> None:
        """Draw crisp BioRender-style short ancient DNA double-stranded fragments with optional 5' C->T deamination."""
        rows = 4
        row_gap = h / (rows + 0.5)
        parts = [f'<g id="dna_frags_{self._icon_seq}">']
        self._icon_seq += 1
        specs = [
            (0.04, 0.52),
            (0.28, 0.96),
            (0.08, 0.70),
            (0.36, 0.92),
        ]
        for i, (f0, f1) in enumerate(specs):
            ry = y + (i + 0.6) * row_gap
            x0, x1 = x + f0 * w, x + f1 * w
            # Top & bottom strands
            parts.append(
                f'<line x1="{x0:.1f}" y1="{ry-3:.1f}" x2="{x1:.1f}" y2="{ry-3:.1f}" '
                f'stroke="#2B6CB0" stroke-width="2.2" stroke-linecap="round"/>'
            )
            parts.append(
                f'<line x1="{x0+6:.1f}" y1="{ry+3:.1f}" x2="{x1-6:.1f}" y2="{ry+3:.1f}" '
                f'stroke="#319795" stroke-width="2.2" stroke-linecap="round"/>'
            )
            # Base-pair rungs
            bx = x0 + 9
            while bx < x1 - 8:
                parts.append(
                    f'<line x1="{bx:.1f}" y1="{ry-2.5:.1f}" x2="{bx:.1f}" y2="{ry+2.5:.1f}" '
                    f'stroke="#94A3B8" stroke-width="1"/>'
                )
                bx += 7
            # 5' / 3' single-strand overhang deamination markers (C->U/T)
            if damaged and not udg_repaired:
                parts.append(f'<circle cx="{x0+2:.1f}" cy="{ry-3:.1f}" r="3.4" fill="#E53E3E" stroke="#FFFFFF" stroke-width="0.9"/>')
                parts.append(f'<circle cx="{x1-2:.1f}" cy="{ry-3:.1f}" r="3.4" fill="#E53E3E" stroke="#FFFFFF" stroke-width="0.9"/>')
            elif udg_repaired:
                # UDG-half keeps terminal 1-2 bp damage for authentication, removes internal U
                parts.append(f'<circle cx="{x0+2:.1f}" cy="{ry-3:.1f}" r="3.0" fill="#DD6B20" stroke="#FFFFFF" stroke-width="0.9"/>')
                parts.append(f'<circle cx="{(x0+x1)/2:.1f}" cy="{ry-3:.1f}" r="2.6" fill="#2F855A" stroke="#FFFFFF" stroke-width="0.8"/>')
        parts.append("</g>")
        self._layers[layer].append("".join(parts))

    def lipid_bilayer(
        self,
        x: float,
        y: float,
        w: float,
        head_r: float = 4.2,
        tail_len: float = 9.0,
        head_color: str = "#D97706",
        tail_color: str = "#F59E0B",
        layer: str = "structures",
    ) -> None:
        """Draw a crisp horizontal phospholipid bilayer strip."""
        step = head_r * 2.25
        n = max(2, int(w / step))
        parts = ['<g opacity="0.92">']
        for i in range(n):
            cx = x + head_r + i * step
            y_top = y
            y_bot = y + 2 * (head_r + tail_len)
            parts.append(
                f'<line x1="{cx-1.4:.1f}" y1="{y_top+head_r:.1f}" x2="{cx-1.4:.1f}" y2="{y_top+head_r+tail_len-1:.1f}" '
                f'stroke="{tail_color}" stroke-width="1.2"/>'
                f'<line x1="{cx+1.4:.1f}" y1="{y_top+head_r:.1f}" x2="{cx+1.4:.1f}" y2="{y_top+head_r+tail_len-1:.1f}" '
                f'stroke="{tail_color}" stroke-width="1.2"/>'
                f'<circle cx="{cx:.1f}" cy="{y_top:.1f}" r="{head_r}" fill="{head_color}"/>'
                f'<line x1="{cx-1.4:.1f}" y1="{y_bot-head_r:.1f}" x2="{cx-1.4:.1f}" y2="{y_bot-head_r-tail_len+1:.1f}" '
                f'stroke="{tail_color}" stroke-width="1.2"/>'
                f'<line x1="{cx+1.4:.1f}" y1="{y_bot-head_r:.1f}" x2="{cx+1.4:.1f}" y2="{y_bot-head_r-tail_len+1:.1f}" '
                f'stroke="{tail_color}" stroke-width="1.2"/>'
                f'<circle cx="{cx:.1f}" cy="{y_bot:.1f}" r="{head_r}" fill="{head_color}"/>'
            )
        parts.append("</g>")
        self._layers[layer].append("".join(parts))

    def build_credits_text(self) -> str:
        if not self.used_icons:
            return "All graphic primitives generated programmatically (CC0 / public domain).\n"
        lines = ["Open-source SVG Icon Attribution (safe for academic publication):", ""]
        for u in self.used_icons:
            lines.append(
                f"- {u['name']} | Author: {u['author']} | License: {u['license'].upper()} | Source: {u['source']} ({u['id']})"
            )
        return "\n".join(lines) + "\n"

    def to_svg(self) -> str:
        body_parts: list[str] = [
            f'<rect x="0" y="0" width="{self.width}" height="{self.height}" fill="{self.background}"/>'
        ]
        for layer_name in ("bg", "panels", "structures", "icons", "arrows", "text", "overlay"):
            items = self._layers[layer_name]
            if items:
                body_parts.append(f'<g id="layer-{layer_name}">\n' + "\n".join(items) + "\n</g>")

        defs_block = "<defs>\n" + "\n".join(self._defs) + "\n</defs>"
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}">\n'
            f"{defs_block}\n"
            + "\n".join(body_parts)
            + "\n</svg>\n"
        )

    def save(
        self,
        svg_out: str | Path,
        render_png: bool = True,
        png_scale: float = 2.0,
        preview_html: str | Path | None = None,
        write_credits: bool = True,
    ) -> dict[str, Path]:
        svg_path = Path(svg_out)
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(self.to_svg(), encoding="utf-8")
        out: dict[str, Path] = {"svg": svg_path}

        if write_credits:
            cred_path = svg_path.with_suffix(".credits.txt")
            cred_path.write_text(self.build_credits_text(), encoding="utf-8")
            out["credits"] = cred_path

        if render_png:
            png_path = svg_path.with_suffix(".png")
            render_svg_to_png(svg_path, png_path, scale=png_scale, background=self.background)
            out["png"] = png_path

        if preview_html:
            out["html"] = write_interactive_preview_html(svg_path, preview_html)

        return out


def _cli() -> int:
    parser = argparse.ArgumentParser(description="Local open-source BioRender-style SVG icon index & renderer")
    parser.add_argument("--root", type=Path, default=DEFAULT_ICON_ROOT, help="Local icon library directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("index", help="Build/rebuild local icon index.json")

    p_search = sub.add_parser("search", help="Search local open-source SVG icons")
    p_search.add_argument("query", nargs="*", default=[""])
    p_search.add_argument("--category", "-c", default=None)
    p_search.add_argument("--limit", "-n", type=int, default=15)

    sub.add_parser("categories", help="List icon categories and counts")

    p_render = sub.add_parser("render", help="Render SVG to high-DPI PNG via resvg-py")
    p_render.add_argument("svg", type=Path)
    p_render.add_argument("png", type=Path)
    p_render.add_argument("--scale", type=float, default=2.0)

    args = parser.parse_args()
    if args.cmd == "index":
        entries = build_index(args.root)
        print(f"Indexed {len(entries)} SVG icons -> {args.root / INDEX_FILE_NAME}")
        return 0
    if args.cmd == "categories":
        entries = load_index(args.root)
        counts: dict[str, int] = {}
        for e in entries:
            counts[e["category"]] = counts.get(e["category"], 0) + 1
        for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"{v:4d}  {k}")
        return 0
    if args.cmd == "search":
        q = " ".join(args.query)
        hits = search_icons(q, category=args.category, limit=args.limit, icon_root=args.root)
        for h in hits:
            print(f"{h['id']:48s} | {h['license']:10s} | {h['category']:22s} | {h['name']}")
        print(f"({len(hits)} results)")
        return 0
    if args.cmd == "render":
        out = render_svg_to_png(args.svg, args.png, scale=args.scale)
        print(f"Rendered -> {out}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(_cli())

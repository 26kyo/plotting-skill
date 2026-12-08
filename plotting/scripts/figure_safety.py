#!/usr/bin/env python3
"""Numerical, typography, and pixel-level anti-overlap safety helpers for Python publication figures."""

from __future__ import annotations

import os
from typing import Any

import numpy as np


DEFAULT_ARIAL_FONT_PATHS: tuple[str, ...] = (
    # Windows
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/ariali.ttf",
    "C:/Windows/Fonts/arialbi.ttf",
    # WSL (Windows fonts mounted under /mnt/c)
    "/mnt/c/Windows/Fonts/arial.ttf",
    "/mnt/c/Windows/Fonts/arialbd.ttf",
    "/mnt/c/Windows/Fonts/ariali.ttf",
    "/mnt/c/Windows/Fonts/arialbi.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
    "/Library/Fonts/Arial.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/Library/Fonts/Arial Italic.ttf",
    "/Library/Fonts/Arial Bold Italic.ttf",
    # Linux (msttcorefonts / Liberation Sans metric-compatible fallback)
    "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Italic.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold_Italic.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
)


def register_arial(font_paths: tuple[str, ...] | list[str] | None = None) -> list[str]:
    """Register Arial (or metric-compatible Liberation Sans) fonts across OSes when available."""
    from matplotlib import font_manager

    candidates = DEFAULT_ARIAL_FONT_PATHS if font_paths is None else font_paths
    loaded: list[str] = []
    seen: set[str] = set()
    for fp in candidates:
        if fp in seen:
            continue
        seen.add(fp)
        if os.path.exists(fp):
            font_manager.fontManager.addfont(fp)
            loaded.append(fp)
    return loaded


def interp_monotone(target: Any, xp: Any, fp: Any) -> Any:
    """Interpolate on a strictly monotone grid without silent direction errors.

    ``numpy.interp`` requires increasing ``xp``. This helper accepts a strictly
    increasing or decreasing grid, reverses decreasing ``xp`` and ``fp``
    together, and rejects duplicate/non-monotone coordinates.
    """
    xp_array = np.asarray(xp, dtype=float)
    fp_array = np.asarray(fp, dtype=float)
    if xp_array.ndim != 1 or fp_array.ndim != 1 or xp_array.size != fp_array.size:
        raise ValueError("xp and fp must be one-dimensional arrays of equal length")
    if xp_array.size < 2:
        raise ValueError("at least two interpolation points are required")
    if not np.all(np.isfinite(xp_array)) or not np.all(np.isfinite(fp_array)):
        raise ValueError("xp and fp must contain only finite values")
    differences = np.diff(xp_array)
    if np.all(differences > 0):
        ordered_xp, ordered_fp = xp_array, fp_array
    elif np.all(differences < 0):
        ordered_xp, ordered_fp = xp_array[::-1], fp_array[::-1]
    else:
        raise ValueError("xp must be strictly monotone; duplicates or direction changes are unsafe")
    return np.interp(target, ordered_xp, ordered_fp)


def label_y_above(values: Any, spread: Any | None = None, pad_fraction: float = 0.04) -> float:
    """Return a data-driven label y-position above values and optional spread."""
    centers = np.asarray(values, dtype=float)
    if centers.size == 0 or not np.all(np.isfinite(centers)):
        raise ValueError("values must contain at least one finite value")
    upper = centers if spread is None else centers + np.asarray(spread, dtype=float)
    if not np.all(np.isfinite(upper)):
        raise ValueError("spread must contain only finite values")
    data_min = float(np.min(centers))
    data_max = float(np.max(upper))
    scale = max(data_max - data_min, abs(data_max), 1.0)
    return data_max + max(0.0, pad_fraction) * scale


def set_headroom(
    ax: Any,
    values: Any,
    spread: Any | None = None,
    top_frac: float = 0.22,
    bottom_frac: float = 0.05,
    bottom_zero: bool = False,
) -> tuple[float, float]:
    """Expand y-limits to reserve clean top headroom for p-values/stats boxes.

    Returns ``(band_low, band_high)`` marking the reserved empty label band.
    """
    centers = np.asarray(values, dtype=float)
    finite = centers[np.isfinite(centers)]
    if finite.size == 0:
        raise ValueError("values must contain at least one finite value")
    if spread is not None:
        sp = np.asarray(spread, dtype=float)
        upper = float(np.nanmax(centers + sp))
        lower = float(np.nanmin(centers - sp))
    else:
        upper = float(np.max(finite))
        lower = float(np.min(finite))
    ymin = 0.0 if bottom_zero else lower - max(upper - lower, abs(upper), 1.0) * bottom_frac
    span = max(upper - ymin, abs(upper), 1.0)
    ymax = upper + span * max(0.05, top_frac)
    ax.set_ylim(ymin, ymax)
    return (upper + span * 0.04, ymax - span * 0.02)


def _bbox_overlap_area(b1: Any, b2: Any, pad: float = 0.0) -> float:
    x0 = max(b1.x0 - pad, b2.x0 - pad)
    y0 = max(b1.y0 - pad, b2.y0 - pad)
    x1 = min(b1.x1 + pad, b2.x1 + pad)
    y1 = min(b1.y1 + pad, b2.y1 + pad)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return float((x1 - x0) * (y1 - y0))


def _short(text: str, limit: int = 36) -> str:
    clean = " ".join(text.split())
    return clean if len(clean) <= limit else clean[: limit - 3] + "..."


def check_figure_overlaps(
    fig: Any,
    pad_px: float = 1.5,
    check_data: bool = True,
    check_clip: bool = True,
    check_nodes: bool = False,
    data_hit_threshold: int = 1,
    raise_on_error: bool = False,
) -> list[dict[str, Any]]:
    """Inspect rendered pixel bounding boxes for text, legend, data, and flowchart collisions.

    Call right before ``fig.savefig(...)``. Returns a list of collision dicts
    (empty list means clean pass). Set ``raise_on_error=True`` to enforce a hard gate.
    """
    from matplotlib.patches import FancyBboxPatch
    from matplotlib.text import Annotation

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_bbox = fig.bbox
    issues: list[dict[str, Any]] = []

    # Collect global figure legends
    fig_legends = []
    for leg in getattr(fig, "legends", []):
        if leg.get_visible():
            fig_legends.append(("fig.legend", leg.get_window_extent(renderer)))

    for ax_idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        ax_tag = f"ax[{ax_idx}]"
        ax_bbox = ax.get_window_extent(renderer)

        # 1. Gather visible text artists inside axes (explicit texts + annotations)
        texts: list[tuple[str, Any, Any, bool]] = []
        for t in list(ax.texts):
            if not t.get_visible():
                continue
            raw = t.get_text().strip()
            if not raw:
                continue
            bb = t.get_window_extent(renderer)
            if bb.width <= 0 or bb.height <= 0:
                continue
            is_panel_lbl = len(raw) <= 2 and raw.isalpha() and (bb.x0 < ax_bbox.x0 or bb.y1 > ax_bbox.y1)
            texts.append((_short(raw), t, bb, is_panel_lbl))

        # Include visible title for text-vs-title checks
        title_text = ax.title.get_text().strip()
        title_bb = ax.title.get_window_extent(renderer) if (title_text and ax.title.get_visible()) else None

        # 2. TEXT-TEXT pairwise collisions
        for i in range(len(texts)):
            n1, t1, b1, p1 = texts[i]
            for j in range(i + 1, len(texts)):
                n2, t2, b2, p2 = texts[j]
                if p1 and p2:
                    continue
                area = _bbox_overlap_area(b1, b2, pad=pad_px)
                if area > 0:
                    issues.append({
                        "kind": "TEXT-TEXT",
                        "axes": ax_tag,
                        "a": n1,
                        "b": n2,
                        "overlap_px2": round(area, 1),
                    })
            if title_bb is not None and not p1:
                area = _bbox_overlap_area(b1, title_bb, pad=pad_px)
                if area > 0:
                    issues.append({
                        "kind": "TEXT-TITLE",
                        "axes": ax_tag,
                        "a": n1,
                        "b": _short(title_text),
                        "overlap_px2": round(area, 1),
                    })

        # 3. TEXT-LEGEND collisions (axes legend + figure legends)
        legends = list(fig_legends)
        ax_leg = ax.get_legend()
        if ax_leg is not None and ax_leg.get_visible():
            legends.append((f"{ax_tag}.legend", ax_leg.get_window_extent(renderer)))
        for name, _, bb, is_panel_lbl in texts:
            if is_panel_lbl:
                continue
            for leg_name, lbb in legends:
                area = _bbox_overlap_area(bb, lbb, pad=pad_px)
                if area > 0:
                    issues.append({
                        "kind": "TEXT-LEGEND",
                        "axes": ax_tag,
                        "a": name,
                        "b": leg_name,
                        "overlap_px2": round(area, 1),
                    })

        # 4. TEXT-CLIP (annotation overflowing its axes frame or figure canvas)
        if check_clip:
            for name, artist, bb, is_panel_lbl in texts:
                if is_panel_lbl:
                    continue
                if bb.x0 < fig_bbox.x0 - 1 or bb.x1 > fig_bbox.x1 + 1 or bb.y0 < fig_bbox.y0 - 1 or bb.y1 > fig_bbox.y1 + 1:
                    issues.append({
                        "kind": "TEXT-FIG-CLIP",
                        "axes": ax_tag,
                        "a": name,
                        "detail": "extends outside figure canvas",
                    })
                elif ax.axison and isinstance(artist, Annotation):
                    if bb.x0 < ax_bbox.x0 - 2 or bb.x1 > ax_bbox.x1 + 2 or bb.y0 < ax_bbox.y0 - 2 or bb.y1 > ax_bbox.y1 + 2:
                        issues.append({
                            "kind": "TEXT-AX-CLIP",
                            "axes": ax_tag,
                            "a": name,
                            "detail": "annotation extends outside axes frame",
                        })

        # 5. TEXT-DATA (callouts / annotations colliding with scatter point clouds)
        if check_data and ax.axison and ax.collections:
            pts_list = []
            for coll in ax.collections:
                if not coll.get_visible():
                    continue
                offsets = coll.get_offsets()
                if offsets is None or len(offsets) == 0:
                    continue
                arr = np.asarray(offsets, dtype=float)
                if arr.ndim == 2 and arr.shape[1] == 2:
                    finite_mask = np.all(np.isfinite(arr), axis=1)
                    if np.any(finite_mask):
                        disp = coll.get_offset_transform().transform(arr[finite_mask])
                        pts_list.append(disp)
            if pts_list:
                all_pts = np.vstack(pts_list)
                for name, artist, bb, is_panel_lbl in texts:
                    if is_panel_lbl or not isinstance(artist, Annotation):
                        continue
                    inside = (
                        (all_pts[:, 0] >= bb.x0 - pad_px)
                        & (all_pts[:, 0] <= bb.x1 + pad_px)
                        & (all_pts[:, 1] >= bb.y0 - pad_px)
                        & (all_pts[:, 1] <= bb.y1 + pad_px)
                    )
                    hits = int(np.sum(inside))
                    if hits >= data_hit_threshold:
                        issues.append({
                            "kind": "TEXT-DATA",
                            "axes": ax_tag,
                            "a": name,
                            "hits": hits,
                        })

        # 6. Flowchart NODE-NODE collisions (FancyBboxPatch on ax.axis('off') diagrams)
        if check_nodes or not ax.axison:
            nodes = []
            for p_idx, patch in enumerate(ax.patches):
                if isinstance(patch, FancyBboxPatch) and patch.get_visible():
                    nodes.append((f"node[{p_idx}]", patch.get_window_extent(renderer)))
            for i in range(len(nodes)):
                for j in range(i + 1, len(nodes)):
                    area = _bbox_overlap_area(nodes[i][1], nodes[j][1], pad=0.0)
                    if area > 1.0:
                        issues.append({
                            "kind": "NODE-NODE",
                            "axes": ax_tag,
                            "a": nodes[i][0],
                            "b": nodes[j][0],
                            "overlap_px2": round(area, 1),
                        })

    if raise_on_error and issues:
        lines = [f"Overlap gate failed ({len(issues)} issue(s)):"]
        for item in issues:
            lines.append("  - " + ", ".join(f"{k}={v}" for k, v in item.items()))
        raise RuntimeError("\n".join(lines))
    return issues


__all__ = [
    "register_arial",
    "interp_monotone",
    "label_y_above",
    "set_headroom",
    "check_figure_overlaps",
]

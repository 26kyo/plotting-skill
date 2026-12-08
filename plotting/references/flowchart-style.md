# Vector Flowchart & Architecture Diagram Style Guide

Use this specification for all publication-grade vector flowcharts, model architectures, computational pipelines, and experimental schematics drawn in Python/matplotlib (editable SVG/PDF output, zero AI-raster artifacts).

## 1. Visual Aesthetic & Semantic Color-Coding Principles

- **Clean flat vector look**: Pure white canvas (`#FFFFFF`), `ax.axis("off")`, restrained `1.0–1.25 pt` colored outlines over low-saturation NMI/Nature pastel fills—no heavy drop shadows, no gradients, no 3D bevels, no high-saturation web-UI colors that distract from hierarchy.
- **Semantic Color Coding & Legend Rule (Mandatory)**:
  - Color MUST encode **one clear semantic axis** (such as compute tier/ownership: **GPU Neural Model** vs **Local CPU Deterministic Engine** vs **Human Review / Role-Isolated Gate** vs **Downstream Loop Output**), never arbitrary decorative variety per box.
  - Include a compact horizontal **color-key legend strip** at the top of the diagram whenever color encodes compute tier, modality, or ownership, and never place nodes from two different compute tiers under the same fill color (split mixed steps into adjacent nodes).
- **Presentation Content & Role Clarity**:
  - Every model or module node MUST state **what it is and its concrete responsibility** (never bare model names without role).
  - Use **editorial typographic hierarchy** inside nodes when space permits: bold `#272727` (`C_INK`) for the node heading line and regular `#4D4D4D` (`C_SUB`) for descriptive role lines.
  - For final presentation, talk, slide, or paper architecture figures, **omit internal engineering progress labels** (`P0/P1/P2`, `TODO`, `WIP`, sprint tags) unless the user explicitly asks for a roadmap or milestone view.
- **Nature / NMI Low-Saturation Pastel Palette**:
  ```python
  C_INK  = "#272727"  # Nature neutral_black (primary titles & node headings)
  C_SUB  = "#4D4D4D"  # Nature neutral_dark (secondary node role lines & captions)
  C_LINE = "#606060"  # NMI neutral_dark (muted orthogonal connectors, lw=0.95)
  FLOW_PAL = {
      "input":      ("#F2F2F4", "#606060"),  # pale warm gray / neutral_dark (generic IO)
      "gpu_llm":    ("#E4E6F2", "#484878"),  # NMI lilac-slate fill / baseline_dark indigo stroke
      "local_cpu":  ("#E0EFEA", "#3D7A6E"),  # Nature pale sage-aqua fill / muted teal-sage stroke
      "human_out":  ("#F5E8DC", "#B66A42"),  # NMI pale sand-peach fill / muted terracotta stroke
      "teach_loop": ("#F0DEE5", "#9A4D75"),  # NMI pale rose fill / muted plum-mauve stroke
      "alert":      ("#F6CFCB", "#B64342"),  # Nature red_1 fill / red_strong stroke
  }
  ```
- **Typography & CJK+ASCII Hybrid Fonts**:
  - For English-only figures, call `figure_safety.register_arial()` (auto-detects Arial across Windows, WSL, macOS, and Linux, with `Liberation Sans` / `DejaVu Sans` fallback).
  - For Chinese or bilingual flowcharts, register a local CJK sans-serif font (`Microsoft YaHei` on Windows/WSL, `PingFang SC` on macOS, or `Noto Sans CJK SC` on Linux) **ahead of `Arial`** in `font.sans-serif` (keep `"Arial"` in the fallback list so static font checks pass) to eliminate missing-glyph tofu warnings while preserving clean TrueType embedding (`svg.fonttype = "none"`, `pdf.fonttype = 42`).
  - Keep all node/legend text `>= 5.5 pt` (headers `8.0–8.5 pt`, `linespacing=1.22–1.28`), ensuring `audit_pdf_text.py --min-pt 5` passes cleanly.
- **Shape Hierarchy**:
  - Standard processing modules: rounded rectangle (`FancyBboxPatch`, `boxstyle="round,pad=0.0,rounding_size=0.16"`, `linewidth=1.25`).
  - Start / End / Feedback endpoints: stadium pill (`pill=True` → `rounding_size = h / 2.0`).
  - Merge / Addition junctions: circle (`Circle((cx, cy), r=0.20)`) with bold `+` / `×` centered at `zorder=5`.
  - Embedded micro-glyphs (optional): minimal vector icons (waveforms, dot lattices, mini bar plots) placed mathematically inside or directly beneath a node with `>= 0.12` clearance.

## 2. Zero-Overlap Coordinate Algebra & Orthogonal Routing

1. **Aspect-matched canvas**: Match `figsize=(W_in, H_in)` ratio to `(xlim_span, ylim_span)` so `1.0` data unit is visually isotropic (circles stay round, rounding radii never distort).
2. **Row-center layout**: Define explicit horizontal tracks (`y1c`, `y2c`, inter-row channel `mid_y`, bottom feedback track `by`) and compute box bottom `y = yc - h / 2`. Never eyeball arbitrary floating coordinates.
3. **Minimum gutters**:
   - Horizontal gap between adjacent nodes: `>= 0.48` units (wider `>= 0.75` if a skip branch taps off between them).
   - Vertical gap between node edge and return/skip channel: `>= 0.45` units; place channel label `>= 0.20` units outside the channel line so it never crosses the line.
4. **Strictly orthogonal arrows**:
   - Straight connectors: `FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=5.0,head_width=2.8", shrinkA=0, shrinkB=0, joinstyle="round", capstyle="round")`.
   - Multi-segment / wrap-around / skip / feedback connectors: `Path` polylines with right-angle turns only (`draw_poly_arrow`). Use `ls="--"` for feedback/training/optional loops.
   - **Exact edge anchoring**: Arrows start at exact `(x + w, yc)` or `(cx, y)` and terminate at exact `(x_next, yc)` or `(cx, y_next + h)` (`shrinkA=0, shrinkB=0`)—never stop short or pierce inside a box.

## 3. Minimal Reusable Primitives

```python
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from matplotlib.path import Path

def draw_node(ax, x, y, w, h, text, style="core", pill=False, fs=8.5, lw=1.25, text_y_ratio=0.5):
    fc, ec = FLOW_PAL[style]
    r = h / 2.0 if pill else 0.16
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
    ))
    ax.text(
        x + w / 2, y + h * text_y_ratio, text,
        ha="center", va="center", multialignment="center",
        fontsize=fs, fontweight="bold", color=C_INK, linespacing=1.22, zorder=4,
    )

def draw_arrow(ax, x1, y1, x2, y2, color=C_LINE, lw=1.15, ls="-"):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=5.0,head_width=2.8",
        shrinkA=0, shrinkB=0, joinstyle="round", capstyle="round",
        color=color, linewidth=lw, linestyle=ls, zorder=4,
    ))

def draw_poly_arrow(ax, pts, color=C_LINE, lw=1.15, ls="-"):
    codes = [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1)
    ax.add_patch(FancyArrowPatch(
        path=Path(pts, codes),
        arrowstyle="-|>,head_length=5.0,head_width=2.8",
        shrinkA=0, shrinkB=0, joinstyle="round", capstyle="round",
        color=color, linewidth=lw, linestyle=ls, zorder=4,
    ))
```

## 4. Mandatory Verification

Before saving the final SVG/PDF:
1. Run `figure_safety.check_figure_overlaps(fig, check_nodes=True, raise_on_error=True)` to verify zero `NODE-NODE`, `TEXT-TEXT`, or canvas-clipping collisions.
2. Run a rendered bounding-box node-padding check (`assert_text_inside_nodes`, verifying `tbb` sits inside `pbb` with `>= 6 px` horizontal margin on rectangles and `>= 0.16 * h` on curved stadium pills, plus `>= 4 px` vertical margin) so wide strings never touch or cross rounded box borders.
3. Run `validate_figure.py --strict`, `audit_pdf_text.py --min-pt 5`, and a read-only visual inspection of the final rendered PNG.

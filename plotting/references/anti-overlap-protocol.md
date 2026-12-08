# Anti-Overlap Protocol (Mandatory Before Export)

Overlapping text, clipped whiskers, and colliding callouts happen when scripts guess coordinates blindly without measuring rendered glyph bounds. Prevent overlaps systematically with this 3-layer gate.

## Layer 1 — Design-Time Structural Rules (Prevent 80% Before Drawing)

1. **Dynamic Headroom (Never Guess `ylim`)**:
   - Whenever a panel carries p-values, significance brackets, or top stats boxes, compute `ylim` from actual data + error-bar/whisker maxima using `figure_safety.set_headroom(ax, y_values, spread=..., top_frac=0.22)` (Python) or `scale_y_continuous(expand = expansion(mult = c(0.05, 0.20)))` (R).
   - Place significance/test annotations strictly inside the reserved top band above `max(data + spread)`. Never clip whiskers/error bars into a label band.
2. **One Stats Box Rule**:
   - Never put two independent text boxes in the same top strip of a panel (e.g., left stats box + right outlier note). Merge them into ONE compact multi-line box, or place secondary notes in the figure caption/subtitle.
3. **External / Low-Density Legends**:
   - Multi-panel figures: use ONE shared figure-level legend (`fig.legend(..., loc="upper center", bbox_to_anchor=(0.5, 0.98))` with `GridSpec(..., top=0.86..0.88)`), or in R `patchwork::plot_layout(guides = "collect") & theme(legend.position = "top")`.
   - Single-panel inset legends: only place inside axes if the target corner has zero data points; otherwise place outside right (`bbox_to_anchor=(1.02, 1)`).
4. **Automatic Repulsion for Point Callouts**:
   - **Python**: prefer `adjustText.adjust_text(texts, x=xs, y=ys, ax=ax, arrowprops=dict(...))` for 2+ scatter/line callouts, or place single callouts in verified empty quadrants via `figure_safety.check_figure_overlaps(fig)`.
   - **R**: always use `ggrepel::geom_text_repel()` / `geom_label_repel()` instead of raw `geom_text()`.
5. **Reference/Diagonal Line Labels**:
   - Always anchor at the sparse left or right edge with `rotation_mode="anchor"`, never in the middle of a scatter cloud.
6. **Log-Axis Typography Floor (`>= 5 pt`)**:
   - Matplotlib's default `10^x` tick superscript scales at `0.7×` tick font size (`6.2 pt × 0.7 = 4.34 pt < 5 pt`). Format log ticks as plain numbers (`FixedFormatter(["0.1", "1", "10", "100"])`) or set tick font size `>= 7.2 pt`.
7. **Flowchart Grid Algebra**:
   - Derive box edges from explicit row centers + `>= 0.45` gutters; use strictly orthogonal polylines (`draw_poly_arrow`) terminating on exact box edges (`shrinkA=0, shrinkB=0`).

## Layer 2 — Programmatic Render-Time Collision Gate (Zero Blind Exports)

Every Python figure script MUST run `check_figure_overlaps` from `scripts/figure_safety.py` right before `savefig()`:

```python
import sys
from pathlib import Path

# Point to this skill's scripts/ directory (e.g., Path("<SKILL_DIR>/scripts"))
sys.path.insert(0, str(Path("<SKILL_DIR>/scripts").expanduser()))
from figure_safety import register_arial, set_headroom, check_figure_overlaps

# ... build fig ...
issues = check_figure_overlaps(fig, pad_px=2.0, check_data=True, check_nodes=False, raise_on_error=True)
```

What `check_figure_overlaps` catches automatically in rendered pixel coordinates (`fig.canvas.draw()`):
- `TEXT-TEXT`: overlapping annotations, stats boxes, titles, tick labels, or edge labels.
- `TEXT-LEGEND`: any annotation or data text overlapping a legend frame.
- `TEXT-CLIP`: any annotation overflowing its axes frame or figure canvas.
- `TEXT-DATA`: any `Annotation` / callout box colliding with plotted scatter points (with configurable exclusion for the target point itself).
- `NODE-NODE` & `TEXT-OUTSIDE-NODE` (when `check_nodes=True` on flowcharts): overlapping `FancyBboxPatch` nodes or node text overflowing its own box.

If `issues` is non-empty, **fix every reported pair before delivering** so no overlapping figure ever reaches the user.

## Layer 3 — Post-Export Audit & Final Visual Check

1. Run `audit_pdf_text.py` on the exported PDF (`minimum >= 5 pt`, `below minimum: 0`).
2. Inspect the final rendered PNG at physical size (delegate image inspection to a read-only subagent in long coding sessions to avoid prompt-cache bloat) to confirm clean visual hierarchy and zero residual aesthetic crowding.

# Offline Interactive HTML Viewer (Publication SVG + Vanilla JS Shell)

Use this pattern whenever the user asks for an interactive figure (`交互图`, `HTML 交互`, `悬停看样本`, `缩放查看`) that must preserve publication-grade vector aesthetics, work 100% offline as a single `.html` file, and avoid clunky third-party CDN dashboards.

## 1. Core Architecture (Zero External JS Dependencies)

1. **Render the base figure in Python (`matplotlib`)** using the standard `plotting` typography, palette, `register_arial()`, and `check_figure_overlaps(fig)` gate.
2. **Export base figure to SVG** (exact known `width_pt × height_pt` / `viewBox`, `svg.fonttype = "none"`), then embed it as `data:image/svg+xml;base64,...` inside `<img id="plot">`.
3. **Export lightweight JSON hit-test metadata** from the exact same Python coordinates (converting data coordinates to SVG pixel coordinates via `ax.transData.transform(...)` and inverting Y for SVG top-left origin!) so hover tooltips and click-to-highlight align to the sub-pixel with zero drift.
4. **Wrap with a ~60-line pure Vanilla JS interactive shell**:
   - **Pan & Zoom**: `wheel` (cursor-centered zoom, clamped `0.5×–25×`) + `pointerdown/move/up` drag pan + `Reset` button.
   - **Fast Hover Tooltip (`#tip`)**: `O(log N)` binary search (for sorted bar/track plots like ADMIXTURE) or spatial lookup (for scatter/PCA/f4) showing sample ID, group, and numeric metrics.
   - **Click-to-Highlight & Subset Filters**: transparent white dimming mask (`fill-opacity="0.82"`) + crisp SVG highlight overlay (`#highlight`, `#set-highlight`), plus optional top-bar toggle buttons and collapsible auxiliary figure drawer (e.g., CV error curve).

## 2. Coordinate Mapping Rule (Matplotlib → SVG Pixels)

When saving with `fig.savefig(buf, format="svg")` (WITHOUT `bbox_inches="tight"`, so figure dimensions stay exact `W_pt = fig_w_in * 72`, `H_pt = fig_h_in * 72`):
```python
fig.canvas.draw()
W_px, H_px = fig.get_size_inches() * fig.dpi
W_pt, H_pt = fig.get_size_inches() * 72.0
scale_x, scale_y = W_pt / W_px, H_pt / H_px

def data_to_svg(ax, x, y):
    xd, yd = ax.transData.transform((x, y))
    return round(xd * scale_x, 2), round((H_px - yd) * scale_y, 2)
```
Keeping `bbox_inches=None` (fixed `subplots_adjust` / `GridSpec` margins) guarantees `data_to_svg` matches the SVG `viewBox` **1:1 to 0.01 pt**!

## 3. Verification (Non-Browser Gate)

- Verify script exit code `0`, `check_figure_overlaps(fig)` pass, non-empty base64 SVG payload, valid embedded JSON (`json.loads`), and balanced `<script>`/`</html>` structure.
- Accurately report that interactive browser behavior (zoom/pan/hover/click) was verified structurally rather than driven in a live browser unless a browser check was explicitly run.

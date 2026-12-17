# Backend: Python (matplotlib / seaborn)

**Python-only execution rule.** When the user has selected Python, do all figure drawing, previewing, exporting, and visual QA in Python. Do not call R/ggplot2, ComplexHeatmap, patchwork, or any R graphics device to create a temporary preview, fallback export, or layout approximation. If Python or required Python plotting packages are missing, stop before rendering and report the missing dependency. You may still write the Python script, provide `pip`/environment install commands, or ask permission to install dependencies, but do not cross-render the figure in R.

## Python quick-start

Run with the detected Python plotting interpreter (`.venv`, `uv run`, or active scientific environment; check via `python3 scripts/doctor.py` and `references/local-environments.md`).

```python
import sys
from pathlib import Path

# Point to this skill's scripts/ directory (e.g., Path("<SKILL_DIR>/scripts"))
sys.path.insert(0, str(Path("<SKILL_DIR>/scripts").expanduser()))
import matplotlib as mpl
import matplotlib.pyplot as plt
from figure_safety import register_arial, set_headroom, check_figure_overlaps

register_arial()
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none",     # editable text in SVG
    "pdf.fonttype": 42,         # editable TrueType text in PDF
    "font.size": 7,             # use 15-24 only for large slide-sized panels
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
})

def save_pub_py(fig, filename, dpi=600, check_nodes=False, formats=("svg",)):
    check_figure_overlaps(fig, pad_px=1.5, check_data=True, check_nodes=check_nodes, raise_on_error=True)
    for fmt in formats:
        kw = {"bbox_inches": "tight"}
        if fmt in ("tiff", "png"):
            kw["dpi"] = dpi
        fig.savefig(f"{filename}.{fmt}", **kw)
```

Use `text.usetex = True` only when LaTeX is installed and math-rich labels are required.

## Going deeper

- `references/api.md` — Python PALETTE, helper function signatures, validation rules.
- `references/template-catalog.md` — validated CSV-driven volcano, ROC, dot-plot, marginal, and paired templates backed by `scripts/plot_templates.py`.
- `references/common-patterns.md` — hero panels, legend-only axes, dark image plates, asymmetric layouts.
- `references/chart-types.md` — radar, 3D sphere, fill_between, scatter patterns.
- `references/tutorials.md` — end-to-end walkthroughs for bars, trends, heatmaps.
- `references/demos.md` — layout pattern map and original Python reimplementation guidance inspired by `figures4papers`.
- `scripts/validate_figure.py` — dependency-free source preflight before rendering and visual QA.
- `scripts/audit_pdf_text.py` — dependency-free `Tf` scan of exported PDF text runs; use it to enforce the 5 pt glyph floor after rendering.
- `scripts/figure_safety.py` — strict monotone interpolation and annotation placement above uncertainty extents.

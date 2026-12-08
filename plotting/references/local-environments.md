# Portable Plotting Environments & Runtime Detection

Use `python3 scripts/doctor.py` (stdlib-only) to inspect available Python/R interpreters, plotting libraries, and system Arial/Liberation fonts before installing anything. Reuse already-installed packages whenever possible.

## 1. Python Plotting Runtime

Recommended runtime resolution order:

1. **Skill-local `.venv`** (`<SKILL_DIR>/.venv/bin/python` or `<SKILL_DIR>\.venv\Scripts\python.exe`), if created via `requirements.txt`.
2. **`uv run`** (recommended when `uv` is installed): `scripts/plot_templates.py` carries PEP 723 inline dependencies; custom scripts can run with `uv run --with matplotlib --with seaborn --with numpy --with scipy --with pandas --with adjustText --with pillow python <script.py>`.
3. **Active user environment** (existing conda/mamba/venv or system Python with `matplotlib`, `numpy`, `seaborn`, `scipy`, `pandas`, `adjustText`, `pillow`, `fonttools`).

- **Cross-platform Arial typography**: call `figure_safety.register_arial()` before plotting to automatically register Arial (or metric-compatible Liberation Sans) across Windows, WSL (`/mnt/c/Windows/Fonts`), macOS, and Linux, falling back cleanly to `DejaVu Sans`.
- **Install dependencies into a skill-local `.venv`** (when `uv` is unavailable):
  ```bash
  python3 -m venv <SKILL_DIR>/.venv
  <SKILL_DIR>/.venv/bin/pip install -r <SKILL_DIR>/requirements.txt
  ```

## 2. R Plotting Runtime (Optional)

- **Interpreter**: `Rscript` on `PATH` (or a user-specified R installation).
- **Recommended R plotting packages**:
  - Core grammar & layout: `ggplot2`, `patchwork`, `cowplot`, `scales`
  - Anti-overlap & annotations: `ggrepel`, `ggpubr`, `ggtext`
  - Specialized scientific plots: `ComplexHeatmap` (Bioconductor), `circlize`, `pheatmap`, `ggridges`, `ggbeeswarm`
  - Palettes & typography: `viridis`, `RColorBrewer`, `ggsci`, `showtext`, `systemfonts`
  - Vector & raster devices: `svglite`, `ragg`, `Cairo`
- **Install missing R packages** (only when authorized by the user):
  ```r
  install.packages(c("ggplot2", "patchwork", "ggrepel", "svglite", "ragg", "scales", "viridis"))
  # Bioconductor (when ComplexHeatmap is needed):
  # install.packages("BiocManager"); BiocManager::install("ComplexHeatmap")
  ```

## 3. When to Pick Which Backend

- **Python**: preferred for multi-panel benchmarks, vector architecture/flowcharts, custom matplotlib geometry, offline single-file interactive SVG+HTML viewers, and automated `check_figure_overlaps(fig)` pixel-level collision gating.
- **R**: preferred when the user requests R, revises an `.R` script, or builds `ComplexHeatmap` / `ggplot2 + ggrepel + patchwork` genomics and biostatistics figures.

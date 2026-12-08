# Layout Pattern Map (`figures4papers` Style Guidance)

Use this file when a user asks for a `figures4papers`-style layout, cites an older `scientific-figure-making` workflow, or wants a clean mapping from publication-benchmark chart families to this skill's own Apache-2.0 references and scripts.

> **Copyright boundary**: This repository does **not** bundle third-party scripts or preview images from <https://github.com/ChenLiu-1996/figures4papers>. Implement all figures with original code and the user's own data using the repository-owned guides below.

## Use boundary

1. Study layout, palette, axes, legends, and export structure as conceptual design patterns only.
2. Implement every requested figure with original code and the user's real data.
3. Never reuse manuscript-specific labels, metric values, statistical results, or visual assets as placeholders for real evidence.
4. Preserve the editable SVG/PDF/TIFF, anti-overlap gate (`scripts/figure_safety.py`), and source-data rules from `api.md`, `anti-overlap-protocol.md`, and `qa-contract.md`.

## Repository-owned implementation map

Route requested chart families directly to this skill's built-in references and scripts:

| Requested pattern | Open and use |
|-------------------|--------------|
| Grouped bars, ablation bars, shared legends | `references/tutorials.md`, `references/common-patterns.md` |
| Radar or polar comparison | `references/chart-types.md` |
| Trends, sweeps, and reference baselines | `references/tutorials.md`, `references/chart-types.md` |
| Heatmap or annotated matrix | `references/tutorials.md`, `references/template-catalog.md` |
| Probability or manifold concept panel | `references/chart-types.md` |
| Vector architecture / pipeline flowchart | `references/flowchart-style.md` |
| Offline interactive SVG+HTML viewer | `references/interactive-html-viewer.md` |
| Submission typography, palette, and export | `references/api.md`, `references/design-theory.md` |
| CSV-driven reproducible templates | `references/template-catalog.md`, `scripts/plot_templates.py` |

## External inspiration

- <https://github.com/ChenLiu-1996/figures4papers> (external reference only; no files from that repository are redistributed here).

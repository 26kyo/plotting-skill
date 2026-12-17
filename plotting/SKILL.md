---
name: plotting
description: >-
  Create, revise, audit, and export submission-grade scientific figures, BioRender-style pure-vector biological schematics (via open-source SVG icon libraries + scripts/bio_canvas.py), clean vector flowcharts/architecture diagrams, and offline single-file interactive HTML viewers (publication SVG + Vanilla JS zoom/pan/hover/highlight) for Nature-family and other high-impact venues in Python (matplotlib/seaborn/adjustText) or R (ggplot2/patchwork/ComplexHeatmap/ggrepel), with mandatory pixel-level anti-overlap gating and SVG-only delivery by default (export PDF/TIFF/PNG/HTML only when requested). Also supports an optional, policy-gated OpenRouter GPT Image 2 route exclusively for explicit AI-generated raster graphical abstract drafts. Use for paper or scientific plots, manuscript data visualization, BioRender-style schematics, vector flowcharts/model schematics, offline interactive HTML figures, 论文配图、学术写作配图、科研绘图、科研作图、画图、作图、出图、流程图、机制图、结构图、架构图、交互图、HTML交互图、论文图表、可视化. Define the conclusion, evidence logic, data integrity, headroom/anti-overlap layout, and export needs before plotting; honor or persist the Python/R backend choice. Do not use for web-app dashboards, statistics-only analysis, data cleaning, literature review, code debugging, pure photo editing, or Illustrator/Figma-first infographics.
---

# Plotting — Scientific Figures & Vector Flowcharts

This skill is split into two layers:

- A **static layer** under `static/` that holds versioned, reusable content fragments (the figure contract and default stance, plus a per-backend quick-start for Python and R).
- A **dynamic layer** (this file plus `manifest.yaml`) that detects the plotting backend and loads only the fragment needed for the current job. The large design, API, pattern, and QA material lives in on-demand references.

Do not try to apply the figure logic from memory or from this router. Always load fragments from disk as described below.

## Routing protocol

Follow these steps every time the skill is invoked.

### 1. Load the manifest and the core layer

Read [manifest.yaml](manifest.yaml). It declares the `backend` axis, the allowed values, and the file paths each value maps to.

Also read every file listed under `always_load` (`static/core/contract.md`, `static/core/stance.md`, `references/local-environments.md`, and `references/anti-overlap-protocol.md`). For vector flowcharts, pipelines, or model architecture diagrams, also load `references/flowchart-style.md`. For offline single-file interactive HTML figures, also load `references/interactive-html-viewer.md`.

### 1b. Non-statistical direct routes (skip the Python/R backend gate)

Check `routes` in `manifest.yaml` before blocking on the Python/R gate:

- **BioRender-style vector biological schematics (`bio_schematic`)**: When the user asks for a biological mechanism diagram, wet-lab workflow, cellular/molecular pathway, or editable vector graphical abstract, load `references/bio-schematic-workflow.md` and compose pure-vector SVG using `scripts/bio_canvas.py` + local open-licensed SVG icons (`~/.local/share/bio-icons/` or `$BIO_ICONS_DIR`). Export editable `.svg` + `.credits.txt` (and render `.png` for visual QA via `resvg-py`).
- **AI-assisted graphical abstract planning & OpenRouter raster route (`graphical_abstract_workflow` / `openrouter_image_generation`)**: Only when the user explicitly requests AI-assisted graphical abstract planning/auditing or OpenRouter / GPT Image 2 raster illustration drafts, load `references/ai-graphical-abstract-workflow.md` first (journal-policy gate, brief, provenance) and then `references/openrouter-image-generation.md` + `scripts/generate_openrouter_schematic.py`. Never substitute AI raster generation for quantitative data figures.

### 2. Resolve the backend — a blocking gate

Backend selection blocks plotting tasks, but it should not annoy the same user forever. Decide the `backend` value in this order:

1. If the current request explicitly chooses Python or R, use that backend and save it with `scripts/nature_figure_backend.py set python` or `scripts/nature_figure_backend.py set r`.
2. If the request provides a clearly language-specific input file/workflow, use that backend and save it.
3. Otherwise run `scripts/nature_figure_backend.py get`. If it returns `python` or `r`, use the saved preference.
4. If no saved preference exists, ask exactly one concise question — **Python or R? I will remember this as your default.** — and stop. After the user answers, save the answer before proceeding.

- `python` — matplotlib / seaborn / adjustText.
- `r` — ggplot2 / patchwork / ComplexHeatmap / ggrepel.

Do not guess or choose a backend by aesthetics alone. Only recommend a backend when the user explicitly asks you to choose; then use `references/backend-selection.md`, state the reason, save the selected backend, and proceed. Once selected, the backend is **exclusive** for all drawing, previewing, exporting, and visual QA (see `static/core/contract.md`).

### 3. Load the matching backend fragment

After the backend is resolved, read the mapped fragment (`static/fragments/backend/python.md` or `static/fragments/backend/r.md`). It carries the backend-only execution rule and the publication quick-start (rcParams/theme and export helper). Do **not** load the other backend's fragment.

Check the selected runtime's existing libraries (`python3 scripts/doctor.py` or a quick targeted check) for the packages actually needed, including versions where relevant. Reuse available packages and install only missing or incompatible dependencies when authorized; do not repeatedly download or reinstall packages that already work. For a live RStudio workflow, check within that session.

### 4. Build the figure using the loaded material

Apply the loaded material in this order:

1. Figure contract (`static/core/contract.md`) — write the core conclusion, map the evidence chain, classify the archetype, set the journal/export contract, before any code.
2. Default stance (`static/core/stance.md`) — archetype-first composition, hero panel, restrained palette, statistics/integrity as part of the figure.
3. Backend fragment — the exclusive Python or R quick-start and execution rule.
4. Template adaptation — when reusing built-in original examples, licensed external material, or user-provided plotting code, load `references/asset-adaptation.md` before mapping data or changing the script.
5. Delivery preflight — before final delivery, load `references/qa-contract.md`, enforce `check_figure_overlaps(fig, raise_on_error=True)` inside Python plotting scripts (or `ggrepel` + headroom expansion in R), run `scripts/validate_figure.py` on the plotting source, run `scripts/audit_pdf_text.py` on the exported PDF, then inspect every panel and the complete figure at final physical size (delegate image inspection to a read-only subagent in long coding sessions). Automated checks and visual QA work together to guarantee zero text/data/node collisions.

When the target is the flagship journal Nature, also load `references/nature-article-requirements.md`. It separates initial-review files from accepted-in-principle main and Extended Data production contracts and owns the flagship legend limit.

When the target is Nature Machine Intelligence, instead load `references/nature-machine-intelligence.md`. Apply its combined six-item main display budget, ten-item Extended Data maximum, initial-versus-production boundary, 300-dpi/180-mm production checks and source-data contract. NMI's current live pages do not assign a standalone per-legend number, but its official 2018 brief guide set a historical advisory ceiling of fewer than 300 English words per complete figure legend. Count the whole legend, not each panel; aim for 150–250 words and keep it below 300 unless the live submission system or editor gives a newer instruction. Do not import flagship Nature's limit.

The chart serves the scientific logic; aesthetic polish is subordinate to making the core conclusion clear, defensible, and reviewable.

### 5. Reach for references only when needed

The files under `references/` are deep references, not defaults. Open them on demand per the `references.on_demand` table in `manifest.yaml` — for example `references/figure-contract.md` to build the contract, `references/asset-adaptation.md` to reuse a plotting template safely, `references/template-catalog.md` for validated Python CSV templates, `references/api.md` for the Python palette and numerical/layout safety helpers, `references/r-workflow.md` for R, `references/design-theory.md` for color/typography/export rationale, `references/common-patterns.md` and `references/chart-types.md` for layout/chart recipes, `references/nature-2026-observations.md` for real Nature page archetypes, `references/qa-contract.md` before final delivery, `references/nature-article-requirements.md` for exact flagship Nature stage and upload rules, `references/nature-machine-intelligence.md` for exact NMI figure rules, `references/bio-schematic-workflow.md` for BioRender-style pure-vector biological schematics, `references/ai-graphical-abstract-workflow.md` and `references/openrouter-image-generation.md` for policy-gated AI graphical abstract planning and optional OpenRouter raster drafts, `references/flowchart-style.md` for clean vector architecture/pipeline diagrams, `references/interactive-html-viewer.md` for offline single-file interactive HTML viewers, and `references/tutorials.md` / `references/demos.md` for worked examples and pattern maps.

Do not infer flagship Nature or NMI requirements from a Nature Communications corpus or from the visual-style examples in this skill.

## Why this split

- The static layer is versioned and reviewable. The backend gate is explicit in `manifest.yaml` rather than buried in prose.
- The dynamic layer keeps each invocation cheap: only the selected backend's quick-start enters context, and the reference depth loads only when a step needs it.
- The router itself is short on purpose. Update fragments and references, not this file, when adding scope.

## Optional companion skills

- Embedding exported figures/vector diagrams into 16:9 academic slides: [`26kyo/minimized-ppt`](https://github.com/26kyo/minimized-ppt).
- Inspecting or validating Excel Source Data (`.xlsx`), `.docx`, and `.pptx` files: [`26kyo/office-skill`](https://github.com/26kyo/office-skill).

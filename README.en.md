<p align="center">
  <a href="README.md">简体中文</a> | <strong>English</strong>
</p>

# plotting-skill

**Submission-grade scientific plotting, BioRender-style pure-vector biological schematics, flat vector flowcharts, and offline single-file interactive HTML figure skill for AI coding agents (Python & R).**

Cross-platform across **Linux / WSL / macOS / Windows**. Built as an Apache-2.0 derivative of [`Yuan1z0825/nature-skills`](https://github.com/Yuan1z0825/nature-skills) (`nature-figure`), stripped of unlicensed third-party assets, and enhanced with an **open-source BioRender-style vector schematic engine (`bio_canvas.py`)**, a **3-layer pixel-level anti-overlap gate (`check_figure_overlaps` + `set_headroom`)**, **SVG-only default delivery**, a **Nature/NMI flat vector flowchart & architecture guide**, an **offline zero-CDN interactive SVG+HTML viewer workflow**, a **policy-gated optional OpenRouter graphical-abstract draft route**, and a **zero-dependency cross-platform environment checker (`doctor.py`)**.

---

## Bundled Reference Gallery & Chart Atlas (Apache-2.0)

<table>
  <tr>
    <td width="50%" align="center">
      <a href="plotting/assets/gallery/fig1-material-mechanism-rich.png"><img src="plotting/assets/gallery/fig1-material-mechanism-rich.png" alt="Multi-panel scientific mechanism and validation figure" width="100%"/></a><br/>
      <sub><b>1. Multi-panel evidence chain (mechanism + imaging + quantitative validation)</b><br/>Contract-first hierarchy and journal-width physical layout</sub>
    </td>
    <td width="50%" align="center">
      <a href="plotting/assets/chart-atlas/atlas-03-heatmaps.png"><img src="plotting/assets/chart-atlas/atlas-03-heatmaps.png" alt="Heatmap and annotated matrix atlas" width="100%"/></a><br/>
      <sub><b>2. Heatmaps & annotated matrices</b><br/>Clustered heatmaps, annotation tracks, and colorblind-safe diverging scales</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="plotting/assets/chart-atlas/atlas-04-scatter-bubble.png"><img src="plotting/assets/chart-atlas/atlas-04-scatter-bubble.png" alt="Scatter, bubble and volcano atlas" width="100%"/></a><br/>
      <sub><b>3. Scatter, bubble & volcano plots with anti-overlap gating</b><br/>`adjustText` / `ggrepel` + `check_figure_overlaps` data-collision checks</sub>
    </td>
    <td width="50%" align="center">
      <a href="plotting/assets/gallery/fig4-single-cell-systems-rich.png"><img src="plotting/assets/gallery/fig4-single-cell-systems-rich.png" alt="Single-cell and systems biology composite figure" width="100%"/></a><br/>
      <sub><b>4. Omics & systems-biology composite plates</b><br/>Editable SVG/PDF typography + 5 pt PDF glyph-floor auditing</sub>
    </td>
  </tr>
</table>

---

## One-Sentence Installation (Let Your Agent Install It)

Copy and send this sentence to your AI coding agent (Antigravity, Claude Code, Codex, Cursor, etc.):

> Please read https://raw.githubusercontent.com/26kyo/plotting-skill/main/AGENT_INSTALL.md, install the `plotting` skill for me, run the self-check, and report the result.

---

## Key Capabilities & Engineering Guardrails

| Area | Specification |
| :--- | :--- |
| **Contract-First Plotting** | Define core conclusion, evidence hierarchy, chart archetype, data integrity (no silent downsampling or row dropping), and journal dimensions before coding |
| **Strict Python / R Separation** | Persists default backend (`nature_figure_backend.py`); once selected, all drawing, previewing, exporting, and visual QA stay strictly in that backend |
| **3-Layer Anti-Overlap Gate** | 1) Design-time headroom (`set_headroom()`), single stats box, shared figure legend<br>2) Render-time pixel gate `check_figure_overlaps(fig, raise_on_error=True)` catching `TEXT-TEXT`, `TEXT-TITLE`, `TEXT-LEGEND`, `TEXT-CLIP`, `TEXT-DATA`, and `NODE-NODE`<br>3) Post-export `audit_pdf_text.py` (`>= 5 pt` PDF `Tf` scan) + panel-by-panel visual QA |
| **BioRender-Style Vector Schematics** | `references/bio-schematic-workflow.md` + `scripts/bio_canvas.py`: pure-vector SVG-in-SVG compositor over local open-licensed SVG icon libraries (Bioicons / NIH BioArt / custom SVGs) with automatic SVG `id`/style namespacing, auto-generated `.credits.txt` attribution, and optional `resvg-py` high-DPI PNG visual QA |
| **Vector Flowchart Spec** | `references/flowchart-style.md`: Nature/NMI pastel semantic palette with color-key legend, row-center coordinate algebra, exact-edge orthogonal arrows (`shrinkA=0, shrinkB=0`), editable SVG/PDF |
| **SVG-Only Default Delivery** | `save_pub_py` / `save_pub_r` export editable `.svg` by default (`formats=("svg",)` / `c("svg")`), adding PDF/TIFF/PNG only when requested |
| **Offline Interactive HTML** | `references/interactive-html-viewer.md`: publication matplotlib SVG + exact `data_to_svg` mapping + ~60-line Vanilla JS (zoom, pan, hover tooltip, click highlight) in one 100% offline `.html` file |
| **Optional AI Graphical Abstract** | `references/ai-graphical-abstract-workflow.md` + `scripts/generate_openrouter_schematic.py`: explicit-only OpenRouter / GPT Image 2 draft route behind a journal-policy and provenance gate; never used for quantitative data panels |
| **Self-Contained Journal Specs** | Includes flagship *Nature* and *Nature Machine Intelligence* stage-aware rules (initial review vs production, Extended Data, Source Data, legend budgets) |

### Included Scripts

| Script | Dependencies | Purpose |
| :--- | :--- | :--- |
| `plotting/scripts/figure_safety.py` | `numpy`, `matplotlib` | Cross-platform `register_arial()`, `interp_monotone()`, `set_headroom()`, and pixel-level `check_figure_overlaps()` |
| `plotting/scripts/validate_figure.py` | stdlib only | Deterministic static preflight for Python and R plotting scripts |
| `plotting/scripts/audit_pdf_text.py` | stdlib only | Scans PDF content-stream `Tf` operators to catch `< 5 pt` glyphs (e.g., mathtext superscripts) |
| `plotting/scripts/plot_templates.py` | PEP 723 (`numpy`, `matplotlib`) | Five validated CSV templates (`volcano`, `roc`, `dotplot`, `marginal`, `paired`) with explicit `--demo` mode |
| `plotting/scripts/nature_figure_backend.py` | stdlib only | Reads/writes persistent `python` or `r` backend preference (`PLOTTING_CONFIG` override supported) |
| `plotting/scripts/bio_canvas.py` | stdlib only (optional `resvg-py` for PNG QA) | BioRender-style pure-vector biological schematic engine: icon indexing/search, SVG-in-SVG namespacing, `.svg` & `.credits.txt` output |
| `plotting/scripts/generate_openrouter_schematic.py` | stdlib only | Optional OpenRouter / OpenAI-compatible Images API client (with `--dry-run`) for explicit AI graphical abstract drafts |
| `plotting/scripts/doctor.py` | stdlib only | Cross-platform runtime checker for Python, `uv`, plotting libraries, R/`Rscript`, Arial fonts, and saved backend |

---

## Manual Installation & Tests

1. Copy `plotting/` into your agent's skills directory (e.g., `~/.gemini/config/skills/plotting`, `~/.claude/skills/plotting`, `~/.codex/skills/plotting`, or `~/.cursor/skills/plotting`).
2. Install Python dependencies (choose one):
   ```bash
   # Option A: skill-local .venv
   python3 -m venv plotting/.venv
   plotting/.venv/bin/pip install -r plotting/requirements.txt

   # Option B: uv (plot_templates.py has PEP 723 inline dependencies)
   uv run plotting/scripts/plot_templates.py volcano --demo --out /tmp/volcano_demo
   ```
3. Run environment self-check:
   ```bash
   python3 plotting/scripts/doctor.py
   ```
4. Run the unit test suite (runs in temporary directories; zero test artifacts in repo):
   ```bash
   uv run --with numpy --with matplotlib python3 -m unittest discover -s tests -v
   ```

---

## License, Attribution & Companion Skills

- **License**: Released under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for full upstream attribution and modification summary.
- **Upstream**: Derived from [`Yuan1z0825/nature-skills`](https://github.com/Yuan1z0825/nature-skills) (`nature-figure` and `nature-machine-intelligence.md`, Apache-2.0).
- **Scope & Compliance**:
  - Does **not** redistribute unlicensed third-party `figures4papers` files (`references/demos.md` provides original repository-owned pattern mappings only).
  - Open-licensed Bioicons SVG collections are fetched on demand into `~/.local/share/bio-icons/` (or `$BIO_ICONS_DIR`) per `AGENT_INSTALL.md` rather than vendored in this repository.
  - The optional OpenRouter AI graphical-abstract route is strictly opt-in and gated by `references/ai-graphical-abstract-workflow.md` for journal policy verification and provenance tracking.
- **Optional Companions**:
  - [`26kyo/minimized-ppt`](https://github.com/26kyo/minimized-ppt): place publication figures and vector diagrams into clean 16:9 academic slide decks.
  - [`26kyo/office-skill`](https://github.com/26kyo/office-skill): token-compact inspection and validation for Source Data `.xlsx` and `.docx`/`.pptx` files.

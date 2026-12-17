# Open-Source BioRender-Style Vector Schematic Workflow (`bio_schematic`)

Zero-cost, publication-legal vector scientific illustration workflow combining local open-licensed SVG icon libraries (`~/.local/share/bio-icons/`) with programmatic SVG-in-SVG composition (`scripts/bio_canvas.py`) and `resvg-py` high-DPI visual QA.

## 1. When to Use This Route

- **Use `bio_schematic`** for biological mechanism diagrams, wet-lab experimental workflows (e.g., aDNA extraction, library prep, sequencing), cellular/molecular pathways, model-organism schematics, and editable vector graphical abstracts — especially when the user asks for a **BioRender-style** figure without paying for BioRender.
- **Skip the Python vs. R backend gate** on this route: it always runs Python with `scripts/bio_canvas.py` (uses the skill's `.venv`, `uv run`, or active Python interpreter; `resvg-py` is used for high-DPI PNG visual QA).
- **Do not use** for quantitative data plots (use Python/R plotting backend) or explicit AI-raster illustration requests (use `openrouter_image_generation`).

## 2. Local Open-Source Asset Library (`~/.local/share/bio-icons/` or `$BIO_ICONS_DIR`)

- `bioicons/static/icons/` — full open-source Bioicons SVG collection (CC0 / MIT / CC-BY). Install once via:
  ```bash
  mkdir -p ~/.local/share/bio-icons/custom
  git clone --depth 1 https://github.com/duerrsimon/bioicons.git ~/.local/share/bio-icons/bioicons
  ```
- `custom/` — drop-in folder for extra public-domain/CC-BY SVGs downloaded from **NIH BioArt Source** (`bioart.niaid.nih.gov`), **SciDraw**, or **Servier Medical Art**. After adding files, rebuild the index:
  ```bash
  python3 "<SKILL_DIR>/scripts/bio_canvas.py" index
  ```
- Search available icons before writing any layout script:
  ```bash
  python3 "<SKILL_DIR>/scripts/bio_canvas.py" search "bone skull" --limit 15
  python3 "<SKILL_DIR>/scripts/bio_canvas.py" categories
  ```

## 3. Mandatory 5-Step Authoring & QA Loop

1. **Story & Layout Plan**: Lock the core scientific message, Panel A/B/C hierarchy, reading direction (left→right or top→bottom), and one semantic color axis (e.g., wet-lab vs. bioinformatics vs. QC/authentication).
2. **Real SVG Icon Lookup**: Query `bio_canvas.py search` for concrete biological/lab objects (tubes, centrifuges, bones, cells, sequencers, laptops, DNA, humans/animals, enzymes). Never replace available real biomedical icons with crude primitive shapes; reserve primitives (`lipid_bilayer`, `dna_fragments_glyph`, cards, arrows) for structural scaffolds and custom molecular details.
3. **Programmatic Pure-Vector Composition**: Write a reproducible Python script importing `BioCanvas` from `scripts/bio_canvas.py`:
   - `BioCanvas` automatically namespaces all internal SVG `id`/`url(#...)`/`<style>` classes (`ic1_`, `ic2_`, ...) so embedded Bioicons SVGs never collide or lose gradients.
   - Maintain generous whitespace (`>= 18–24 px` card padding, `>= 28–40 px` arrow corridors, concise 1–2 line labels, `>= 10.5 px` body font).
   - Export `.svg` (editable vector), `.png` (`png_scale=2.0` or `3.0` via `resvg-py` + Arial/Microsoft YaHei), and `.credits.txt` (auto-generated CC0/CC-BY icon attribution list).
4. **Mandatory Visual QA (Zero-Defect Gate)**:
   - Inspect the rendered `.png` via `read_file` (or delegate to a read-only subagent in >150k-token sessions).
   - Check every icon's aspect ratio/clipping, text centering/wrapping, arrow anchor alignment, contrast, and zero overlap. Fix coordinates and re-render until publication-ready.
5. **Delivery**:
   - Deliver the editable `.svg` (opens cleanly in Inkscape, Illustrator, PowerPoint), high-DPI `.png` (when requested or for visual QA), reproducible `.py` script, and `.credits.txt`.
   - For interactive zoom/pan inspection in a browser, optionally generate a self-contained HTML preview via `write_interactive_preview_html`.

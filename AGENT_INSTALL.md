# Agent Installation Guide (`AGENT_INSTALL.md`)

> Instructions for AI coding agents (Antigravity, Claude Code, Codex, Cursor, Windsurf, etc.) to install and verify the `plotting` skill automatically on behalf of the user.

## Step 1: Locate Your Agent's Skills Directory

Detect the active agent environment and pick the matching skills root (ask the user only if ambiguous):

| Agent / Tool | Typical Global Skills Directory |
| :--- | :--- |
| Antigravity | `~/.gemini/config/skills/` |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Cursor | `~/.cursor/skills/` |
| Project-local (any agent) | `<project>/.agents/skills/` or `<project>/.claude/skills/` |

Target directory for this skill: `<SKILLS_DIR>/plotting`.

## Step 2: Fetch & Copy the `plotting/` Folder

Clone this repository into a temporary folder and copy `plotting/` into `<SKILLS_DIR>/plotting`:

```bash
git clone --depth 1 https://github.com/26kyo/plotting-skill.git /tmp/plotting-skill-install
mkdir -p "<SKILLS_DIR>"
cp -r /tmp/plotting-skill-install/plotting "<SKILLS_DIR>/plotting"
rm -rf /tmp/plotting-skill-install
```

*(On Windows PowerShell, use `Copy-Item -Recurse` into the user's home skills path.)*

If `<SKILLS_DIR>/plotting` already exists, confirm with the user before overwriting.

## Step 3: Set Up the Plotting Runtime (Python and/or R)

1. **Python backend (recommended default)**:
   - Check if `uv` is available (`uv --version`):
     - **If `uv` is installed**: `plotting/scripts/plot_templates.py` carries PEP 723 inline dependencies (`uv run`), and you can also create a fast local venv with `uv venv "<SKILLS_DIR>/plotting/.venv"` + `uv pip install --python "<SKILLS_DIR>/plotting/.venv/bin/python" -r "<SKILLS_DIR>/plotting/requirements.txt"`.
     - **If `uv` is NOT installed**:
       ```bash
       python3 -m venv "<SKILLS_DIR>/plotting/.venv"
       "<SKILLS_DIR>/plotting/.venv/bin/pip" install -r "<SKILLS_DIR>/plotting/requirements.txt"
       ```
       *(Windows: `"<SKILLS_DIR>\plotting\.venv\Scripts\pip.exe" install -r "<SKILLS_DIR>\plotting\requirements.txt"`)*
2. **R backend (optional)**:
   - If the user uses R (`Rscript`), verify `ggplot2`, `patchwork`, `ggrepel`, `svglite`, `ragg` (and `ComplexHeatmap` if needed). Ask before installing system or CRAN/Bioconductor packages.

## Step 4: Run Environment Self-Check & Set Default Backend

1. Run `doctor.py` (Python standard library only):
   ```bash
   python3 "<SKILLS_DIR>/plotting/scripts/doctor.py"
   ```
2. Optionally persist the user's default backend (`python` or `r`) so the skill does not ask on every session:
   ```bash
   python3 "<SKILLS_DIR>/plotting/scripts/nature_figure_backend.py" set python
   ```
3. **Optional companion skills**:
   - Pair with [`26kyo/minimized-ppt`](https://github.com/26kyo/minimized-ppt) to embed exported figures and vector diagrams into clean 16:9 academic slide decks.
   - Pair with [`26kyo/office-skill`](https://github.com/26kyo/office-skill) for token-compact Excel Source Data (`.xlsx`) recalculation/validation and `.docx`/`.pptx` inspection.

## Step 5: Report Completion

Confirm to the user:
1. Where the skill was installed (`<SKILLS_DIR>/plotting`).
2. Which runtime backends are ready (`Python` via `.venv`/`uv` and/or `Rscript`).
3. Whether Arial/Liberation fonts were detected and what default backend is saved.

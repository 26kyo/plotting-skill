#!/usr/bin/env python3
"""Environment self-check for the plotting agent skill (zero external dependencies)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

PYTHON_CORE = ("matplotlib", "numpy")
PYTHON_RECOMMENDED = ("seaborn", "scipy", "pandas", "adjustText", "PIL", "fontTools")
R_RECOMMENDED = ("ggplot2", "patchwork", "ggrepel", "svglite", "ragg", "ComplexHeatmap")

ARIAL_CANDIDATES = (
    "C:/Windows/Fonts/arial.ttf",
    "/mnt/c/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


def find_skill_venv_python(skill_dir: Path) -> Path | None:
    for rel in (".venv/bin/python", ".venv/Scripts/python.exe"):
        candidate = skill_dir / rel
        if candidate.is_file():
            return candidate
    return None


def probe_python_modules(python_exe: Path | None, modules: tuple[str, ...]) -> dict[str, bool]:
    if python_exe is None:
        return {m: importlib.util.find_spec(m) is not None for m in modules}
    code = (
        "import importlib.util, json, sys; "
        "mods = sys.argv[1:]; "
        "print(json.dumps({m: importlib.util.find_spec(m) is not None for m in mods}))"
    )
    try:
        proc = subprocess.run(
            [str(python_exe), "-c", code, *modules],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0:
            return json.loads(proc.stdout.strip())
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        pass
    return {m: False for m in modules}


def probe_r_packages(rscript: str | None) -> dict[str, bool]:
    if not rscript:
        return {p: False for p in R_RECOMMENDED}
    r_expr = (
        "pkgs <- c("
        + ",".join(f'"{p}"' for p in R_RECOMMENDED)
        + "); inst <- rownames(installed.packages()); "
        "cat(paste0(pkgs, '=', tolower(pkgs %in% inst), collapse='\\n'))"
    )
    try:
        proc = subprocess.run(
            [rscript, "-e", r_expr],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0:
            out: dict[str, bool] = {}
            for line in proc.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip() == "true"
            if out:
                return out
    except (OSError, subprocess.SubprocessError):
        pass
    return {p: False for p in R_RECOMMENDED}


def read_saved_backend(skill_dir: Path) -> str | None:
    backend_script = skill_dir / "scripts" / "nature_figure_backend.py"
    if not backend_script.is_file():
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(backend_script), "get"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0:
            val = proc.stdout.strip()
            if val in {"python", "r"}:
                return val
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def install_hints(sys_name: str) -> dict[str, str]:
    if sys_name == "Darwin":
        return {"uv": "brew install uv", "r": "brew install r"}
    if sys_name == "Windows":
        return {"uv": "winget install astral-sh.uv", "r": "winget install RProject.R"}
    return {
        "uv": "curl -LsSf https://astral.sh/uv/install.sh | sh",
        "r": "sudo apt update && sudo apt install -y r-base",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check plotting skill runtime dependencies")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    skill_dir = Path(__file__).resolve().parents[1]
    sys_name = platform.system()
    hints_cmd = install_hints(sys_name)

    uv_path = shutil.which("uv")
    venv_python = find_skill_venv_python(skill_dir)
    all_py_mods = PYTHON_CORE + PYTHON_RECOMMENDED
    py_mods = probe_python_modules(venv_python, all_py_mods)
    python_ok = sys.version_info >= (3, 10)
    python_core_ok = python_ok and (
        bool(uv_path) or all(py_mods[m] for m in PYTHON_CORE)
    )

    rscript = shutil.which("Rscript")
    r_pkgs = probe_r_packages(rscript)
    r_core_ok = bool(rscript) and r_pkgs.get("ggplot2", False)

    arial_fonts = [p for p in ARIAL_CANDIDATES if os.path.exists(p)]
    saved_backend = read_saved_backend(skill_dir)

    hints: list[str] = []
    missing_py = [m for m in all_py_mods if not py_mods[m]]
    if not uv_path and missing_py:
        hints.append(
            f"Install uv ({hints_cmd['uv']}) OR create .venv and run: pip install -r {skill_dir / 'requirements.txt'}"
        )
    if not rscript:
        hints.append(f"Optional R backend: {hints_cmd['r']}")
    elif not r_core_ok:
        hints.append('Optional R packages: Rscript -e \'install.packages(c("ggplot2","patchwork","ggrepel","svglite","ragg"))\'')

    ready_any = python_core_ok or r_core_ok
    report = {
        "os": sys_name,
        "python": platform.python_version(),
        "python_ok": python_ok,
        "python_interpreter": str(venv_python) if venv_python else sys.executable,
        "uv": uv_path,
        "python_modules": py_mods,
        "python_core_ready": python_core_ok,
        "rscript": rscript,
        "r_packages": r_pkgs,
        "r_core_ready": r_core_ok,
        "arial_fonts_found": arial_fonts,
        "saved_backend": saved_backend,
        "ready": ready_any,
        "hints": hints,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"OS: {sys_name} | Python: {report['python']} ({'OK' if python_ok else 'need >=3.10'})")
        print(f"Python interpreter: {report['python_interpreter']} | uv: {uv_path or 'not found'}")
        print(
            "Python modules: "
            + ", ".join(f"{k}={'ok' if v else 'missing'}" for k, v in py_mods.items())
        )
        print(f"Rscript: {rscript or 'not found'}")
        if rscript:
            print(
                "R packages: "
                + ", ".join(f"{k}={'ok' if v else 'missing'}" for k, v in r_pkgs.items())
            )
        print(f"Arial/Liberation fonts found: {len(arial_fonts)} | Saved backend: {saved_backend or 'unset'}")
        print(f"Python ready: {python_core_ok} | R ready: {r_core_ok} | Overall ready: {ready_any}")
        for h in hints:
            print(f"Hint: {h}")

    return 0 if ready_any else 1


if __name__ == "__main__":
    raise SystemExit(main())

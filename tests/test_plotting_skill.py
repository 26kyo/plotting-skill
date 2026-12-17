from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPO_ROOT / "plotting"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


VALIDATOR = load_module("plotting_validator_test", SKILL / "scripts" / "validate_figure.py")
PDF_AUDIT = load_module("plotting_pdf_audit_test", SKILL / "scripts" / "audit_pdf_text.py")
FIGURE_SAFETY = load_module("plotting_figure_safety_test", SKILL / "scripts" / "figure_safety.py")


def fake_pdf(stream: bytes, compressed: bool = False) -> bytes:
    payload = zlib.compress(stream) if compressed else stream
    filter_entry = b" /Filter /FlateDecode" if compressed else b""
    return (
        b"%PDF-1.4\n1 0 obj\n<< /Length "
        + str(len(payload)).encode("ascii")
        + filter_entry
        + b" >>\nstream\n"
        + payload
        + b"\nendstream\nendobj\n%%EOF\n"
    )


class PdfTextAuditTests(unittest.TestCase):
    def test_plain_pdf_passes_when_all_tf_sizes_meet_floor(self):
        result = PDF_AUDIT.audit_pdf(fake_pdf(b"BT /F1 7 Tf (Label) Tj ET"))
        self.assertTrue(result["auditable"])
        self.assertEqual(result["minimum_found_pt"], 7.0)
        self.assertEqual(result["below_minimum_count"], 0)

    def test_flate_pdf_catches_mathtext_sized_run(self):
        result = PDF_AUDIT.audit_pdf(
            fake_pdf(b"BT /F1 7 Tf (R) Tj /F2 4.9 Tf (2) Tj ET", compressed=True)
        )
        self.assertTrue(result["auditable"])
        self.assertEqual(result["minimum_found_pt"], 4.9)
        self.assertEqual(result["below_minimum_count"], 1)
        self.assertEqual(result["below_minimum"][0]["font"], "F2")

    def test_pdf_without_supported_tf_is_not_auditable(self):
        result = PDF_AUDIT.audit_pdf(fake_pdf(b"0 0 m 10 10 l S"))
        self.assertFalse(result["auditable"])


class SourceSafetyTests(unittest.TestCase):
    def findings(self, source: str):
        return {row.check_id: row for row in VALIDATOR.validate_source(source, "python")}

    def test_risky_patterns_are_reported(self):
        source = '''
import numpy as np
seed_scores = np.median(scores, axis=0)
n_equiv = np.interp(target, decreasing_error, n_samples)
ax.plot(x, seed_scores, label="+ semantic guidance")
ax.text(0.5, 0.5, "$R^2$", fontsize=7, rotation=45,
        bbox=dict(facecolor="white", edgecolor="none"))
LABEL_Y = 96.4
'''
        rows = self.findings(source)
        for check_id in (
            "FONT-GLYPH-FLOOR",
            "LEGEND-LABEL-CASE",
            "INTERP-MONOTONIC",
            "UNCERTAINTY-ENCODING",
            "ROTATION-ANCHOR",
            "ANNOTATION-WORKAROUND",
        ):
            self.assertEqual(rows[check_id].level, "WARN", check_id)

    def test_guarded_patterns_pass_targeted_checks(self):
        source = '''
import numpy as np
def interp_monotone(target, xp, fp):
    order = np.argsort(xp)
    xp = xp[order]
    fp = fp[order]
    assert np.all(np.diff(xp) > 0)
    return np.interp(target, xp, fp)

seed_scores = np.median(scores, axis=0)
ax.plot(x, seed_scores, label="+ Semantic guidance")
ax.fill_between(x, seed_scores - seed_std, seed_scores + seed_std)
ax.text(0.5, 0.5, "R²", fontsize=7, rotation=45, rotation_mode="anchor")
'''
        rows = self.findings(source)
        for check_id in (
            "FONT-GLYPH-FLOOR",
            "LEGEND-LABEL-CASE",
            "INTERP-MONOTONIC",
            "UNCERTAINTY-ENCODING",
            "ROTATION-ANCHOR",
            "ANNOTATION-WORKAROUND",
        ):
            self.assertEqual(rows[check_id].level, "PASS", check_id)

    def test_string_split_is_not_mistaken_for_random_split(self):
        source = '''
columns = [value.strip() for value in args.columns.split(",")]
ax.set_ylabel("Mean fold change")
'''
        rows = self.findings(source)
        self.assertEqual(rows["UNCERTAINTY-ENCODING"].level, "PASS")

    def test_every_rotated_call_must_be_anchored(self):
        source = '''
ax.text(0.2, 0.3, "A", rotation=45, rotation_mode="anchor")
ax.text(0.5, 0.6, "B", rotation=90)
'''
        rows = self.findings(source)
        self.assertEqual(rows["ROTATION-ANCHOR"].level, "WARN")
        self.assertEqual(rows["ROTATION-ANCHOR"].evidence, ["line 3: rotation=..."])


class NumericalSafetyTests(unittest.TestCase):
    def test_interp_monotone_handles_decreasing_grid(self):
        result = FIGURE_SAFETY.interp_monotone(7, [10, 8, 6], [5, 10, 15])
        self.assertAlmostEqual(float(result), 12.5)

    def test_interp_monotone_rejects_direction_changes(self):
        with self.assertRaisesRegex(ValueError, "strictly monotone"):
            FIGURE_SAFETY.interp_monotone(7, [10, 6, 8], [5, 10, 15])

    def test_label_position_clears_uncertainty(self):
        label_y = FIGURE_SAFETY.label_y_above([80, 90], spread=[2, 6])
        self.assertGreater(label_y, 96)

    def test_register_arial_handles_missing_paths_gracefully(self):
        loaded = FIGURE_SAFETY.register_arial(("/nonexistent/path/arial.ttf",))
        self.assertEqual(loaded, [])


class OverlapGateTests(unittest.TestCase):
    def test_catches_text_overlap_and_passes_clean_layout(self):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.text(5, 5, "Stats box A", fontsize=9)
        ax.text(5.2, 5.1, "Stats box B", fontsize=9)
        issues = FIGURE_SAFETY.check_figure_overlaps(fig)
        plt.close(fig)
        self.assertTrue(any(x["kind"] == "TEXT-TEXT" for x in issues), issues)

        fig2, ax2 = plt.subplots(figsize=(4, 3), dpi=100)
        ax2.set_xlim(0, 10)
        lo, hi = FIGURE_SAFETY.set_headroom(ax2, [1, 4, 8], top_frac=0.25, bottom_zero=True)
        ax2.text(2, hi, "Label A", va="top", fontsize=8)
        ax2.text(8, hi, "Label B", va="top", ha="right", fontsize=8)
        issues2 = FIGURE_SAFETY.check_figure_overlaps(fig2)
        plt.close(fig2)
        self.assertEqual(issues2, [])

    def test_catches_annotation_over_scatter_and_node_overlap(self):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch

        fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
        ax.scatter([5.0, 5.1, 5.2], [5.0, 5.0, 5.1], s=30)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.annotate("Colliding callout", xy=(5.0, 5.0), xytext=(4.8, 5.0), fontsize=9)
        issues = FIGURE_SAFETY.check_figure_overlaps(fig, check_data=True)
        plt.close(fig)
        self.assertTrue(any(x["kind"] == "TEXT-DATA" for x in issues), issues)

        fig2, ax2 = plt.subplots(figsize=(4, 2), dpi=100)
        ax2.set_xlim(0, 10)
        ax2.set_ylim(0, 4)
        ax2.axis("off")
        ax2.add_patch(FancyBboxPatch((1.0, 1.0), 3.0, 1.5, boxstyle="round,pad=0,rounding_size=0.16"))
        ax2.add_patch(FancyBboxPatch((3.5, 1.0), 3.0, 1.5, boxstyle="round,pad=0,rounding_size=0.16"))
        issues2 = FIGURE_SAFETY.check_figure_overlaps(fig2, check_nodes=True)
        plt.close(fig2)
        self.assertTrue(any(x["kind"] == "NODE-NODE" for x in issues2), issues2)


class BackendPreferenceTests(unittest.TestCase):
    def test_set_get_clear_in_temp_config(self):
        script = SKILL / "scripts" / "nature_figure_backend.py"
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "backend.json"
            env = {**os.environ, "PLOTTING_CONFIG": str(cfg)}

            unset = subprocess.run([sys.executable, str(script), "get"], env=env, capture_output=True, text=True)
            self.assertEqual(unset.returncode, 1)

            set_py = subprocess.run(
                [sys.executable, str(script), "set", "python"], env=env, capture_output=True, text=True
            )
            self.assertEqual(set_py.returncode, 0)
            self.assertEqual(set_py.stdout.strip(), "python")

            get_py = subprocess.run([sys.executable, str(script), "get"], env=env, capture_output=True, text=True)
            self.assertEqual(get_py.returncode, 0)
            self.assertEqual(get_py.stdout.strip(), "python")

            clr = subprocess.run([sys.executable, str(script), "clear"], env=env, capture_output=True, text=True)
            self.assertEqual(clr.returncode, 0)

            after = subprocess.run([sys.executable, str(script), "get"], env=env, capture_output=True, text=True)
            self.assertEqual(after.returncode, 1)


class DoctorTests(unittest.TestCase):
    def test_doctor_json_runs_cleanly(self):
        script = SKILL / "scripts" / "doctor.py"
        proc = subprocess.run([sys.executable, str(script), "--json"], capture_output=True, text=True)
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        data = json.loads(proc.stdout)
        for key in ("os", "python", "python_ok", "python_modules", "r_packages", "ready"):
            self.assertIn(key, data)


class TemplateSmokeTests(unittest.TestCase):
    def test_volcano_demo_exports_and_passes_pdf_audit(self):
        script = SKILL / "scripts" / "plot_templates.py"
        with tempfile.TemporaryDirectory() as tmp:
            out_prefix = Path(tmp) / "volcano_demo"
            proc = subprocess.run(
                [sys.executable, str(script), "volcano", "--demo", "--out", str(out_prefix)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            pdf_path = Path(f"{out_prefix}.pdf")
            svg_path = Path(f"{out_prefix}.svg")
            self.assertTrue(svg_path.is_file() and svg_path.stat().st_size > 0)
            self.assertTrue(pdf_path.is_file() and pdf_path.stat().st_size > 0)
            audit = PDF_AUDIT.audit_pdf(pdf_path.read_bytes())
            self.assertTrue(audit["auditable"])
            self.assertEqual(audit["below_minimum_count"], 0, audit)


class BioCanvasTests(unittest.TestCase):
    def test_vector_composition_and_svg_namespace_isolation(self):
        bio_canvas = load_module("plotting_bio_canvas_test", SKILL / "scripts" / "bio_canvas.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "icons"
            custom_dir = root / "custom"
            custom_dir.mkdir(parents=True)
            icon_svg = custom_dir / "test_tube.svg"
            icon_svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                '<defs><linearGradient id="g1"><stop offset="0%" stop-color="#2B6CB0"/></linearGradient></defs>'
                '<rect x="6" y="2" width="12" height="20" fill="url(#g1)"/>'
                "</svg>",
                encoding="utf-8",
            )
            entries = bio_canvas.build_index(icon_root=root)
            self.assertEqual(len(entries), 1)
            hits = bio_canvas.search_icons("test_tube", limit=5, icon_root=root)
            self.assertEqual(len(hits), 1)

            canvas = bio_canvas.BioCanvas(width=400, height=200, icon_root=root)
            canvas.panel(20, 20, 360, 160, title="Panel A")
            canvas.place_icon("test_tube", x=80, y=60, w=48, h=48)
            canvas.place_icon("test_tube", x=200, y=60, w=48, h=48)
            out_svg = Path(tmp) / "schematic.svg"
            canvas.save(out_svg, render_png=False)

            svg_text = out_svg.read_text(encoding="utf-8")
            self.assertIn("ic1_g1", svg_text)
            self.assertIn("ic2_g1", svg_text)
            self.assertIn("Panel A", svg_text)
            self.assertTrue((Path(tmp) / "schematic.credits.txt").is_file())


class OpenRouterSchematicTests(unittest.TestCase):
    def test_dry_run_requires_no_network_or_api_key(self):
        script = SKILL / "scripts" / "generate_openrouter_schematic.py"
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--title",
                    "Test Mechanism",
                    "--abstract",
                    "A dry-run test for graphical abstract generation.",
                    "--panel-map",
                    "left: input; right: output",
                    "--outdir",
                    tmp,
                    "--dry-run",
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)


class RepoIntegrityTests(unittest.TestCase):
    def test_manifest_paths_exist(self):
        manifest_text = (SKILL / "manifest.yaml").read_text(encoding="utf-8")
        referenced = re.findall(r"(?:static|references|scripts)/[A-Za-z0-9_./-]+\.(?:md|py)", manifest_text)
        self.assertGreater(len(referenced), 15)
        for rel in referenced:
            self.assertTrue((SKILL / rel).is_file(), f"Missing path declared in manifest.yaml: {rel}")

    def test_evals_json_is_valid(self):
        data = json.loads((SKILL / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(data["skill_name"], "plotting")
        self.assertGreaterEqual(len(data["evals"]), 10)

    def test_no_personal_paths_or_secrets_leaked(self):
        forbidden = re.compile(r"(/home/sld\b|/Users/[^/]+/|\.local/share/plot-venv|sk-or-v1-[A-Za-z0-9]{10,})")
        for path in SKILL.rglob("*"):
            if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".pyc"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            m = forbidden.search(text)
            self.assertIsNone(m, f"Personal path or secret pattern found in {path}: {m.group(0) if m else ''}")


if __name__ == "__main__":
    unittest.main()

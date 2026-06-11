#!/usr/bin/env python3
"""Generate all workouts as combined A7 cards from swim-workouts-final.json.

Usage:
    python3 generate_all_workouts_a7.py            # clean
    python3 generate_all_workouts_a7.py --print    # grayscale
    python3 generate_all_workouts_a7.py --both     # both variants
"""

from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

from generate_a7_test import make_a7_preamble, render_workout_a7, compile_pdf

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "swim-workouts-final.json"
OUT_DIR = ROOT / "output" / "templates"


def tex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    out = text
    for old, new in replacements.items():
        out = out.replace(old, new)
    return out


def add_hyperref(preamble: str) -> str:
    needle = "\\usepackage{tikz}\n"
    if "hyperref" in preamble:
        return preamble
    return preamble.replace(needle, needle + "\\usepackage[hidelinks]{hyperref}\n")


def build_toc(workouts: list[dict]) -> list[str]:
    lines: list[str] = []
    per_page = 34
    for i, w in enumerate(workouts, 1):
        if (i - 1) % per_page == 0:
            if i > 1:
                lines.append(r"\vfill")
                lines.append(r"\clearpage")
                lines.append(r"\centering")
            title = "INHALTSVERZEICHNIS" if i == 1 else "INHALTSVERZEICHNIS (FORTS.)"
            lines.append(rf"{{\color{{zone_recovery}}\fontsize{{11.5}}{{12.8}}\selectfont\bfseries {title}}}\\[0.5mm]")

        raw_title = (w.get("title") or f"Workout {i}").lstrip("* ").strip().upper()
        safe_title = tex_escape(raw_title)
        lines.append(rf"{{\fontsize{{5.7}}{{6.2}}\selectfont {i:02d}. \hyperlink{{wk:{i}}}{{{safe_title}}}}}\\[-0.15mm]")

    lines.append(r"\vfill")
    lines.append(r"\clearpage")
    lines.append(r"\centering")
    return lines


def generate(print_mode: bool = False) -> Path:
    variant = "print" if print_mode else "clean"
    out_tex = OUT_DIR / f"all-workouts-a7-{variant}.tex"

    workouts = json.loads(DATA.read_text(encoding="utf-8"))
    print(f"  [{variant}] generating {len(workouts)} workouts...")

    preamble = add_hyperref(make_a7_preamble(print_mode))
    parts = [preamble, r"\begin{document}", r"\centering"]
    parts.extend(build_toc(workouts))

    for i, w in enumerate(workouts):
        title = (w.get("title") or f"Workout {i+1}").lstrip("* ").strip()
        print(f"    [{variant}] {i+1:02d}/{len(workouts)} {title}")
        parts.append(rf"\hypertarget{{wk:{i+1}}}{{}}")
        parts.append(render_workout_a7(w))
        if i < len(workouts) - 1:
            parts.append("\\clearpage\n\\centering")
    parts.append(r"\end{document}")

    out_tex.write_text("\n".join(parts), encoding="utf-8")
    print(f"  LaTeX: {out_tex.name}")

    pdf = compile_pdf(out_tex)
    if pdf.exists():
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        for line in info.stdout.splitlines():
            if line.startswith("Pages:"):
                print(f"  {line.strip()}")
        print(f"  PDF:   {pdf.name}  ✓")
    return pdf


def main() -> None:
    args = sys.argv[1:]
    do_print = "--print" in args
    do_both = "--both" in args

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if do_both:
        generate(False)
        generate(True)
        return
    generate(do_print)


if __name__ == "__main__":
    main()

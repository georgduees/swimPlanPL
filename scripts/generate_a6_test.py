#!/usr/bin/env python3
"""A6 bottle-card test — generates a single workout as an A6 (105×148mm) card.

Usage:
    python3 generate_a6_test.py [workout_index]   default: 17 (GA1 10x200)
    python3 generate_a6_test.py --print           grayscale
    python3 generate_a6_test.py 25 --print
"""

from __future__ import annotations
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
DATA    = ROOT / "data" / "swim-workouts-final.json"
OUT_DIR = ROOT / "output" / "templates"

# ─── reuse helpers from the main generator ───────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_all_workouts_atomic as _gen
from generate_all_workouts_atomic import (
    group_segments, to_int, fmt_total, clean, ascii_ger, tex_esc, norm, get_desc,
    assign_zone, infer_section, infer_type, fmt_m,
    CLEAN_COLORS, PRINT_COLORS,
)

# For A6, keep text compact but allow meaningful multiline descriptions.
_orig_clean = _gen.clean
def _clean_a6(text, maxlen=80):
  return _orig_clean(text, min(maxlen, 52))
_gen.clean = _clean_a6

# ─── A6 preamble (readability-focused variant) ────────────────────────────────

A6_PREAMBLE = r"""% Auto-generated A6 bottle card — DO NOT EDIT MANUALLY
\documentclass[8pt]{article}
\usepackage[paperwidth=105mm, paperheight=148mm, top=2.4mm, bottom=2.4mm, left=2.4mm, right=2.4mm]{geometry}
\usepackage[default]{sourcesanspro}
\usepackage[T1]{fontenc}
\usepackage{xcolor}
\usepackage{eso-pic}
\usepackage{tikz}
\pdfpagewidth=105mm
\pdfpageheight=148mm
\special{papersize=105mm,148mm}

\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}

%%COLORS%%

\newlength{\blockwidth}
\newlength{\marBlockRule}
\newlength{\marBlockInner}
\newlength{\marSpacingBlocks}
\newlength{\marHeaderBottom}
\newlength{\marBlockTitleGap}
\newlength{\marBlockFooter}
\newlength{\blockHeaderWidth}
\newlength{\blockContentWidth}

\setlength{\marBlockRule}{0.9pt}
\setlength{\marBlockInner}{0.35mm}
\setlength{\marSpacingBlocks}{0.16mm}
\setlength{\marHeaderBottom}{1.0mm}
\setlength{\marBlockTitleGap}{0.25mm}
\setlength{\marBlockFooter}{0.8mm}

\AddToShipoutPictureBG{%
  \begin{tikzpicture}[overlay, remember picture]
    \draw[zone_recovery, line width=1.6pt, rounded corners=4pt]
      ([xshift=1.8mm, yshift=1.8mm]current page.south west)
      rectangle
      ([xshift=-1.8mm, yshift=-1.8mm]current page.north east);
  \end{tikzpicture}%
}

\newcommand{\mHeader}[3]{%
  {\color{zone_recovery}\fontsize{17.8}{19.2}\selectfont\bfseries #1}\\ [0.6mm]%
  {\color{zone_recovery}\fontsize{12.4}{13.6}\selectfont\bfseries #2 \enspace$\cdot$\enspace #3}%
  \vspace{\marHeaderBottom}%
}

% #1 color  #2 section  #3 dist  #4 pause  #5 type  #6 main  #7 desc  #8 cumulative
\newcommand{\mBlock}[8]{%
  \setlength{\blockwidth}{\textwidth}%
  \setlength{\blockHeaderWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner - 0.4mm\relax}%
  \setlength{\blockContentWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner\relax}%
    \begin{minipage}[t]{\dimexpr\blockwidth - 2\marBlockRule}
      \setlength{\fboxsep}{0pt}%
      \colorbox{#1}{%
        \parbox[t]{\dimexpr\blockwidth - 2\marBlockRule\relax}{%
          \vspace{0.35mm}\hspace*{\marBlockInner}%
          \parbox[t]{\blockHeaderWidth}{%
            \color{white}\fontsize{8.2}{9.2}\selectfont%
            \makebox[\dimexpr26\blockHeaderWidth/100\relax][l]{\bfseries #2}%
            \makebox[\dimexpr52\blockHeaderWidth/100\relax][c]{\textbf{#3} \enspace\textbar\enspace #5 \enspace\textbar\enspace P: #4}%
            \makebox[\dimexpr22\blockHeaderWidth/100\relax][r]{\textbf{#8}}}%
          \vspace{0.35mm}%
        }%
      }%
      \par%
      \vspace{\marBlockInner}%
      {\noindent\begin{minipage}[t]{\blockContentWidth}\centering\fontsize{13.6}{14.8}\selectfont\bfseries #6\end{minipage}\par}%
      \vspace{\marBlockTitleGap}%
      {\noindent\begin{minipage}[t]{\blockContentWidth}\centering\fontsize{8.3}{9.2}\selectfont\normalfont #7\end{minipage}\par}%
      \vspace{\marBlockFooter}%
    \end{minipage}%
  }%
  \vspace{\marSpacingBlocks}%
}

% #1 color  #2 section  #3 dist  #4 pause  #5 type  #6 main  #7 desc  #8 cumulative  #9 gesamt
\newcommand{\mBlockFinal}[9]{%
  \setlength{\blockwidth}{\textwidth}%
  \setlength{\blockHeaderWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner - 0.4mm\relax}%
  \setlength{\blockContentWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner\relax}%
  \setlength{\fboxsep}{0pt}%
  \setlength{\fboxrule}{\marBlockRule}%
  \fcolorbox{#1}{white}{%
    \begin{minipage}[t]{\dimexpr\blockwidth - 2\marBlockRule}
      \setlength{\fboxsep}{0pt}%
      \colorbox{#1}{%
        \parbox[t]{\dimexpr\blockwidth - 2\marBlockRule\relax}{%
          \vspace{0.35mm}\hspace*{\marBlockInner}%
          \parbox[t]{\blockHeaderWidth}{%
            \color{white}\fontsize{8.2}{9.2}\selectfont%
            \makebox[\dimexpr26\blockHeaderWidth/100\relax][l]{\bfseries #2}%
            \makebox[\dimexpr52\blockHeaderWidth/100\relax][c]{\textbf{#3} \enspace\textbar\enspace #5 \enspace\textbar\enspace P: #4}%
            \makebox[\dimexpr22\blockHeaderWidth/100\relax][r]{\textbf{#8}}}%
          \vspace{0.35mm}%
        }%
      }%
      \par%
      \vspace{\marBlockInner}%
      {\noindent\begin{minipage}[t]{\blockContentWidth}\centering\fontsize{13.6}{14.8}\selectfont\bfseries #6\end{minipage}\par}%
      \vspace{\marBlockTitleGap}%
      {\noindent\begin{minipage}[t]{\blockContentWidth}\centering\fontsize{8.3}{9.2}\selectfont\normalfont #7\end{minipage}\par}%
      \vspace{0.5mm}%
      {\noindent\begin{minipage}[t]{\blockContentWidth}\centering\bfseries\fontsize{11.8}{13}\selectfont GESAMT: #9\end{minipage}\par}%
      \vspace{0.8mm}%
      \vspace{\marBlockFooter}%
    \end{minipage}%
  }%
}

\newcommand{\mClosingQuote}[2]{%
  {\fontsize{8.8}{9.8}\selectfont\itshape #1\hfill{\fontsize{7.8}{8.8}\selectfont\bfseries #2}}%
}
"""

def compress_groups_a6(groups: list[dict]) -> list[dict]:
  """Keep all grouped blocks so no A5 information gets dropped."""
  return groups

def group_segments_full_a6(wf: list) -> list:
  """Like base grouping, but without MAX=6 truncation."""
  active = [s for s in wf
            if s.get("type") != "Rest" and to_int(s.get("Distance"), 0) > 0]
  if not active:
    return []

  groups: list[dict] = []
  cur: dict | None = None
  for s in active:
    key = (str(s.get("StrokeType") or ""), get_desc(s)[:35])
    rest = to_int(s.get("Rest"), 0)
    seg_distance = to_int(s.get("Repeat"), 1) * to_int(s.get("Distance"), 0)
    if cur and cur["_key"] == key:
      cur["_dist"] += seg_distance
      cur["_segs"].append(s)
      if rest > cur["_rest"]:
        cur["_rest"] = rest
    else:
      if cur:
        groups.append(cur)
      cur = {
        "_key": key,
        "_dist": seg_distance,
        "_segs": [s],
        "_stroke": str(s.get("StrokeType") or ""),
        "_desc": get_desc(s),
        "_power": s.get("OnPower") or s.get("Power") or 88,
        "_rest": rest,
      }
  if cur:
    groups.append(cur)

  # Propagate explicit rest segment durations to preceding active block.
  for s in wf:
    if s.get("type") == "Rest" and to_int(s.get("Duration"), 0) >= 20:
      dur = to_int(s.get("Duration"))
      for g in reversed(groups):
        if g["_rest"] == 0:
          g["_rest"] = dur
        break

  return groups

def render_main_a6(g: dict) -> str:
  if g.get("_main_override"):
    return g["_main_override"]
  segs = g["_segs"]
  if len(segs) == 1:
    s = segs[0]
    rep = to_int(s.get("Repeat"), 1)
    d = to_int(s.get("Distance"), 0)
    if rep > 1:
      return f"{rep} x {d}m"
    return f"{d}m"

  steps = []
  for i, s in enumerate(segs[:2], 1):
    d = to_int(s.get("Distance"), 0)
    rep = to_int(s.get("Repeat"), 1)
    steps.append(f"{i}:{rep * d}m")
  main = " | ".join(steps)
  if len(segs) > 2:
    main += " +"
  return main

def render_desc_a6(g: dict) -> str:
  if g.get("_desc_override"):
    return g["_desc_override"]
  descs = [get_desc(s) for s in g["_segs"] if get_desc(s)]
  if not descs:
    return ""
  merged = " | ".join(dict.fromkeys(descs))
  return tex_esc(ascii_ger(norm(merged)))

def _group_sig(g: dict) -> tuple:
  return (
    g.get("_dist", 0),
    g.get("_rest", 0),
    (g.get("_stroke") or ""),
    (g.get("_desc") or ""),
  )

def compress_repeating_groups_a6(groups: list[dict]) -> list[dict]:
  """Compress strict adjacent repeated windows into one series block."""
  out: list[dict] = []
  i = 0
  while i < len(groups):
    best: tuple[int, int] | None = None  # (L, reps)
    best_gain = 0
    max_l = min(6, (len(groups) - i) // 2)
    for L in range(2, max_l + 1):
      pat = groups[i:i+L]
      reps = 1
      j = i + L
      while j + L <= len(groups) and [_group_sig(x) for x in groups[j:j+L]] == [_group_sig(x) for x in pat]:
        reps += 1
        j += L
      if reps >= 2:
        gain = L * reps - 1
        if gain > best_gain:
          best_gain = gain
          best = (L, reps)

    if not best:
      out.append(groups[i])
      i += 1
      continue

    L, reps = best
    pat = groups[i:i+L]
    total_dist = sum(x.get("_dist", 0) for x in pat) * reps
    max_rest = max((x.get("_rest", 0) for x in pat), default=0)
    preview = " | ".join(render_main_a6(x) for x in pat[:4])
    if len(pat) > 4:
      preview += " | ..."
    series_desc = f"{reps}x ({preview})"

    out.append({
      "_dist": total_dist,
      "_rest": max_rest,
      "_stroke": pat[0].get("_stroke", ""),
      "_desc": pat[0].get("_desc", "Serie"),
      "_power": pat[0].get("_power", 88),
      "_segs": pat[0].get("_segs", []),
      "_main_override": f"{reps}x Serie",
      "_desc_override": tex_esc(ascii_ger(series_desc)),
    })
    i += L * reps

  return out

def _render_workout_from_groups_a6(title: str, hdr: str, q_txt: str, q_src: str, groups: list[dict]) -> str:
  if not groups:
    return f"\\mHeader{{{title}}}{{{hdr}}}{{Swim}}\n\n\\mClosingQuote{{{q_txt}}}{{{q_src}}}"

  lines = [f"\\mHeader{{{title}}}{{{hdr}}}{{Swim}}\n"]
  lines.append(f"\\mClosingQuote{{{q_txt}}}{{{q_src}}}")
  lines.append("")
  n = len(groups)
  cumulative = 0
  for i, g in enumerate(groups):
    zone = assign_zone(g["_desc"], g["_stroke"], g["_power"], i, n)
    section = infer_section(g, i, n)
    typ = infer_type(g)
    dist_l = fmt_m(g["_dist"])
    cumulative += g["_dist"]
    cumulative_l = fmt_m(cumulative)
    pause = f"{g['_rest']}s" if g["_rest"] > 0 else "-"
    main = tex_esc(ascii_ger(render_main_a6(g)))
    desc = render_desc_a6(g)
    if i == n - 1:
      lines.append(
        f"\\mBlockFinal{{{zone}}}\n"
        f"  {{{section}}}\n"
        f"  {{{dist_l}}}\n"
        f"  {{{pause}}}\n"
        f"  {{{typ}}}\n"
        f"  {{{main}}}\n"
        f"  {{{desc}}}\n"
        f"  {{{cumulative_l}}}\n"
        f"  {{{hdr}}}"
      )
    else:
      lines.append(
        f"\\mBlock{{{zone}}}\n"
        f"  {{{section}}}\n"
        f"  {{{dist_l}}}\n"
        f"  {{{pause}}}\n"
        f"  {{{typ}}}\n"
        f"  {{{main}}}\n"
        f"  {{{desc}}}\n"
        f"  {{{cumulative_l}}}"
      )
    lines.append("")
  return "\n".join(lines)

_ONE_PAGE_CACHE: dict[str, int] = {}

def _estimate_pages_for_body_a6(body: str) -> int:
  key = hashlib.sha1(body.encode("utf-8")).hexdigest()
  if key in _ONE_PAGE_CACHE:
    return _ONE_PAGE_CACHE[key]

  preamble = make_a6_preamble(False)
  tex = "\n".join([preamble, r"\begin{document}", r"\centering", body, r"\end{document}"])
  with tempfile.TemporaryDirectory(prefix="a6fit-") as tmp:
    tmp_path = Path(tmp)
    tex_path = tmp_path / "fit.tex"
    tex_path.write_text(tex, encoding="utf-8")
    for _ in range(2):
      try:
        subprocess.run(
          ["pdflatex", "-interaction=nonstopmode", "-output-directory", str(tmp_path), str(tex_path)],
          stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL,
          timeout=20,
          check=False,
        )
      except subprocess.TimeoutExpired:
        _ONE_PAGE_CACHE[key] = 99
        return 99
    pdf = tmp_path / "fit.pdf"
    if not pdf.exists():
      pages = 99
    else:
      info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
      pages = 99
      for line in info.stdout.splitlines():
        if line.startswith("Pages:"):
          pages = int(line.split(":", 1)[1].strip())
          break

  _ONE_PAGE_CACHE[key] = pages
  return pages

def render_workout_a6(w: dict) -> str:
  raw_title = (w.get("title") or "Workout").lstrip("* ").strip()
  title = clean(raw_title, 22).upper()
  dist = to_int(w.get("distance_m"), 0)
  dur = to_int(w.get("duration_min"), 0)
  hdr = fmt_total(dist, dur)

  quote = w.get("quote") or {}
  q_txt = tex_esc(ascii_ger(norm(quote.get("text") or "Keep swimming.")))
  q_src = ascii_ger(norm(quote.get("source") or "Unbekannt"))
  if not q_src.startswith("---"):
    q_src = "--- " + q_src
  q_src = tex_esc(q_src)

  wf = w.get("workoutFile") or []
  groups_full = compress_groups_a6(group_segments_full_a6(wf))
  if not groups_full:
    return f"\\mHeader{{{title}}}{{{hdr}}}{{Swim}}\n\n\\mClosingQuote{{{q_txt}}}{{{q_src}}}"

  groups = groups_full
  if len(groups_full) > 8:
    groups_compressed = compress_repeating_groups_a6(groups_full)
    if len(groups_compressed) < len(groups_full):
      test_body = _render_workout_from_groups_a6(title, hdr, q_txt, q_src, groups_compressed)
      if _estimate_pages_for_body_a6(test_body) == 1:
        groups = groups_compressed

  return _render_workout_from_groups_a6(title, hdr, q_txt, q_src, groups)

def make_a6_preamble(print_mode: bool = False) -> str:
    colors = PRINT_COLORS if print_mode else CLEAN_COLORS
    return A6_PREAMBLE.replace("%%COLORS%%", colors)

def compile_pdf(tex_path: Path) -> Path:
    pdf = tex_path.with_suffix(".pdf")
    for _ in range(2):
        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode",
             "-output-directory", str(OUT_DIR), str(tex_path)],
            capture_output=True, text=True, timeout=120,
        )
    if not pdf.exists():
        print("  COMPILE ERRORS:")
        for line in result.stdout.splitlines():
            if "!" in line or "Error" in line:
                print("  ", line)
    return pdf

def generate(workout_idx: int = 17, print_mode: bool = False) -> Path:
    variant = "print" if print_mode else "clean"
    out_tex = OUT_DIR / f"a6-test-{variant}.tex"

    workouts = json.loads(DATA.read_text(encoding="utf-8"))
    w = workouts[workout_idx]
    title = (w.get("title") or "Workout").lstrip("* ").strip()
    print(f"  [{variant}] A6 test: [{workout_idx}] {title}")

    preamble = make_a6_preamble(print_mode)
    body = render_workout_a6(w)

    tex = "\n".join([preamble, r"\begin{document}", r"\centering", body, r"\end{document}"])
    out_tex.write_text(tex, encoding="utf-8")
    print(f"  LaTeX: {out_tex.name}")

    pdf = compile_pdf(out_tex)
    if pdf.exists():
        import subprocess as sp
        info = sp.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        for line in info.stdout.splitlines():
            if "Pages" in line:
                print(f"  {line.strip()}")
        print(f"  PDF:   {pdf.name}  ✓")
    return pdf

if __name__ == "__main__":
    args = sys.argv[1:]
    print_mode = "--print" in args
    args = [a for a in args if not a.startswith("--")]
    idx = int(args[0]) if args else 17

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generate(idx, print_mode)

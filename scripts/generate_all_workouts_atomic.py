#!/usr/bin/env python3
"""Generate all 68 workouts as atomic A5 cards — combined single PDF.

Usage:
    python3 generate_all_workouts_atomic.py            # color (clean) version
    python3 generate_all_workouts_atomic.py --print    # grayscale print version
    python3 generate_all_workouts_atomic.py --both     # both variants
"""

from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
DATA    = ROOT / "data" / "swim-workouts-final.json"
OUT_DIR = ROOT / "output" / "templates"

# ─── Text utilities ───────────────────────────────────────────────────────────

def to_int(v, d=0):
    try:    return int(float(v))
    except: return d

def norm(text):
    return " ".join(str(text or "").replace("\n", " ").split())

def ascii_ger(text: str) -> str:
    for a, b in [("ß","ss"),("ä","ae"),("ö","oe"),("ü","ue"),
                 ("Ä","Ae"),("Ö","Oe"),("Ü","Ue")]:
        text = text.replace(a, b)
    return text

def tex_esc(text: str) -> str:
    for a, b in [("\\",r"\textbackslash{}"),("&",r"\&"),("%",r"\%"),
                 ("$",r"\$"),("#",r"\#"),("_",r"\_"),("{",r"\{"),("}", r"\}")]:
        text = text.replace(a, b)
    return text

def clean(text: str, maxlen: int = 80) -> str:
    t = tex_esc(ascii_ger(norm(text)))
    if len(t) > maxlen:
        t = t[:maxlen - 3].rstrip() + "..."
    return t

def seg_dist(s: dict) -> int:
    return to_int(s.get("Repeat"), 1) * to_int(s.get("Distance"), 0)

def fmt_m(m: int) -> str:
    return f"{m}\\,m"

def fmt_total(dist: int, dur: int) -> str:
    d_str = f"{dist:,}".replace(",", ".")
    return rf"{d_str}\,m \enspace$\cdot$\enspace {dur}min"

def get_desc(s: dict) -> str:
    return norm(s.get("Description") or s.get("description") or "")

def is_broken_desc(text: str) -> bool:
    return (text or "").strip().startswith('class="blueprint-card-meta"')

# ─── Zone assignment ──────────────────────────────────────────────────────────

def assign_zone(desc: str, stroke: str, power, idx: int, n: int) -> str:
    d = (desc or "").upper()
    s = (stroke or "").upper()
    p = to_int(power, 88)
    frac = idx / max(n - 1, 1)

    if frac <= 0.18 or any(k in d for k in ("EINSCHW", "WARMUP")):
        return "zone_recovery"
    if frac >= 0.82 or any(k in d for k in ("AUSSCHW", "COOLDOWN")):
        return "zone_recovery"
    if ("DRILL" in s or s == "IM"
            or any(k in d for k in ("TECHNIK","UBUNG","UEBUNG","SCULLING","MINILAG"))):
        return "zone_technique"
    if any(k in d for k in ("KRAFT","PADDLES","KA ","FALLSCHIRM","WIDERSTAND","FUSSFESSEL")):
        return "zone_strength"
    if p >= 104 or any(k in d for k in ("GA2","SCHWELLE","VO2","SPRINT","RACEPREP")):
        return "zone_endurance2"
    return "zone_endurance1"

# ─── Segment grouping ─────────────────────────────────────────────────────────

def group_segments(wf: list) -> list:
    """Reduce workoutFile to at most 6 display blocks."""
    active = [s for s in wf
              if s.get("type") != "Rest" and to_int(s.get("Distance"), 0) > 0]
    if not active:
        return []

    # Merge consecutive segments with same StrokeType + description key
    groups: list[dict] = []
    cur: dict | None = None
    for s in active:
        key = (str(s.get("StrokeType") or ""), get_desc(s)[:35])
        rest = to_int(s.get("Rest"), 0)
        if cur and cur["_key"] == key:
            cur["_dist"] += seg_dist(s)
            cur["_segs"].append(s)
            if rest > cur["_rest"]:
                cur["_rest"] = rest
        else:
            if cur:
                groups.append(cur)
            cur = {
                "_key":    key,
                "_dist":   seg_dist(s),
                "_segs":   [s],
                "_stroke": str(s.get("StrokeType") or ""),
                "_desc":   get_desc(s),
                "_power":  s.get("OnPower") or s.get("Power") or 88,
                "_rest":   rest,
            }
    if cur:
        groups.append(cur)

    # Also propagate Rest-segment durations as pause for preceding blocks
    for i, s in enumerate(wf):
        if s.get("type") == "Rest" and to_int(s.get("Duration"), 0) >= 20:
            # Find the active group this rest belongs to (prev active seg)
            dur = to_int(s.get("Duration"))
            # Look backwards for a matching group
            for g in reversed(groups):
                if g["_rest"] == 0:
                    g["_rest"] = dur
                break

    MAX = 6
    if len(groups) <= MAX:
        return groups

    start, end, middle = groups[0], groups[-1], groups[1:-1]
    keep_set = set(id(g) for g in
                   sorted(middle, key=lambda g: g["_dist"], reverse=True)[:MAX - 2])
    return [start] + [g for g in middle if id(g) in keep_set] + [end]

# ─── Block rendering ──────────────────────────────────────────────────────────

def infer_section(g: dict, idx: int, n: int) -> str:
    d = g["_desc"].upper()
    s = g["_stroke"].upper()
    if idx == 0:
        return "EINSCHWIMMEN"
    if idx == n - 1:
        return "AUSSCHWIMMEN"
    if "DRILL" in s or s == "IM" or any(k in d for k in ("TECHNIK","UBUNG","UEBUNG","SCULLING","MINILAG")):
        return "TECHNIK"
    if any(k in d for k in ("KRAFT","PADDLES","KA ")):
        return "KRAFT"
    if "PYRAMIDE" in d or "TREPPE" in d:
        return "PYRAMIDE"
    return f"BLOCK {idx}"

def infer_type(g: dict) -> str:
    d = g["_desc"].upper()
    s = g["_stroke"].upper()
    p = to_int(g["_power"], 88)
    if "DRILL" in s or s == "IM" or any(k in d for k in ("TECHNIK","UBUNG","UEBUNG")):
        return "Technik"
    if any(k in d for k in ("KRAFT","PADDLES","KA")):
        return "Kraft"
    if p >= 110 or "SPRINT" in d:
        return "Sprint"
    if p >= 104 or any(k in d for k in ("GA2","SCHWELLE")):
        return "GA2"
    if p >= 97 or "VO2" in d:
        return "VO2max"
    if any(k in d for k in ("LOCKER","EASY","REKOM","RECOVERY")):
        return "Recovery"
    return "GA1"

def render_main(g: dict) -> str:
    segs = g["_segs"]
    if len(segs) == 1:
        s = segs[0]
        rep = to_int(s.get("Repeat"), 1)
        d   = to_int(s.get("Distance"), 0)
        desc = get_desc(s)
        if rep > 1:
            return clean(f"{rep} x {d}m {desc}", 70)
        return clean(f"{d}m {desc}" if desc else f"{d}m", 70)

    # Multiple segs merged: build step notation (up to 3 steps)
    steps = []
    for i, s in enumerate(segs[:3], 1):
        d   = to_int(s.get("Distance"), 0)
        rep = to_int(s.get("Repeat"), 1)
        sub = get_desc(s)[:22]
        steps.append(f"{i}: {rep * d}m {sub}".rstrip())
    main = " | ".join(steps)
    if len(segs) > 3:
        main += f" | (+{len(segs)-3})"
    return tex_esc(ascii_ger(main[:78]))

def render_desc(g: dict) -> str:
    descs = list(dict.fromkeys(get_desc(s) for s in g["_segs"] if get_desc(s)))
    desc = "; ".join(descs[:2])
    return clean(desc, 78) if desc else ""

def render_block(g: dict, idx: int, n: int, is_last: bool,
                 workout_dist: int, workout_dur: int) -> str:
    zone   = assign_zone(g["_desc"], g["_stroke"], g["_power"], idx, n)
    section = infer_section(g, idx, n)
    typ    = infer_type(g)
    dist_l = fmt_m(g["_dist"])
    rest   = g["_rest"]
    pause  = f"{rest}s" if rest > 0 else "keine"
    main   = render_main(g)
    desc   = render_desc(g)

    if is_last:
        total = fmt_total(workout_dist, workout_dur)
        return (
            f"\\mBlockFinal{{{zone}}}\n"
            f"  {{{section}}}\n"
            f"  {{{dist_l}}}\n"
            f"  {{{pause}}}\n"
            f"  {{Recovery}}\n"
            f"  {{{main}}}\n"
            f"  {{{desc}}}\n"
            f"  {{{total}}}"
        )

    return (
        f"\\mBlock{{{zone}}}\n"
        f"  {{{section}}}\n"
        f"  {{{dist_l}}}\n"
        f"  {{{pause}}}\n"
        f"  {{{typ}}}\n"
        f"  {{{main}}}\n"
        f"  {{{desc}}}"
    )

# ─── Full workout page ────────────────────────────────────────────────────────

def render_workout(w: dict) -> str:
    raw_title = (w.get("title") or "Workout").lstrip("* ").strip()
    title = clean(raw_title, 30).upper()
    dist  = to_int(w.get("distance_m"), 0)
    dur   = to_int(w.get("duration_min"), 0)
    hdr   = fmt_total(dist, dur)

    quote = w.get("quote") or {}
    q_raw = quote.get("text") or "Keep swimming."
    q_txt = clean(q_raw, 100)
    q_src = ascii_ger(norm(quote.get("source") or "Unbekannt"))
    if not q_src.startswith("---"):
        q_src = "--- " + q_src
    q_src = tex_esc(q_src)

    wf     = w.get("workoutFile") or []
    groups = group_segments(wf)

    if not groups:
        return (
            f"\\mHeader{{{title}}}{{{hdr}}}{{Schwimmen}}\n\n"
            f"\\mClosingQuote{{{q_txt}}}{{{q_src}}}"
        )

    lines = [f"\\mHeader{{{title}}}{{{hdr}}}{{Schwimmen}}\n"]
    n = len(groups)
    for i, g in enumerate(groups):
        lines.append(render_block(g, i, n, i == n - 1, dist, dur))
        lines.append("")
    lines.append(f"\\mClosingQuote{{{q_txt}}}{{{q_src}}}")
    return "\n".join(lines)

# ─── LaTeX preamble ───────────────────────────────────────────────────────────

CLEAN_COLORS = r"""
\definecolor{zone_recovery}{RGB}{0,80,180}
\definecolor{zone_technique}{RGB}{215,105,0}
\definecolor{zone_endurance1}{RGB}{0,125,50}
\definecolor{zone_endurance2}{RGB}{180,0,0}
\definecolor{zone_strength}{RGB}{30,30,30}
\definecolor{zone_highlight}{RGB}{255,248,190}"""

PRINT_COLORS = r"""
\definecolor{zone_recovery}{gray}{0.18}
\definecolor{zone_technique}{gray}{0.32}
\definecolor{zone_endurance1}{gray}{0.28}
\definecolor{zone_endurance2}{gray}{0.40}
\definecolor{zone_strength}{gray}{0.52}
\definecolor{zone_highlight}{gray}{0.92}"""

PREAMBLE = r"""% Auto-generated: all workouts combined — DO NOT EDIT MANUALLY
\documentclass[a5paper,10pt]{article}
\usepackage[a5paper, top=5mm, bottom=5mm, left=5mm, right=5mm]{geometry}
\usepackage[default]{sourcesanspro}
\usepackage[T1]{fontenc}
\usepackage{xcolor}
\usepackage{eso-pic}
\usepackage{tikz}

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

\setlength{\marBlockRule}{1.3pt}
\setlength{\marBlockInner}{0.8mm}
\setlength{\marSpacingBlocks}{0.35mm}
\setlength{\marHeaderBottom}{0.8mm}
\setlength{\marBlockTitleGap}{0.4mm}
\setlength{\marBlockFooter}{0.3mm}

\AddToShipoutPictureBG{%
  \begin{tikzpicture}[overlay, remember picture]
    \draw[zone_recovery, line width=2.2pt, rounded corners=6pt]
      ([xshift=2.2mm, yshift=2.2mm]current page.south west)
      rectangle
      ([xshift=-2.2mm, yshift=-2.2mm]current page.north east);
  \end{tikzpicture}%
}

\newcommand{\mHeader}[3]{%
  {\color{zone_recovery}\fontsize{17}{19}\selectfont\bfseries #1}\\ [0.5mm]%
  {\color{zone_recovery}\fontsize{11.5}{13}\selectfont\bfseries #2 \enspace$\cdot$\enspace #3}%
  \vspace{\marHeaderBottom}%
}

% #1 color  #2 section  #3 dist  #4 pause  #5 type  #6 main  #7 desc
\newcommand{\mBlock}[7]{%
  \setlength{\blockwidth}{\textwidth}%
  \setlength{\blockHeaderWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner - 1mm\relax}%
    \begin{minipage}[t]{\dimexpr\blockwidth - 2\marBlockRule}
      \colorbox{#1}{%
        \parbox[t]{\dimexpr\blockwidth - 2\marBlockRule\relax}{%
          \vspace{0.4mm}\hspace*{\marBlockInner}%
          \parbox[t]{\blockHeaderWidth}{\raggedright\color{white}\bfseries\small #2 \hfill \textbf{#3}\\
          \color{white}\normalfont\fontsize{9}{10.2}\selectfont Pause: #4 \enspace\textbar\enspace Typ: #5}%
          \vspace{0.4mm}%
        }%
      }%
      \vspace{\marBlockInner}\centering%
      {\fontsize{13.8}{15.2}\selectfont\bfseries #6} \\[\marBlockTitleGap]%
      {\fontsize{9}{10.2}\selectfont\bfseries PAUSE JETZT: #4}\\[0.2mm]%
      {\fontsize{8.8}{10}\selectfont\normalfont #7}%
      \vspace{\marBlockFooter}%
    \end{minipage}%
  }%
  \vspace{\marSpacingBlocks}%
}

% #1 color  #2 section  #3 dist  #4 pause  #5 type  #6 main  #7 desc  #8 gesamt
\newcommand{\mBlockFinal}[8]{%
  \setlength{\blockwidth}{\textwidth}%
  \setlength{\blockHeaderWidth}{\dimexpr\blockwidth - 2\marBlockRule - 2\marBlockInner - 1mm\relax}%
  \setlength{\fboxsep}{0pt}%
  \setlength{\fboxrule}{\marBlockRule}%
  \fcolorbox{#1}{zone_highlight}{%
    \begin{minipage}[t]{\dimexpr\blockwidth - 2\marBlockRule}
      \colorbox{#1}{%
        \parbox[t]{\dimexpr\blockwidth - 2\marBlockRule\relax}{%
          \vspace{0.4mm}\hspace*{\marBlockInner}%
          \parbox[t]{\blockHeaderWidth}{\raggedright\color{white}\bfseries\small #2 \hfill \textbf{#3}\\
          \color{white}\normalfont\fontsize{9}{10.2}\selectfont Pause: #4 \enspace\textbar\enspace Typ: #5}%
          \vspace{0.4mm}%
        }%
      }%
      \vspace{\marBlockInner}\centering%
      {\fontsize{13.8}{15.2}\selectfont\bfseries #6} \\[\marBlockTitleGap]%
      {\fontsize{9}{10.2}\selectfont\bfseries PAUSE JETZT: #4}\\[0.2mm]%
      {\fontsize{8.8}{10}\selectfont\normalfont #7} \\[0.35mm]%
      {\bfseries\fontsize{12.5}{14}\selectfont GESAMT: #8}%
      \vspace{\marBlockFooter}%
    \end{minipage}%
  }%
}

\newcommand{\mClosingQuote}[2]{%
  \vspace{0.3mm}%
  {\color{zone_recovery}\rule{0.68\textwidth}{0.45pt}}\\[0.2mm]%
  {\fontsize{9.4}{10.8}\selectfont\itshape #1}\\[0.1mm]%
  {\fontsize{8.2}{9.4}\selectfont\bfseries #2}%
}
"""

def make_preamble(print_mode: bool = False) -> str:
    return PREAMBLE.replace("%%COLORS%%", PRINT_COLORS if print_mode else CLEAN_COLORS)

# ─── Compile helper ───────────────────────────────────────────────────────────

def compile_pdf(tex_path: Path) -> Path:
    pdf = tex_path.with_suffix(".pdf")
    for _ in range(2):          # two passes for stable TikZ/eso-pic
        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode",
             "-output-directory", str(OUT_DIR), str(tex_path)],
            capture_output=True, text=True, timeout=600,
        )
    if not pdf.exists():
        print("  COMPILE ERRORS:")
        for line in result.stdout.splitlines():
            if "!" in line or "Error" in line:
                print("  ", line)
    return pdf

# ─── Main ─────────────────────────────────────────────────────────────────────

def generate(print_mode: bool = False) -> Path:
    variant  = "print" if print_mode else "clean"
    out_tex  = OUT_DIR / f"all-workouts-{variant}.tex"

    workouts = json.loads(DATA.read_text(encoding="utf-8"))
    print(f"  [{variant}] generating {len(workouts)} pages...")

    preamble = make_preamble(print_mode)
    parts    = [preamble, r"\begin{document}", r"\centering"]

    for i, w in enumerate(workouts):
        parts.append(render_workout(w))
        if i < len(workouts) - 1:
            parts.append("\\clearpage\n\\centering")

    parts.append(r"\end{document}")
    out_tex.write_text("\n".join(parts), encoding="utf-8")
    print(f"  LaTeX: {out_tex.name}")

    pdf = compile_pdf(out_tex)
    if pdf.exists():
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        pages = next((l for l in info.stdout.splitlines() if "Pages" in l), "")
        print(f"  PDF:   {pdf.name}  {pages.strip()}")
    return pdf


if __name__ == "__main__":
    args = sys.argv[1:]
    both  = "--both"  in args
    prt   = "--print" in args or both
    clean_v = not prt or both

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if clean_v:
        generate(print_mode=False)
    if prt:
        generate(print_mode=True)

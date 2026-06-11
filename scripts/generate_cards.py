#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generiert ADHD-freundliche Trainingskarten als LaTeX-PDFs
- Farbenblind-sicher (Kontraste statt nur Farben)
- Große, klare Typografie
- Nummern & Symbole für Struktur
- Wasserfest für Klarsichtfolie/Schwimmbrille
"""

import json
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parent.parent
WORKOUTS_FILE = ROOT / "data" / "swim-workouts-final.json"

def escape_latex(text):
    """LaTeX-Sonderzeichen escapen"""
    replacements = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    for char, escaped in replacements.items():
        text = text.replace(char, escaped)
    return text

def normalize_whitespace(text):
    """Macht aus mehrzeiligen Texten kompakte Einzeiler."""
    return " ".join(str(text).replace("\n", " ").split())

def get_segment_description(seg):
    """Liest Segment-Beschreibung robust (Description/description)."""
    desc = seg.get('Description') or seg.get('description') or ''
    return normalize_whitespace(desc)

def parse_segment_power(seg):
    """Liest OnPower/Power als float, wenn vorhanden."""
    raw = seg.get('OnPower', seg.get('Power'))
    try:
        return float(raw) if raw is not None and str(raw).strip() != '' else None
    except (TypeError, ValueError):
        return None

def default_segment_description(seg):
    """Sinnvolle Fallback-Beschreibung, wenn Block-Description fehlt."""
    stroke_type = str(seg.get('StrokeType', '')).upper()
    swim_stroke = str(seg.get('SwimStroke', '')).upper()
    seg_type = str(seg.get('type', '')).upper()
    power = parse_segment_power(seg)

    is_technique = (
        stroke_type in {'DRILL', 'TECHNIK'}
        or swim_stroke in {'DRILL', 'TECHNIK'}
        or 'DRILL' in stroke_type
        or 'TECHNIK' in stroke_type
    )

    if is_technique:
        if power is not None and power >= 95:
            return 'Kraul-Technik unter hoher Frequenz: Form halten, Catch und Rotation stabil.'
        return 'Kraul-Technik ganzheitlich: Wasserlage, Catch, Zug, Rotation und Atmung stabilisieren.'

    if seg_type in {'REST', 'PAUSE'}:
        return 'Kurze aktive Erholung, Atmung beruhigen.'

    return 'Sauber und kontrolliert schwimmen.'

def has_segment_descriptions(workout_file):
    """Prueft, ob mindestens ein Block eine eigene Description hat."""
    return any(get_segment_description(seg) for seg in workout_file or [])

def get_workout_intro(workout, workout_file):
    """
    Zeigt Workout-Description nur dann als Intro unter dem Titel,
    wenn keine Block-Descriptions vorhanden sind.
    """
    if has_segment_descriptions(workout_file):
        return ""

    intro = workout.get('description') or workout.get('Description') or ''
    intro = normalize_whitespace(intro)
    if not intro:
        return ""

    if len(intro) > 120:
        intro = intro[:117] + "..."
    return intro

def format_duration(minutes):
    """Konvertiert Minuten zu h:min Format"""
    if not minutes or minutes < 0:
        return "?"
    h = int(minutes // 60)
    m = int(minutes % 60)
    if h == 0:
        return f"{m}min"
    return f"{h}h {m:02d}min"

def extract_zone_label(zones):
    """Extrahiert Hauptzone für Kartenheader"""
    if not zones:
        return "Mixed"
    zone_order = ["VO2max", "Schwelle", "GA2", "GA1", "EB", "KA", "Intervalle", "Recovery", "Restday"]
    for z in zone_order:
        if z in zones:
            return z
    return zones[0] if zones else "Mixed"

def generate_segment_table(workoutFile):
    """
    Generiert kompakte Segmenttabelle
    Format: [Nummer]. [Distanz] [Beschreibung] (Pause)
    """
    segments = []
    for i, seg in enumerate(workoutFile, 1):
        dist = f"{seg.get('Distance', 0)}m"
        if seg.get('Repeat', 1) > 1:
            dist = f"{seg.get('Repeat', 1)}×{dist}"
        
        desc = get_segment_description(seg)
        if not desc:
            desc = default_segment_description(seg)
        # Kürzen, wenn zu lang
        if len(desc) > 45:
            desc = desc[:42] + "…"
        
        rest = seg.get('Rest', '')
        rest_str = f" (P: {rest})" if rest else ""
        
        segments.append(f"  \\segment{{{i}}}{{{dist}}}{{{desc}}}{{{rest_str}}}")
    
    return "\n".join(segments)

def generate_card_latex(workout, index_num):
    """
    Generiert LaTeX-Code für eine einzelne Trainingskarte
    """
    title = escape_latex(workout.get('title', f'Workout {index_num}')[:30])
    distance = f"{int(workout.get('distance_m', 0))}m"
    duration = format_duration(workout.get('duration_min'))
    zone = extract_zone_label(workout.get('zones', []))

    quote_text = escape_latex(workout.get('quote', {}).get('text', 'Keep swimming.')[:80])
    workout_file = workout.get('workoutFile', [])
    intro_text = escape_latex(get_workout_intro(workout, workout_file))
    segments_latex = generate_segment_table(workout_file)

    latex_code = f"""
\\workoutcard{{{index_num}}}{{\\textbf{{{title}}}}}{{\\textbf{{{distance}}}}}{{\\textbf{{{duration}}}}}{{\\textbf{{{zone}}}}}{{{quote_text}}}{{%
{segments_latex}
}}{{{intro_text}}}
"""
    return latex_code

def create_pdf(latex_content, output_name, temp_dir="/tmp/swim_cards"):
    """
    Kompiliert LaTeX zu PDF
    """
    Path(temp_dir).mkdir(exist_ok=True)
    
    tex_file = Path(temp_dir) / f"{output_name}.tex"
    
    # LaTeX-Wrapper schreiben
    full_latex = f"""\\documentclass[a6paper, 10pt]{{article}}
\\usepackage[margin=3mm, top=4mm, bottom=4mm]{{geometry}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[german]{{babel}}
\\usepackage{{tikz}}
\\usepackage{{xcolor}}
\\usepackage{{ifthen}}

\\usetikzlibrary{{shapes, arrows, positioning}}

\\definecolor{{darkblue}}{{RGB}}{{25,45,85}}
\\definecolor{{brightyellow}}{{RGB}}{{255,204,0}}
\\definecolor{{white}}{{RGB}}{{255,255,255}}
\\definecolor{{darktext}}{{RGB}}{{20,20,20}}

\\pagestyle{{empty}}
\\setlength{{\\parindent}}{{0pt}}

\\newcommand{{\\workoutcard}}[8]{{%
  \\begin{{tikzpicture}}[remember picture, overlay]
    \\fill[white] (current page.south west) rectangle (current page.north east);
    \\draw[darkblue, line width=2.5pt] (current page.south west) rectangle (current page.north east);
    
    \\fill[darkblue] (current page.north west) rectangle ([yshift=-15mm]current page.north east);
    \\node[anchor=north west, inner sep=2.5mm, text=white, font=\\Large\\bfseries] at (current page.north west) {{#1}};
    \\node[anchor=north east, inner sep=2.5mm, text=brightyellow, font=\\small\\bfseries] at (current page.north east) {{#5}};
    
    \\node[anchor=west, inner sep=1.5mm, text width=90mm, text=darktext, font=\\Large\\bfseries] at ([yshift=-17mm]current page.north west) {{#2}};
    
    \\node[anchor=west, inner sep=1mm, text=darkblue, font=\\small\\bfseries] at ([yshift=-26mm]current page.north west) {{#3 · #4}};
  \\end{{tikzpicture}}
  
  \\vspace{{18mm}}
    \\ifthenelse{{\\equal{{#8}}{{}}}}{{}}{{{{\\small\\itshape\\color{{darkblue}}#8}}\\\\[0.8mm]}}
  {{\\normalsize\\color{{darktext}}
  #7
  }}
  
  \\vspace{{1.5mm}}
  \\noindent\\hrulefill\\\\[1mm]
  {{\\small\\itshape\\textcolor{{darkblue}}{{#6}}}}
}}

\\newcommand{{\\segment}}[4]{{%
  \\noindent\\makebox[6mm][l]{{\\textbf{{\\textcolor{{darkblue}}{{#1.}}}}}}%
  \\makebox[23mm][l]{{\\textbf{{#2}}}}%
  \\makebox[55mm][l]{{\\footnotesize#3}}%
  \\ifthenelse{{\\equal{{#4}}{{}}}}{{}}{{\\textcolor{{darkblue}}{{\\tiny#4}}}}\\\\[1.5pt]
}}

\\newcommand{{\\sectionheader}}[1]{{%
  {{\\small\\textbf{{\\textcolor{{darkblue}}{{▼ #1}}}}}}\\\\[1mm]
}}

\\begin{{document}}

{latex_content}

\\end{{document}}
"""
    
    tex_file.write_text(full_latex, encoding='utf-8')
    
    # Zu PDF kompilieren
    try:
        result = subprocess.run(
            ['pdflatex', '-interaction=nonstopmode', '-output-directory', temp_dir, str(tex_file)],
            capture_output=True,
            timeout=15,
            text=True
        )
        
        pdf_src = Path(temp_dir) / f"{output_name}.pdf"
        if pdf_src.exists():
            pdf_dst = Path.cwd() / f"{output_name}.pdf"
            shutil.copy(pdf_src, pdf_dst)
            print(f"✓ PDF created: {output_name}.pdf")
            return True
        else:
            print(f"✗ PDF generation failed for {output_name}")
            print(result.stdout[-500:] if result.stdout else "")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def main():
    ws_file = WORKOUTS_FILE
    
    if not ws_file.exists():
        print(f"Error: {ws_file} not found")
        return
    
    workouts = json.loads(ws_file.read_text(encoding='utf-8'))
    print(f"\nGenerating ADHD-friendly training cards for {len(workouts)} workouts...\n")
    
    # Option 1: Nur Restday Set + eine Auswahl
    priority_indices = [8, 28]  # Restday, GA1 Pyramid - only 2 for quick demo
    
    for idx in priority_indices:
        if 1 <= idx <= len(workouts):
            w = workouts[idx - 1]
            latex = generate_card_latex(w, idx)
            # Saubere Dateinamen nur Zahlen+Unterstriche
            import re
            safe_title = re.sub(r'[^a-zA-Z0-9_]', '', w['title'][:15].replace(' ', '_'))
            create_pdf(latex, f"card_{idx:02d}_{safe_title}")
    
    print(f"\n✓ Generated {len(priority_indices)} cards")
    print("\nDesign features:")
    print("  • Farbenblind-sicher: Dunkelblau + Kontrastgelb + klare Nummern")
    print("  • ADHD-freundlich: Große Schrift, kurze Segmente, visuelle Pausen")
    print("  • Wasserfest: Für Klarsichtfolie/Schwimmbrille optimiert")
    print("  • Struktur: Symbole (▼), Nummern, klare Hierarchie")

if __name__ == '__main__':
    main()

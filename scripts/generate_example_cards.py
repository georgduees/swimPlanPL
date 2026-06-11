#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generiert Trainingskarten mit Zone-Farbcodierung
- Nur Beispiel-Workouts zunächst
- Jeder Segment mit seiner Zone farbcodiert
- Farbenblind-sicher + ADHD-freundlich
"""

import json
from pathlib import Path
import subprocess
import shutil
import re

ROOT = Path(__file__).resolve().parent.parent
WORKOUTS_FILE = ROOT / "data" / "swim-workouts-final.json"

# Zone-Farben (konsistent mit LaTeX-Template)
ZONE_COLORS = {
    'GA1': 'GA1',
    'GA2': 'GA2',
    'EB': 'EB',
    'Schwelle': 'Schwelle',
    'VO2max': 'VO2max',
    'Sprint': 'Sprint',
    'KA': 'KA',
    'Recovery': 'Recovery',
    'Restday': 'Restday',
}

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

def extract_zone_from_segment(description, zones):
    """Extrahiere Zone aus Segment-Beschreibung"""
    if not description:
        return zones[0] if zones else 'Recovery'
    
    desc_upper = description.upper()
    
    # Zonen-Keywords suchen
    zone_keywords = {
        'VO2MAX': 'VO2max',
        'SCHWELLE': 'Schwelle',
        'SCHWELL': 'Schwelle',
        'GA2': 'GA2',
        'GA1': 'GA1',
        'KA': 'KA',
        'KRAFT': 'KA',
        'EB': 'EB',
        'RECOVERY': 'Recovery',
        'LOCKER': 'Recovery',
        'EINSCHWIMMEN': 'Recovery',
        'AUSSCHWIMMEN': 'Recovery',
        'SPRINT': 'Sprint',
        'RESTDAY': 'Restday',
    }
    
    for keyword, zone in zone_keywords.items():
        if keyword in desc_upper:
            return zone
    
    # Fallback: erste Zone oder Recovery
    return zones[0] if zones else 'Recovery'

def format_duration(minutes):
    """Konvertiert Minuten zu h:min Format"""
    if not minutes or minutes < 0:
        return "?"
    h = int(minutes // 60)
    m = int(minutes % 60)
    if h == 0:
        return f"{m}min"
    return f"{h}h {m:02d}min"

def generate_segments_latex(workout):
    """
    Generiert Segmente mit Farbcodierung
    Format: \\segment{Nummer}{Distanz}{Beschreibung}{Zone}
    """
    segments = []
    zones = workout.get('zones', [])
    
    for i, seg in enumerate(workout.get('workoutFile', []), 1):
        dist = f"{seg.get('Distance', 0)}m"
        if seg.get('Repeat', 1) > 1:
            dist = f"{seg.get('Repeat', 1)}×{dist}"
        
        desc = get_segment_description(seg)
        if not desc:
            desc = default_segment_description(seg)
        # Kürzen
        if len(desc) > 40:
            desc = desc[:37] + "…"
        desc = escape_latex(desc)
        
        # Zone aus Segment extrahieren
        zone = extract_zone_from_segment(desc, zones)
        
        segments.append(f"  \\segment{{{i}}}{{{dist}}}{{{desc}}}{{{zone}}}")
    
    return "\n".join(segments)

def generate_card_latex(workout, index_num):
    """Generiert LaTeX für eine Trainingskarte"""
    title = escape_latex(workout.get('title', f'Workout {index_num}')[:30])
    distance = f"{int(workout.get('distance_m', 0))}m"
    duration = format_duration(workout.get('duration_min'))
    zones = workout.get('zones', [])
    zone = zones[0] if zones else 'Mixed'
    
    quote_text = escape_latex(workout.get('quote', {}).get('text', 'Keep swimming.')[:80])
    workout_file = workout.get('workoutFile', [])
    intro_text = escape_latex(get_workout_intro(workout, workout_file))
    
    segments = generate_segments_latex(workout)
    
    latex_code = f"""
\\workoutcard{{{index_num}}}{{\\textbf{{{title}}}}}{{\\textbf{{{distance}}}}}{{\\textbf{{{duration}}}}}{{\\textbf{{{zone}}}}}{{{quote_text}}}{{%
{segments}
}}{{{intro_text}}}

"""
    return latex_code

def create_pdf(latex_content, output_name, temp_dir="/tmp/swim_cards"):
    """Kompiliert LaTeX zu PDF"""
    Path(temp_dir).mkdir(exist_ok=True)
    
    tex_file = Path(temp_dir) / f"{output_name}.tex"
    
    # LaTeX-Wrapper
    full_latex = f"""\\documentclass[a6paper, 10pt]{{article}}
\\usepackage[margin=3mm, top=4mm, bottom=4mm]{{geometry}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[german]{{babel}}
\\usepackage{{tikz}}
\\usepackage{{xcolor}}
\\usepackage{{ifthen}}

\\usetikzlibrary{{shapes, arrows, positioning}}

\\definecolor{{zone_ga1}}{{RGB}}{{70,130,180}}
\\definecolor{{zone_ga2}}{{RGB}}{{34,139,34}}
\\definecolor{{zone_eb}}{{RGB}}{{184,134,11}}
\\definecolor{{zone_schwelle}}{{RGB}}{{178,34,34}}
\\definecolor{{zone_vo2max}}{{RGB}}{{138,43,226}}
\\definecolor{{zone_sprint}}{{RGB}}{{255,165,0}}
\\definecolor{{zone_ka}}{{RGB}}{{139,69,19}}
\\definecolor{{zone_recovery}}{{RGB}}{{135,206,250}}
\\definecolor{{zone_restday}}{{RGB}}{{176,224,230}}
\\definecolor{{darkblue}}{{RGB}}{{25,45,85}}
\\definecolor{{brightyellow}}{{RGB}}{{255,204,0}}

\\pagestyle{{empty}}
\\setlength{{\\parindent}}{{0pt}}

\\newcommand{{\\zonecolor}}[1]{{%
  \\ifthenelse{{\\equal{{#1}}{{GA1}}}}{{\\color{{zone_ga1}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{GA2}}}}{{\\color{{zone_ga2}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{EB}}}}{{\\color{{zone_eb}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{Schwelle}}}}{{\\color{{zone_schwelle}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{VO2max}}}}{{\\color{{zone_vo2max}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{Sprint}}}}{{\\color{{zone_sprint}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{KA}}}}{{\\color{{zone_ka}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{Recovery}}}}{{\\color{{zone_recovery}}}}{{}}%
  \\ifthenelse{{\\equal{{#1}}{{Restday}}}}{{\\color{{zone_restday}}}}{{}}%
}}

\\newcommand{{\\workoutcard}}[8]{{%
  \\begin{{tikzpicture}}[remember picture, overlay]
    \\fill[darkblue] (current page.north west) rectangle ([yshift=-15mm]current page.north east);
    \\node[anchor=north west, inner sep=2.5mm, text=white, font=\\Large\\bfseries] at (current page.north west) {{#1}};
    \\node[anchor=north east, inner sep=2.5mm, text=brightyellow, font=\\small\\bfseries] at (current page.north east) {{#5}};
    \\draw[darkblue, line width=2.5pt] (current page.south west) rectangle (current page.north east);
  \\end{{tikzpicture}}
  
  \\vspace{{1mm}}
  {{\\Large\\bfseries\\color{{darkblue}}#2}}

    \\ifthenelse{{\\equal{{#8}}{{}}}}{{}}{{{{\\small\\itshape\\color{{darkblue}}#8}}\\\\[0.7mm]}}
  
  {{\\small\\color{{darkblue}}\\bfseries#3 · #4}}
  
  \\vspace{{2mm}}\\noindent\\hrulefill\\vspace{{1.5mm}}
  
  {{\\footnotesize\\color{{darkblue}}#7}}
  
  \\vspace{{1mm}}\\noindent\\hrulefill\\vspace{{1mm}}
  
  {{\\small\\itshape\\color{{darkblue}}#6}}
}}

\\newcommand{{\\segment}}[4]{{%
  \\noindent
  \\makebox[5mm][l]{{\\textbf{{\\color{{darkblue}}#1.}}}}%
  \\makebox[20mm][l]{{\\textbf{{#2}}}}%
  {{\\zonecolor{{#4}}\\makebox[50mm][l]{{#3}}}}%
  \\textcolor{{darkblue}}{{\\small [\\textbf{{#4}}]}}%
  \\\\[1.5pt]
}}

\\begin{{document}}

{latex_content}

\\end{{document}}
"""
    
    tex_file.write_text(full_latex, encoding='utf-8')
    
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
            print(f"✓ {output_name}.pdf")
            return True
        else:
            print(f"✗ {output_name} failed")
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
    
    # Beispiel-Workouts: Vielfalt der Zonen
    example_indices = [8, 1, 28, 57, 61]  # Restday, GA1, GA1 Pyramid, Schwelle, VO2max
    
    print("\nGenerating example workout cards with zone colors:\n")
    
    count = 0
    for idx in example_indices:
        if 1 <= idx <= len(workouts):
            w = workouts[idx - 1]
            zones_str = ", ".join(w.get('zones', [])[:2])
            print(f"  #{idx:2d} {w['title'][:25]:25s} [{zones_str}]")
            
            latex = generate_card_latex(w, idx)
            safe_title = re.sub(r'[^a-zA-Z0-9_]', '', w['title'][:15].replace(' ', '_'))
            if create_pdf(latex, f"card_{idx:02d}_{safe_title}", temp_dir="/tmp/swim_cards_colored"):
                count += 1
    
    print(f"\n✓ Generated {count} example cards with zone colors")

if __name__ == '__main__':
    main()

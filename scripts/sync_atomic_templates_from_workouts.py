#!/usr/bin/env python3
"""Sync selected atomic template block descriptions from workout source data.

This keeps key description lines in template blocks connected to real workout fields
from swim-workouts-final.json, instead of manual free text edits.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "swim-workouts-final.json"
TEMPLATES_DIR = ROOT / "output" / "templates"

PYRAMID_TEMPLATE = TEMPLATES_DIR / "pyramiden-set-atomic-clean.tex"
REKOM_TEMPLATE = TEMPLATES_DIR / "rekom-set-atomic-clean.tex"
RESTDAY_TEMPLATE = TEMPLATES_DIR / "restday-atomic-clean.tex"
RESTDAY_PRINT_TEMPLATE = TEMPLATES_DIR / "restday-atomic-print.tex"


def to_ascii_german(text: str) -> str:
    replacements = {
        "ae": "ae",
        "oe": "oe",
        "ue": "ue",
        "Ae": "Ae",
        "Oe": "Oe",
        "Ue": "Ue",
        "ß": "ss",
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
    }
    out = text
    for old, new in replacements.items():
        out = out.replace(old, new)
    return out


def norm_text(text: str) -> str:
    return " ".join(str(text).replace("\n", " ").split())


def tex_escape(text: str) -> str:
    escaped = text
    for old, new in {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }.items():
        escaped = escaped.replace(old, new)
    return escaped


def to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def seg_dist(seg: dict) -> int:
    """Total meters for a segment: repeat × distance."""
    return to_int(seg.get("Repeat"), 1) * to_int(seg.get("Distance"), 0)


def fmt_dist(meters: int) -> str:
    """Format as compact LaTeX distance string."""
    return f"{meters}\\,m"


def replace_block_desc(tex: str, title: str, new_desc: str) -> str:
    """Find block by title line and replace the description argument line (#7)."""
    lines = tex.splitlines()
    target_line = "{" + title + "}"

    for i, line in enumerate(lines):
        if target_line in line:
            desc_idx = i + 5
            if desc_idx >= len(lines):
                break
            # Preserve current indentation style (usually two spaces).
            prefix = lines[desc_idx].split("{")[0]
            lines[desc_idx] = f"{prefix}{{{new_desc}}}"
            return "\n".join(lines) + "\n"

    raise RuntimeError(f"Could not update block description for title: {title}")


def replace_block_main(tex: str, title: str, new_main: str) -> str:
    """Find block by title line and replace the main task argument line (#6)."""
    lines = tex.splitlines()
    target_line = "{" + title + "}"

    for i, line in enumerate(lines):
        if target_line in line:
            main_idx = i + 4
            if main_idx >= len(lines):
                break
            prefix = lines[main_idx].split("{")[0]
            lines[main_idx] = f"{prefix}{{{new_main}}}"
            return "\n".join(lines) + "\n"

    raise RuntimeError(f"Could not update block main line for title: {title}")


def replace_block_arg(tex: str, title: str, arg_offset: int, new_value: str) -> str:
    """Find a multiline block call by title line and replace argument at relative offset."""
    lines = tex.splitlines()
    target_line = "{" + title + "}"

    for i, line in enumerate(lines):
        if target_line in line:
            idx = i + arg_offset
            if idx >= len(lines):
                break
            prefix = lines[idx].split("{")[0]
            lines[idx] = f"{prefix}{{{new_value}}}"
            return "\n".join(lines) + "\n"

    raise RuntimeError(f"Could not update block arg for title: {title}, offset: {arg_offset}")


def replace_call_line(tex: str, call_name: str, new_line: str) -> str:
    """Replace the first line that starts with a macro call, e.g. \\mHeader or \\pHeader."""
    lines = tex.splitlines()
    prefix = "\\" + call_name + "{"
    for i, line in enumerate(lines):
        if line.strip().startswith(prefix):
            indent = line[: len(line) - len(line.lstrip())]
            lines[i] = indent + new_line
            return "\n".join(lines) + "\n"
    raise RuntimeError(f"Could not find call line for {call_name}")


def load_workouts() -> list[dict]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def find_workout(workouts: list[dict], index: int | None = None, title: str | None = None) -> dict:
    for w in workouts:
        if index is not None and w.get("index") == index:
            return w
        if title is not None and w.get("title") == title:
            return w
    raise RuntimeError(f"Workout not found: index={index}, title={title}")


def update_pyramide(workouts: list[dict]) -> None:
    workout = find_workout(workouts, index=28)
    wf = workout.get("workoutFile", [])

    def first_desc(predicate) -> str:
        for seg in wf:
            if predicate(seg):
                return norm_text(seg.get("Description", ""))
        return ""

    # Source fields from workoutFile:
    # - 6x50 IM minilagen description
    # - 4x50 freestyle activation description
    # - 100m easy segment
    seg_6x50 = next((s for s in wf if s.get("Repeat") == 6 and str(s.get("Distance")) == "50"), None)
    seg_4x50 = next((s for s in wf if s.get("Repeat") == 4 and str(s.get("Distance")) == "50"), None)
    seg_100_easy = next((s for s in wf if str(s.get("Distance")) == "100" and s.get("type") == "SteadyState"), None)

    minilagen = norm_text((seg_6x50 or {}).get("Description", ""))
    activation = norm_text((seg_4x50 or {}).get("Description", ""))
    easy100 = first_desc(lambda s: str(s.get("Distance")) == "100" and s.get("type") == "SteadyState")

    main_steps = (
        f"1: {(seg_6x50 or {}).get('Repeat', 6)} x {(seg_6x50 or {}).get('Distance', 50)}m"
        f" | 2: {(seg_4x50 or {}).get('Repeat', 4)} x {(seg_4x50 or {}).get('Distance', 50)}m"
        f" | 3: {(seg_100_easy or {}).get('Distance', 100)}m locker"
    )
    voraktiv_desc = (
        "Intervall 1: " + (minilagen or "6x50 Technik")
        + "; Intervall 2: " + (activation or "4x50 25 gesteigert + 25 locker")
        + "; Intervall 3: " + (easy100 or "100m locker")
    )

    # Optional alignment for other blocks from source descriptions
    einschwimmen = first_desc(lambda s: str(s.get("Distance")) == "300") or "Locker starten"
    ga1_desc = first_desc(lambda s: s.get("Description") == "Kraul GA1 (92%)") or "Kraul GA1"

    tex = PYRAMID_TEMPLATE.read_text(encoding="utf-8")
    tex = replace_block_main(tex, "2) VORAKTIVIERUNG", to_ascii_german(main_steps))
    tex = replace_block_desc(tex, "1) EINSCHWIMMEN", tex_escape(to_ascii_german(einschwimmen)))
    tex = replace_block_desc(tex, "2) VORAKTIVIERUNG", tex_escape(to_ascii_german(voraktiv_desc)))
    tex = replace_block_desc(tex, "3) PYRAMIDE AUF", tex_escape(to_ascii_german(f"{ga1_desc}: Stufe 100 bis 500m stabil schwimmen")))
    tex = replace_block_desc(tex, "4) PYRAMIDE AB", tex_escape(to_ascii_german(f"{ga1_desc}: Stufe 400 bis 100m kontrolliert zurueck")))
    PYRAMID_TEMPLATE.write_text(tex, encoding="utf-8")


def update_rekom(workouts: list[dict]) -> None:
    workout = find_workout(workouts, index=54)
    wf = workout.get("workoutFile", [])

    def first_desc(predicate) -> str:
        for seg in wf:
            if predicate(seg):
                return norm_text(seg.get("Description", ""))
        return ""

    seg_300 = next((s for s in wf if to_int(s.get("Distance")) == 300 and s.get("type") == "SteadyState"), None)
    seg_2x50 = next((s for s in wf if s.get("Repeat") == 2 and to_int(s.get("Distance")) == 50), None)
    seg_5x100 = next((s for s in wf if s.get("Repeat") == 5 and to_int(s.get("Distance")) == 100), None)
    seg_200_arms = next((s for s in wf if to_int(s.get("Distance")) == 200 and "Arme" in str(s.get("Description", ""))), None)
    seg_100 = next((s for s in wf if to_int(s.get("Distance")) == 100 and "Locker" in str(s.get("Description", ""))), None)
    seg_4x50 = next((s for s in wf if s.get("Repeat") == 4 and to_int(s.get("Distance")) == 50), None)
    seg_200_out = next((s for s in wf if to_int(s.get("Distance")) == 200 and "Ausschwimmen" in str(s.get("Description", ""))), None)

    pause_between = to_int((seg_2x50 or {}).get("Rest"), 15)
    pause_round = to_int(next((s.get("Duration") for s in wf if s.get("type") == "Rest" and to_int(s.get("Duration")) >= 20), 30), 30)

    einschwimmen_desc = first_desc(lambda s: s is seg_300) or "Einschwimmen"
    technik_desc = first_desc(lambda s: s is seg_2x50) or "Kraul Beine"
    haupt_a_desc = first_desc(lambda s: s is seg_5x100) or "Kraul in GA1"
    zwischen_desc = first_desc(lambda s: s is seg_200_arms) or "Kraul/Arme in GA1"
    block_b_desc = first_desc(lambda s: s is seg_4x50) or "10 volle Kraulzuege, Rest locker"
    out_desc = first_desc(lambda s: s is seg_200_out) or "Ausschwimmen"

    block2_main = (
        f"1: {to_int((seg_2x50 or {}).get('Repeat'), 2) * to_int((seg_2x50 or {}).get('Distance'), 50)}m (2 x 50m) Kraul Beine"
        f" | 2: {to_int((seg_5x100 or {}).get('Repeat'), 5)} x {to_int((seg_5x100 or {}).get('Distance'), 100)}m Kraul"
        f" | 3: {to_int((seg_200_arms or {}).get('Distance'), 200)}m Kraul/Arme"
    )
    block5_main = (
        f"1: Runde 2 identisch | 2: {to_int((seg_100 or {}).get('Distance'), 100)}m locker"
        f" | 3: {to_int((seg_4x50 or {}).get('Repeat'), 4)} x {to_int((seg_4x50 or {}).get('Distance'), 50)}m"
    )

    tex = REKOM_TEMPLATE.read_text(encoding="utf-8")
    # Computed block totals (Runde 1 only; Runde 2 identical)
    dist_technik = seg_dist(seg_2x50 or {}) or 100
    dist_haupt_a = seg_dist(seg_5x100 or {}) or 500
    dist_zwischen = seg_dist(seg_200_arms or {}) or 200
    dist_block_b = (to_int((seg_100 or {}).get('Distance'), 100)
                    + seg_dist(seg_4x50 or {}))

    tex = replace_block_arg(tex, "1) EINSCHWIMMEN", 1, fmt_dist(to_int((seg_300 or {}).get('Distance'), 300)))
    tex = replace_block_arg(tex, "2) TECHNIK AKTIVIERUNG", 1, fmt_dist(dist_technik))
    tex = replace_block_arg(tex, "3) HAUPTSATZ A", 1, fmt_dist(dist_haupt_a))
    tex = replace_block_arg(tex, "4) ZWISCHENERHOLUNG", 1, fmt_dist(dist_zwischen))
    tex = replace_block_arg(tex, "5) HAUPTSATZ B", 1, fmt_dist(dist_block_b))
    tex = replace_block_main(tex, "2) TECHNIK AKTIVIERUNG", to_ascii_german(block2_main))
    tex = replace_block_main(tex, "5) HAUPTSATZ B", to_ascii_german(block5_main))
    tex = replace_block_desc(tex, "1) EINSCHWIMMEN", tex_escape(to_ascii_german(einschwimmen_desc)))
    tex = replace_block_desc(tex, "2) TECHNIK AKTIVIERUNG", tex_escape(to_ascii_german(technik_desc + ", alles in GA1")))
    tex = replace_block_desc(tex, "3) HAUPTSATZ A", tex_escape(to_ascii_german(f"{to_int((seg_5x100 or {{}}).get('Repeat'), 5)} x {to_int((seg_5x100 or {{}}).get('Distance'), 100)}m; " + haupt_a_desc + ", gleichmaessig und ruhig")))
    tex = replace_block_desc(tex, "4) ZWISCHENERHOLUNG", tex_escape(to_ascii_german(zwischen_desc)))
    tex = replace_block_desc(tex, "5) HAUPTSATZ B", tex_escape(to_ascii_german(f"{block_b_desc}; Pause {pause_between}s, nach Runde {pause_round}s")))

    tex = tex.replace("\\textbf{700m gesamt}", "\\textbf{500m gesamt}")
    tex = tex.replace("JETZT: 200m + 100m + 4\\,$\\times$\\,50m + 200m locker", "JETZT: 100m locker + 4 x 50m + 200m ausschwimmen")
    tex = tex.replace("15s zwischen Einheiten, 30s nach jeder Runde.", to_ascii_german(f"{out_desc}; {pause_between}s zwischen Einheiten, {pause_round}s nach Runde 1 und 2."))
    REKOM_TEMPLATE.write_text(tex, encoding="utf-8")


def update_restday(workouts: list[dict]) -> None:
    workout = find_workout(workouts, index=8)
    wf = workout.get("workoutFile", [])

    distance_total = to_int(workout.get("distance_m"), 2200)
    duration_total = to_int(workout.get("duration_min"), 61)

    def first_seg(predicate):
        return next((s for s in wf if predicate(s)), None)

    # Core segments from source workout
    seg_300_in = first_seg(lambda s: to_int(s.get("Distance")) == 300 and "Einschwimmen" in str(s.get("Description", "")))
    seg_6x50_tech = first_seg(lambda s: to_int(s.get("Distance")) == 50 and "Technik" in str(s.get("Description", "")))
    seg_4x150_steady = first_seg(lambda s: to_int(s.get("Distance")) == 100 and "locker" in str(s.get("Description", "")).lower())
    seg_4x150_build = first_seg(lambda s: to_int(s.get("Distance")) == 50 and "Steigerung" in str(s.get("Description", "")))
    seg_6x50_paddles = first_seg(lambda s: to_int(s.get("Distance")) == 50 and s.get("Repeat") == 6 and "Paddles" in str(s.get("Description", "")))
    seg_200_out = first_seg(lambda s: to_int(s.get("Distance")) == 300 and "Ausschwimmen" in str(s.get("Description", "")))

    # Pauses from explicit Rest entries
    rest_durations = [to_int(s.get("Duration")) for s in wf if str(s.get("type")) == "Rest"]
    pause20 = 20 if 20 in rest_durations else 20
    pause15 = 15 if 15 in rest_durations else 15

    header_metric = f"{distance_total:,}".replace(",", ".") + r"\,m \enspace$\cdot$\enspace " + f"{duration_total}min"

    # --- restday-atomic-clean.tex ---
    clean = RESTDAY_TEMPLATE.read_text(encoding="utf-8")
    clean = replace_call_line(clean, "mHeader", rf"\mHeader{{RESTDAY SET}}{{{header_metric}}}{{Schwimmen}}")

    clean = replace_block_arg(clean, "EINSCHWIMMEN", 1, "300\\,m")
    clean = replace_block_arg(clean, "EINSCHWIMMEN", 2, f"{pause20}s")
    clean = replace_block_arg(clean, "EINSCHWIMMEN", 4, "300\\,m locker --- alle Lagen")
    clean = replace_block_desc(clean, "EINSCHWIMMEN", tex_escape(to_ascii_german(norm_text((seg_300_in or {}).get("Description", "Einschwimmen")))))

    # Compute block totals from workout segments
    # Workout #8 uses individual SteadyState entries per 50m.
    # Description explicitly states: 6x50m Technik, 4x150m, 4x100m, 6x50m Paddles.
    # Count all 50m FREESTYLE SteadyState segs before the IntervalsRest paddles block.
    all_50m_steady = [s for s in wf if to_int(s.get("Distance")) == 50
                      and s.get("type") == "SteadyState"
                      and "Paddles" not in str(s.get("Description", ""))]
    # The technik block pairs up Technik + locker = 2 per pair, 3 pairs = 6 segs = 300m.
    technik_segs = [s for s in all_50m_steady if "Technik" in str(s.get("Description", ""))]
    dist_technik = len(technik_segs) * 50 * 2 or 300  # each Technik seg paired with locker
    # AUSDAUER I: 4 × (100m locker + 50m Steigerung) = 4 × 150m = 600m
    dist_ausdauer_1 = 4 * 150
    # AUSDAUER II: 4 × (50m Steigerung + 50m locker) = 4 × 100m = 400m
    dist_ausdauer_2 = 4 * 100
    # KRAFT: 6 × 50m paddles
    dist_kraft = seg_dist(seg_6x50_paddles or {}) or 300

    clean = replace_block_arg(clean, "TECHNIK", 1, fmt_dist(dist_technik))
    clean = replace_block_arg(clean, "TECHNIK", 2, f"{pause15}s")
    clean = replace_block_arg(clean, "TECHNIK", 4, "1: 25m Technikuebung | 2: 25m Kraul locker")
    clean = replace_block_desc(clean, "TECHNIK", tex_escape(to_ascii_german(
        f"6 x 50m: {norm_text((seg_6x50_tech or {{}}).get('Description', 'Kraulschwimmen Technikuebung'))}")))

    clean = replace_block_arg(clean, "AUSDAUER I", 1, fmt_dist(dist_ausdauer_1))
    clean = replace_block_arg(clean, "AUSDAUER I", 2, f"{pause20}s")
    clean = replace_block_arg(clean, "AUSDAUER I", 4, "1: 100m locker | 2: 50m Steigerung")
    clean = replace_block_desc(clean, "AUSDAUER I", tex_escape(to_ascii_german(
        f"4 x 150m: {norm_text((seg_4x150_steady or {{}}).get('Description', 'locker'))} + {norm_text((seg_4x150_build or {{}}).get('Description', 'Steigerung'))}")))

    clean = replace_block_arg(clean, "AUSDAUER II", 1, fmt_dist(dist_ausdauer_2))
    clean = replace_block_arg(clean, "AUSDAUER II", 2, f"{pause15}s")
    clean = replace_block_arg(clean, "AUSDAUER II", 4, "1: 50m Steigerung | 2: 50m locker")
    clean = replace_block_desc(clean, "AUSDAUER II", tex_escape(to_ascii_german(
        "4 x 100m: Kraulschwimmen Steigerung und locker im Wechsel")))

    clean = replace_block_arg(clean, "KRAFT", 1, fmt_dist(dist_kraft))
    clean = replace_block_arg(clean, "KRAFT", 2, f"{pause15}s")
    clean = replace_block_arg(clean, "KRAFT", 4, "1: Kraul-Arme mit Paddles | 2: locker")
    clean = replace_block_desc(clean, "KRAFT", tex_escape(to_ascii_german(norm_text((seg_6x50_paddles or {}).get("Description", "Kraul-Arme mit Paddles locker")))))

    clean = clean.replace("AUSSCHWIMMEN \\hfill \\textbf{300\\,m}", "AUSSCHWIMMEN \\hfill \\textbf{200\\,m}")
    clean = clean.replace("300\\,m locker — alle Lagen", "200\\,m ausschwimmen")
    clean = clean.replace("GESAMT: 3.000\\,m \\enspace$\\cdot$\\enspace 1h\\,28min", f"GESAMT: {distance_total:,}".replace(",", ".") + r"\,m \enspace$\cdot$\enspace " + f"{duration_total}min")
    clean = clean.replace("Ruhig ausgleiten, Atmung senken, Schultern lockern.", tex_escape(to_ascii_german(norm_text((seg_200_out or {}).get("Description", "Ausschwimmen")))))
    RESTDAY_TEMPLATE.write_text(clean, encoding="utf-8")

    # --- restday-atomic-print.tex ---
    # Print version = clean version with gray palette swapped.
    # Always regenerate from clean to keep structure in sync, then re-apply gray palette.
    import subprocess as _sp
    _sp.run([
        "sed",
        "-e", "s/% RESTDAY SET - ATOMIC DESIGN - SAUBERE VERSION/% RESTDAY SET - ATOMIC DESIGN - DRUCKERFREUNDLICHE VERSION/",
        "-e", r"s/\\definecolor{zone_recovery}{RGB}{0,80,180}/\\definecolor{zone_recovery}{gray}{0.18}/",
        "-e", r"s/\\definecolor{zone_technique}{RGB}{215,105,0}/\\definecolor{zone_technique}{gray}{0.32}/",
        "-e", r"s/\\definecolor{zone_endurance1}{RGB}{0,125,50}/\\definecolor{zone_endurance1}{gray}{0.28}/",
        "-e", r"s/\\definecolor{zone_endurance2}{RGB}{180,0,0}/\\definecolor{zone_endurance2}{gray}{0.40}/",
        "-e", r"s/\\definecolor{zone_strength}{RGB}{30,30,30}/\\definecolor{zone_strength}{gray}{0.52}/",
        "-e", r"s/\\definecolor{zone_highlight}{RGB}{255,248,190}/\\definecolor{zone_highlight}{gray}{0.92}/",
        str(RESTDAY_TEMPLATE),
    ], stdout=RESTDAY_PRINT_TEMPLATE.open("w"), check=True)
    # Print is a direct gray-palette copy of clean — no separate block edits needed.


def main() -> None:
    workouts = load_workouts()
    update_pyramide(workouts)
    update_rekom(workouts)
    update_restday(workouts)
    print("Synced descriptions from workout source fields:")
    print(f"- {PYRAMID_TEMPLATE}")
    print(f"- {REKOM_TEMPLATE}")
    print(f"- {RESTDAY_TEMPLATE}")
    print(f"- {RESTDAY_PRINT_TEMPLATE}")


if __name__ == "__main__":
    main()

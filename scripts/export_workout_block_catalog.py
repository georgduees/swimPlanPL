#!/usr/bin/env python3
"""Export a normalized, data-driven block catalog for all workouts.

Rules (as agreed):
- Use workoutFile descriptions as primary source.
- Ignore broken workout-level html-like descriptions.
- Normalize distances/repeats and render steps as `1: ... | 2: ...`.
- Keep interval rest and explicit rest durations separately.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN_PATH = ROOT / "data" / "swim-workouts-final.json"
OUT_PATH = ROOT / "output" / "data" / "workout-block-catalog.json"


def norm_text(value) -> str:
    return " ".join(str(value or "").replace("\n", " ").split())


def to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def is_broken_workout_description(text: str) -> bool:
    t = (text or "").strip()
    return t.startswith('class="blueprint-card-meta"')


def segment_summary(seg: dict) -> dict:
    seg_type = str(seg.get("type") or "")
    repeat = to_int(seg.get("Repeat"), 1)
    distance = to_int(seg.get("Distance"), 0)
    rest = to_int(seg.get("Rest"), 0)
    duration = to_int(seg.get("Duration"), 0)
    desc = norm_text(seg.get("Description") or seg.get("description") or "")

    if not desc:
        if seg_type.lower() == "rest":
            desc = "Pause"
        elif distance > 0 and repeat > 1:
            desc = f"{repeat} x {distance}m"
        elif distance > 0:
            desc = f"{distance}m"
        else:
            desc = "ohne Beschreibung"

    main = ""
    if repeat > 1 and distance > 0:
        main = f"{repeat} x {distance}m"
    elif distance > 0:
        main = f"{distance}m"
    elif duration > 0:
        main = f"{duration}s"

    return {
        "type": seg_type,
        "strokeType": seg.get("StrokeType"),
        "repeat": repeat,
        "distance_m": distance,
        "rest_s": rest,
        "duration_s": duration,
        "description": desc,
        "main": main,
    }


def workout_to_catalog_item(w: dict) -> dict:
    wf = w.get("workoutFile") or []
    segments = [segment_summary(s) for s in wf]

    rounds = []
    if segments:
        # Lightweight round heuristic: detect duplicated first 4 non-rest segments.
        non_rest = [s for s in segments if s["type"] != "Rest"]
        if len(non_rest) >= 8 and non_rest[:4] == non_rest[4:8]:
            rounds.append("Runde 1 und 2 identisch")

    workout_desc = norm_text(w.get("description") or "")
    if is_broken_workout_description(workout_desc):
        workout_desc = ""

    # Compact step line for first 3 meaningful segments.
    meaningful = [s for s in segments if s["distance_m"] > 0][:3]
    step_line = " | ".join(
        [f"{i+1}: {s['main']}" for i, s in enumerate(meaningful) if s["main"]]
    )

    return {
        "index": w.get("index"),
        "title": w.get("title"),
        "sport": w.get("sport"),
        "distance_m": w.get("distance_m"),
        "duration_min": w.get("duration_min"),
        "zones": w.get("zones") or [],
        "quote": (w.get("quote") or {}).get("text"),
        "workout_description": workout_desc,
        "round_hints": rounds,
        "step_line_preview": step_line,
        "segments": segments,
    }


def main() -> None:
    workouts = json.loads(IN_PATH.read_text(encoding="utf-8"))
    catalog = [workout_to_catalog_item(w) for w in workouts]
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported catalog for {len(catalog)} workouts -> {OUT_PATH}")


if __name__ == "__main__":
    main()

"""Turn the Google Timeline export into a table with one row per trip or visit.

Input:  data/Zaman çizelgesi.json      (raw export, private)
Output: data/interim/timeline.csv      (no coordinates or place IDs, but still private)

Nothing is removed here. Suspicious trips are handled later, in the cleaning step.

Run from the project folder:  python src/parse_timeline.py
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "Zaman çizelgesi.json"
OUT_FILE = ROOT / "data" / "interim" / "timeline.csv"

# A "day" runs from 04:00 to 04:00, so a walk at 1 a.m. belongs to the night before.
DAY_START_HOUR = 4

PLACES = {"INFERRED_HOME": "home", "INFERRED_WORK": "work"}


def local_time(segment, key):
    """Return the segment's start or end as local clock time.

    Every timestamp is written in UTC+3, even for trips abroad. The real
    offset is stored separately, so we convert using that.
    """
    moment = datetime.fromisoformat(segment[key])
    offset = segment[f"{key}TimezoneUtcOffsetMinutes"]
    return moment.astimezone(timezone(timedelta(minutes=offset))).replace(tzinfo=None)


def parse_segment(segment):
    """Return one table row, or None if the segment is not a trip or main visit."""
    if "activity" in segment:
        trip = segment["activity"]
        details = {
            "kind": "trip",
            "type": trip["topCandidate"]["type"].lower(),
            "distance_km": float(trip["distanceMeters"]) / 1000,
            "probability": trip["topCandidate"]["probability"],
        }
    # Level 1 visits are places inside another visit, so counting them would double the time.
    elif "visit" in segment and segment["visit"]["hierarchyLevel"] == 0:
        place = segment["visit"]["topCandidate"]
        details = {
            "kind": "visit",
            "type": PLACES.get(place["semanticType"], "other"),
            "probability": place["probability"],
        }
    else:
        return None

    # Subtract the original timestamps so a time zone change cannot affect the duration.
    duration = datetime.fromisoformat(segment["endTime"]) - datetime.fromisoformat(segment["startTime"])
    return {
        "start": local_time(segment, "startTime"),
        "end": local_time(segment, "endTime"),
        "hours": duration.total_seconds() / 3600,
        **details,
    }


def parse_timeline(path):
    with open(path, encoding="utf-8") as file:
        segments = json.load(file)["semanticSegments"]

    rows = [row for row in map(parse_segment, segments) if row is not None]
    table = pd.DataFrame(rows).sort_values("start", ignore_index=True)

    table["day"] = (table["start"] - pd.Timedelta(hours=DAY_START_HOUR)).dt.date
    table["speed_kmh"] = table["distance_km"] / table["hours"]
    columns = ["day", "start", "end", "hours", "kind", "type", "distance_km", "speed_kmh", "probability"]
    return table[columns]


def main():
    table = parse_timeline(RAW_FILE)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT_FILE, index=False, float_format="%.4f")

    walks = table[table["type"] == "walking"]
    print(f"Saved {len(table):,} rows to {OUT_FILE.relative_to(ROOT)}")
    print(f"Period: {table['day'].min()} to {table['day'].max()}")
    print(f"Walks: {len(walks):,}, {walks['distance_km'].sum():,.1f} km before cleaning, on {walks['day'].nunique()} days")
    print("\nRows and hours by type:")
    print(table.groupby(["kind", "type"])["hours"].agg(["count", "sum"]).round(1).to_string())


if __name__ == "__main__":
    main()

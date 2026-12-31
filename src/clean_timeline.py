"""Clean the parsed Timeline and build one row per day of walking.

Input:  data/interim/timeline.csv        (from parse_timeline.py)
Output: data/interim/walking_daily.csv

Each day gets a status, because "no walk recorded" can mean two different things:
  observed   the phone tracked nearly the whole day, so 0 km really means 0 km
  long_stay  the day is only covered thanks to a visit of more than 48 hours,
             which may be a real stay or a phone that stopped updating
  missing    too little tracking to say anything

walk_km is filled only for observed days. recorded_km keeps the total for every day.

Run from the project folder:  python src/clean_timeline.py
"""

import pandas as pd

from parse_timeline import DAY_START_HOUR, ROOT

IN_FILE = ROOT / "data" / "interim" / "timeline.csv"
OUT_FILE = ROOT / "data" / "interim" / "walking_daily.csv"

MAX_WALK_SPEED = 8       # km/h. Faster "walks" are probably vehicles or runs.
STALLED_SPEED = 0.5      # km/h. Slower than this for hours means tracking stalled.
STALLED_HOURS = 3
LONG_STAY_HOURS = 48
MIN_TRACKED_HOURS = 20   # hours out of 24 needed to trust a day


def label_walks(timeline):
    """Say for each row whether it is a usable walk, and if not, why."""
    is_walk = timeline["type"] == "walking"
    speed = timeline["speed_kmh"]

    label = pd.Series("not_walk", index=timeline.index)
    label[is_walk] = "ok"
    label[is_walk & (timeline["distance_km"] == 0)] = "zero_distance"
    label[is_walk & (speed > MAX_WALK_SPEED)] = "too_fast"
    # Checked last: a stalled segment also tells us that those hours were not tracked.
    label[is_walk & (speed < STALLED_SPEED) & (timeline["hours"] > STALLED_HOURS)] = "stalled"
    return label


def split_by_day(timeline):
    """Cut every row at 04:00, so a long visit is shared between the days it covers."""
    pieces = []
    for row in timeline.itertuples():
        start = row.start
        while start < row.end:
            day = (start - pd.Timedelta(hours=DAY_START_HOUR)).normalize()
            next_day = day + pd.Timedelta(days=1, hours=DAY_START_HOUR)
            end = min(row.end, next_day)
            pieces.append({
                "day": day,
                "type": row.type,
                "stalled": row.label == "stalled",
                "long_stay": row.kind == "visit" and row.hours > LONG_STAY_HOURS,
                "hours": (end - start).total_seconds() / 3600,
            })
            start = end
    return pd.DataFrame(pieces)


def build_daily(timeline):
    timeline = timeline.assign(label=label_walks(timeline))
    pieces = split_by_day(timeline)
    pieces = pieces[~pieces["stalled"]]
    days = pd.date_range(timeline["day"].min(), timeline["day"].max(), name="day")

    def hours_per_day(mask):
        return pieces[mask].groupby("day")["hours"].sum().reindex(days, fill_value=0)

    walks = timeline[timeline["label"] == "ok"].groupby("day")["distance_km"]
    runs = timeline[timeline["type"] == "running"].groupby("day")["distance_km"]

    daily = pd.DataFrame(index=days)
    daily["tracked_hours"] = hours_per_day(~pieces["long_stay"])
    daily["long_stay_hours"] = hours_per_day(pieces["long_stay"])
    daily["home_hours"] = hours_per_day(pieces["type"] == "home")
    daily["walk_count"] = walks.size().reindex(days, fill_value=0)
    daily["recorded_km"] = walks.sum().reindex(days, fill_value=0)
    daily["run_km"] = runs.sum().reindex(days, fill_value=0)

    covered = daily["tracked_hours"] + daily["long_stay_hours"]
    daily["status"] = "missing"
    daily.loc[covered >= MIN_TRACKED_HOURS, "status"] = "long_stay"
    daily.loc[daily["tracked_hours"] >= MIN_TRACKED_HOURS, "status"] = "observed"
    daily["walk_km"] = daily["recorded_km"].where(daily["status"] == "observed")
    return timeline, daily


def main():
    timeline = pd.read_csv(IN_FILE, parse_dates=["day", "start", "end"])
    timeline, daily = build_daily(timeline)
    daily.to_csv(OUT_FILE, float_format="%.4f")

    walks = timeline[timeline["type"] == "walking"]
    print("Walks by cleaning rule:")
    print(walks.groupby("label").agg(walks=("hours", "size"), km=("distance_km", "sum"), hours=("hours", "sum")).round(1).to_string())
    print("\nDays by status:")
    print(daily.groupby("status").agg(days=("walk_count", "size"), days_without_walk=("walk_count", lambda n: (n == 0).sum()), km=("recorded_km", "sum")).round(1).to_string())
    observed = daily["walk_km"].dropna()
    print(f"\nObserved days: mean {observed.mean():.2f} km, median {observed.median():.2f} km, max {observed.max():.1f} km")


if __name__ == "__main__":
    main()

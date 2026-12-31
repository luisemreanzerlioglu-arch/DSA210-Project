import pandas as pd

MAX_GAP = 20  # minutes

df = pd.read_csv("data/interim/youtube.csv", parse_dates=["day", "time"])
df = df[(df["kind"] == "video") & df["day"].between("2024-07-26", "2026-11-29")]
df = df.sort_values("time")

# YouTube doesn't save watch time, so use the gap until the next video
gap = (df["time"].shift(-1) - df["time"]).dt.total_seconds() / 60
same_session = gap <= MAX_GAP
df["minutes"] = gap.where(same_session, gap[same_session].median())
df["session"] = (~same_session).shift(fill_value=False).cumsum()

sessions = df.groupby("session").agg(
    day=("day", "first"), start=("time", "first"), videos=("time", "size"), minutes=("minutes", "sum"))

# evening = 8 pm to 4 am
evening = df[(df["time"].dt.hour >= 20) | (df["time"].dt.hour < 4)]

daily = pd.DataFrame(index=pd.date_range("2024-07-26", "2026-11-29", name="day"))
daily["yt_videos"] = df.groupby("day").size()
daily["yt_minutes"] = df.groupby("day")["minutes"].sum()
daily["yt_evening_videos"] = evening.groupby("day").size()
daily["yt_evening_minutes"] = evening.groupby("day")["minutes"].sum()
daily["yt_sessions"] = sessions.groupby("day").size()
daily["yt_longest_session"] = sessions.groupby("day")["minutes"].max()
daily = daily.fillna(0)

sessions.to_csv("data/interim/youtube_sessions.csv", index=False, float_format="%.2f")
daily.to_csv("data/interim/youtube_daily.csv", float_format="%.2f")
print(len(df), "videos,", len(sessions), "sessions")
print(daily.describe().round(1))

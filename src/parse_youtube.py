"""Turn the YouTube watch history into a table with one row per history entry.

Input:  "izleme geçmişi.html" from Google Takeout, anywhere inside data/ (raw export, private)
Output: data/interim/youtube.csv (contains titles and channels, so it stays private)

The history mixes different things, so every entry gets a kind:
  video   a normal YouTube video
  music   something played in YouTube Music
  ad      shown by Google Ads, not chosen by me
  post    a community post
  other   anything else

Run from the project folder:  python src/parse_youtube.py
"""

import html
import re
from datetime import datetime

import pandas as pd

from parse_timeline import DAY_START_HOUR, ROOT

FILE_NAME = "izleme geçmişi.html"
OUT_FILE = ROOT / "data" / "interim" / "youtube.csv"

MONTHS = {name: number for number, name in enumerate(
    ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"], start=1)}

# Example: "30 Kas 2026 20:46:01 GMT+03:00". Every entry in the export uses GMT+03:00.
DATE = re.compile(r"(\d{1,2}) (\w{3}) (\d{4}) (\d{2}):(\d{2}):(\d{2}) GMT\+03:00")
LINK = re.compile(r'<a href="([^"]*)"[^>]*>(.*?)</a>', re.DOTALL)

# The file is about 85 MB of very regular HTML. Splitting it at each entry is much
# faster and lighter on memory than building a full HTML tree.
ENTRY_START = '<div class="outer-cell'
BODY = re.compile(r'mdl-typography--body-1">(.*?)</div>', re.DOTALL)


def find_kind(entry, links):
    """Decide what an entry is. Ads are checked first, because they also link to videos."""
    first_url = links[0][0] if links else ""
    if "Google Reklamlar" in entry or "Reklam İzlendi" in entry:
        return "ad"
    if "music.youtube.com" in first_url:
        return "music"
    if "/watch?v=" in first_url:
        return "video"
    if "/post/" in first_url:
        return "post"
    return "other"


def parse_entry(entry):
    body = BODY.search(entry).group(1)
    links = LINK.findall(body)

    # Take the last date, in case a video title contains something that looks like one.
    day, month, year, hour, minute, second = DATE.findall(body)[-1]
    time = datetime(int(year), MONTHS[month], int(day), int(hour), int(minute), int(second))

    return {
        "time": time,
        "kind": find_kind(entry, links),
        "title": html.unescape(links[0][1]) if links else None,
        "channel": html.unescape(links[1][1]) if len(links) > 1 else None,
        "url": html.unescape(links[0][0]) if links else None,
    }


def parse_youtube(path):
    entries = path.read_text(encoding="utf-8").split(ENTRY_START)[1:]
    table = pd.DataFrame([parse_entry(entry) for entry in entries])
    table = table.sort_values("time", ignore_index=True)
    table.insert(0, "day", (table["time"] - pd.Timedelta(hours=DAY_START_HOUR)).dt.date)
    return table


def main():
    files = list((ROOT / "data").rglob(FILE_NAME))
    if len(files) != 1:
        raise SystemExit(f"Expected one '{FILE_NAME}' inside data/, found {len(files)}")

    table = parse_youtube(files[0])
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT_FILE, index=False)

    print(f"Saved {len(table):,} entries to {OUT_FILE.relative_to(ROOT)}")
    print(f"Period: {table['time'].min()} to {table['time'].max()}")
    print("\nEntries by year and kind:")
    print(pd.crosstab(table["time"].dt.year, table["kind"], margins=True).to_string())


if __name__ == "__main__":
    main()

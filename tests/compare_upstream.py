#!/usr/bin/env python3
"""Compares this fork's output with upstream solunar2 50bc81c, which
tests/run.sh builds.

  python3 tests/compare_upstream.py <upstream solunar> <this solunar> [--year 2026]

For several places and time zones and every day of --year:
- JSON (-f -j): the fork's output is valid JSON and begins with upstream's,
  byte for byte, up to the end of "moon age"; what follows is only the keys
  this fork adds ("transits", "lower transits", "moon declination",
  "moon distance").
- text (-f, and without -f): the same lines, except the moon distance
  (now from Meeus) and the "perigee" / "supermoon" line that depends on it,
  and the lines this fork adds with -f (transits and declination).
Exit 1 on any other difference.
"""
import datetime
import json
import subprocess
import sys

PLACES = [
    (35.689, 51.389, "Asia/Tehran"),
    (27.18, 56.27, "Asia/Tehran"),
    (-33.87, 151.21, "Australia/Sydney"),
    (64.15, -21.94, "Atlantic/Reykjavik"),
    (40.71, -74.01, "America/New_York"),
    (69.65, 18.96, "Europe/Oslo"),  # Tromso: days without moonrise or moonset
    (0.0, 0.0, "Etc/UTC"),
]
NEW_KEYS = ["transits", "lower transits", "moon declination", "moon distance"]
NEW_TEXT = ("  Moon transit ", "  No moon transit", "  Moon lower transit ", "  No moon lower transit",
            "  Moon declination ")
DISTANCE_TEXT = ("  Moon distance ", "  perigee")


def run(binary, *args):
    return subprocess.run([binary, *args], capture_output=True, text=True, check=True).stdout


def main():
    upstream, fork = sys.argv[1], sys.argv[2]
    year = int(sys.argv[sys.argv.index("--year") + 1]) if "--year" in sys.argv else 2026
    failures, cases, distance_lines = [], 0, 0
    for lat, lon, tz in PLACES:
        day = datetime.date(year, 1, 1)
        while day.year == year:
            cases += 1
            base = ["-l", str(lat), "-o", str(lon), "-d", day.isoformat(), "-t", tz]
            old, new = run(upstream, "-f", "-j", *base), run(fork, "-f", "-j", *base)
            # upstream ends: "moon age":<n>\n}}\n
            head = old[: old.rindex("\n}}")]
            if not new.startswith(head + ",\n"):
                failures.append(f"{base}: JSON before the new keys differs")
            else:
                moon = json.loads(new)["moon"]
                added = [k for k in moon if k not in json.loads(old)["moon"]]
                if added != NEW_KEYS:
                    failures.append(f"{base}: added keys {added}")
            for full in (["-f"], []):
                old_lines = run(upstream, *full, *base).splitlines()
                new_lines = [l for l in run(fork, *full, *base).splitlines() if not l.startswith(NEW_TEXT)]
                strip = lambda lines: [l for l in lines if not l.startswith(DISTANCE_TEXT)]
                if strip(old_lines) != strip(new_lines):
                    failures.append(f"{base} {full}: text differs beyond the distance lines")
                distance_lines += old_lines != new_lines
            day += datetime.timedelta(days=1)
    print(f"{cases} days and places: JSON as upstream up to \"moon age\", text as upstream but the distance "
          f"lines ({distance_lines} outputs differ there)")
    for line in failures[:20]:
        print("FAIL", line)
    if failures:
        print(f"FAIL {len(failures)} differences")
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()

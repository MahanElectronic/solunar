#!/usr/bin/env python3
"""Compares what this fork adds to solunar's JSON with PyEphem (an
independent ephemeris: pip install ephem).

  python3 tests/compare_ephem.py [path of solunar] [--year 2026] [--step 1]

For each place below and every --step-th day of --year (local dates):
- "transits" and "lower transits": the same number as PyEphem's transits and
  antitransits that day, each at most TRANSIT_TOLERANCE_S seconds from it
  (solunar prints HH:MM, cut to the minute, so PyEphem's time must fall in
  that minute or within the tolerance around it); an event within
  EDGE_S seconds of midnight may fall on either day;
- "moon declination" within DECLINATION_TOLERANCE degrees of PyEphem's
  apparent geocentric declination, at 00:00 local time of the day (with -d
  that is solunar's time for the moon's phase, age, distance and
  declination; without -d it is 12:00 today);
- "moon distance" within DISTANCE_TOLERANCE_KM of PyEphem's.
Prints the largest differences; exit 1 when one is over its tolerance.
"""
import datetime
import json
import subprocess
import sys
from zoneinfo import ZoneInfo

import ephem

TRANSIT_TOLERANCE_S = 60
EDGE_S = 120
DECLINATION_TOLERANCE = 0.1
DISTANCE_TOLERANCE_KM = 50

# name, latitude, longitude, time zone
PLACES = [
    ("Tehran", 35.689, 51.389, "Asia/Tehran"),
    ("Bandar Abbas", 27.18, 56.27, "Asia/Tehran"),
    ("Bushehr", 28.97, 50.84, "Asia/Tehran"),
    ("Chabahar", 25.29, 60.64, "Asia/Tehran"),
    ("Dubai", 25.27, 55.30, "Asia/Dubai"),
    ("Sydney", -33.87, 151.21, "Australia/Sydney"),
    ("Reykjavik", 64.15, -21.94, "Atlantic/Reykjavik"),
    ("New York", 40.71, -74.01, "America/New_York"),
    ("UTC, 0/0", 0.0, 0.0, "Etc/UTC"),
]


def solunar(binary, lat, lon, day, tz):
    out = subprocess.run([binary, "-f", "-j", "-l", str(lat), "-o", str(lon), "-d", day.isoformat(), "-t", tz],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def ephem_events(lat, lon, start_utc, end_utc, antitransit):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.elevation, obs.pressure = str(lat), str(lon), 0, 0
    moon = ephem.Moon()
    events, t = [], ephem.Date(start_utc)
    while True:
        obs.date = t
        nxt = obs.next_antitransit(moon) if antitransit else obs.next_transit(moon)
        when = ephem.Date(nxt).datetime().replace(tzinfo=datetime.timezone.utc)
        if when >= end_utc:
            return events
        events.append(when)
        t = ephem.Date(nxt + ephem.second)


def main():
    args = sys.argv[1:]
    binary = args[0] if args and not args[0].startswith("--") else "./solunar"
    year = int(args[args.index("--year") + 1]) if "--year" in args else 2026
    step = int(args[args.index("--step") + 1]) if "--step" in args else 1
    worst = {"transit": 0.0, "declination": 0.0, "distance": 0.0}
    failures, days, events = [], 0, 0
    for name, lat, lon, tz in PLACES:
        zone = ZoneInfo(tz)
        day = datetime.date(year, 1, 1)
        while day.year == year:
            days += 1
            got = solunar(binary, lat, lon, day, tz)["moon"]
            start = datetime.datetime(day.year, day.month, day.day, tzinfo=zone)
            end = start + datetime.timedelta(days=1)
            start_utc, end_utc = start.astimezone(datetime.timezone.utc), end.astimezone(datetime.timezone.utc)
            for key, anti in (("transits", False), ("lower transits", True)):
                want = ephem_events(lat, lon, start_utc - datetime.timedelta(seconds=EDGE_S),
                                    end_utc + datetime.timedelta(seconds=EDGE_S), anti)
                inside = [w for w in want if start_utc <= w < end_utc]
                edge = [w for w in want if abs((w - start_utc).total_seconds()) < EDGE_S
                        or abs((w - end_utc).total_seconds()) < EDGE_S]
                shown = got[key]
                if not (len(inside) - len(edge) <= len(shown) <= len(inside) + len(edge)):
                    failures.append(f"{name} {day} {key}: solunar {shown}, PyEphem {[w.astimezone(zone).strftime('%H:%M:%S') for w in inside]}")
                    continue
                for text in shown:
                    hh, mm = map(int, text.split(":"))
                    # A local time a clock change repeats stands for either
                    # instant (fold 0 and 1).
                    minutes = {datetime.datetime(day.year, day.month, day.day, hh, mm, fold=fold, tzinfo=zone)
                               .astimezone(datetime.timezone.utc) for fold in (0, 1)}
                    if not want:
                        failures.append(f"{name} {day} {key}: {text} has no PyEphem event")
                        continue
                    # 0..60 s after the printed minute is exact.
                    miss, near = min((max(0.0, -(w - m).total_seconds(), (w - m).total_seconds() - 60), w)
                                     for m in minutes for w in want)
                    worst["transit"] = max(worst["transit"], miss)
                    events += 1
                    if miss > TRANSIT_TOLERANCE_S:
                        failures.append(f"{name} {day} {key}: {text}, PyEphem {near.astimezone(zone).strftime('%H:%M:%S')}")
            moon = ephem.Moon(ephem.Date(start_utc.replace(tzinfo=None)))
            dec = abs(got["moon declination"] - float(moon.g_dec) * 180 / 3.141592653589793)
            dist = abs(got["moon distance"] - moon.earth_distance * ephem.meters_per_au / 1000)
            worst["declination"] = max(worst["declination"], dec)
            worst["distance"] = max(worst["distance"], dist)
            if dec > DECLINATION_TOLERANCE:
                failures.append(f"{name} {day} declination off by {dec:.3f} degrees")
            if dist > DISTANCE_TOLERANCE_KM:
                failures.append(f"{name} {day} distance off by {dist:.0f} km")
            day += datetime.timedelta(days=step)
    print(f"{len(PLACES)} places, {days} days, {events} transits: largest differences from PyEphem "
          f"{worst['transit']:.0f} s beyond the printed minute (tolerance {TRANSIT_TOLERANCE_S}), "
          f"declination {worst['declination']:.3f} degrees (tolerance {DECLINATION_TOLERANCE}), "
          f"distance {worst['distance']:.1f} km (tolerance {DISTANCE_TOLERANCE_KM})")
    for line in failures[:20]:
        print("FAIL", line)
    if failures:
        print(f"FAIL {len(failures)} differences over tolerance")
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()

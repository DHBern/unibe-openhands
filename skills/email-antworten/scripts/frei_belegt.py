#!/usr/bin/env python3
"""Free/busy from an iCalendar feed, without any appointment content.

    python3 frei_belegt.py [--von 2026-11-16] [--tage 10] [--dauer 60]
                           [--start 08:00] [--ende 18:00] [--ics DATEI] [--json]

Source of the calendar, first match wins:
  1. --ics DATEI            a local .ics file (e.g. an export)
  2. $UNIBE_FREEBUSY_URL    the published Outlook calendar URL ("Can view when I'm busy")
  3. /projects/.email-antworten/frei-belegt-url.txt   the same URL in a file

Only DTSTART/DTEND/DURATION, recurrence rules and the busy status are read.
SUMMARY, DESCRIPTION, LOCATION, ATTENDEE and every other field are dropped
while parsing and never printed. The URL itself is never printed either.

Standard library only (the agent-canvas image has no icalendar/dateutil).
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

LOCAL = ZoneInfo("Europe/Zurich")
URL_FILE = Path("/projects/.email-antworten/frei-belegt-url.txt")

# Exchange writes Windows zone names into TZID.
WINDOWS_TZ = {
    "W. Europe Standard Time": "Europe/Zurich",
    "Central Europe Standard Time": "Europe/Budapest",
    "Romance Standard Time": "Europe/Paris",
    "Central European Standard Time": "Europe/Warsaw",
    "GMT Standard Time": "Europe/London",
    "Greenwich Standard Time": "Atlantic/Reykjavik",
    "E. Europe Standard Time": "Europe/Chisinau",
    "FLE Standard Time": "Europe/Kiev",
    "GTB Standard Time": "Europe/Bucharest",
    "Eastern Standard Time": "America/New_York",
    "Central Standard Time": "America/Chicago",
    "Mountain Standard Time": "America/Denver",
    "Pacific Standard Time": "America/Los_Angeles",
    "Tokyo Standard Time": "Asia/Tokyo",
    "China Standard Time": "Asia/Shanghai",
    "India Standard Time": "Asia/Kolkata",
    "AUS Eastern Standard Time": "Australia/Sydney",
    "UTC": "UTC",
    "Coordinated Universal Time": "UTC",
}
KEEP = {"DTSTART", "DTEND", "DURATION", "RRULE", "EXDATE", "RECURRENCE-ID",
        "TRANSP", "STATUS", "X-MICROSOFT-CDO-BUSYSTATUS", "UID"}
WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
WT_DE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
warnings = set()


def die(msg):
    print(f"Fehler: {msg}", file=sys.stderr)
    sys.exit(2)


def read_source(ics_path):
    if ics_path:
        return Path(ics_path).read_text(encoding="utf-8", errors="replace")
    url = os.environ.get("UNIBE_FREEBUSY_URL", "").strip()
    if not url and URL_FILE.exists():
        url = URL_FILE.read_text().strip()
    if not url:
        die("kein Kalender eingerichtet. Siehe SKILL.md, Abschnitt «Kalender einrichten».")
    if not url.startswith("https://"):
        die("die Kalender-URL muss mit https:// beginnen.")
    req = urllib.request.Request(url, headers={"User-Agent": "unibe-openhands-freebusy"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001 - never echo the URL, it is a capability
        die(f"Kalender nicht abrufbar ({type(e).__name__}). URL prüfen oder neu veröffentlichen.")


def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def parse_line(line):
    head, _, value = line.partition(":")
    parts = head.split(";")
    params = {}
    for p in parts[1:]:
        k, _, v = p.partition("=")
        params[k.upper()] = v.strip('"')
    return parts[0].upper(), params, value


def zone(tzid):
    if not tzid:
        return LOCAL
    name = WINDOWS_TZ.get(tzid, tzid)
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        warnings.add(f"Zeitzone «{tzid}» unbekannt, als Europe/Zurich gelesen")
        return LOCAL


def parse_dt(value, params):
    """Return (aware datetime, is_all_day)."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        d = datetime.strptime(value[:8], "%Y%m%d")
        return d.replace(tzinfo=LOCAL), True
    if value.endswith("Z"):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC), False
    return datetime.strptime(value[:15], "%Y%m%dT%H%M%S").replace(tzinfo=zone(params.get("TZID"))), False


def parse_duration(v):
    m = re.fullmatch(r"([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", v.strip())
    if not m:
        return None
    sign = -1 if m.group(1) == "-" else 1
    w, d, h, mi, s = (int(x or 0) for x in m.groups()[1:])
    return sign * timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


def read_events(text):
    events, cur, depth = [], None, 0
    for line in unfold(text):
        if line == "BEGIN:VEVENT":
            cur, depth = {"EXDATE": []}, 0
            continue
        if cur is None:
            continue
        if line.startswith("BEGIN:"):  # VALARM etc.
            depth += 1
            continue
        if line.startswith("END:") and depth:
            depth -= 1
            continue
        if line == "END:VEVENT":
            events.append(cur)
            cur = None
            continue
        if depth:
            continue
        name, params, value = parse_line(line)
        if name not in KEEP:
            continue  # summary, description, location, attendees: dropped here
        if name == "EXDATE":
            for v in value.split(","):
                cur["EXDATE"].append(parse_dt(v, params)[0])
        elif name in ("DTSTART", "DTEND", "RECURRENCE-ID"):
            cur[name] = parse_dt(value, params)
        else:
            cur[name] = value.strip()
    return events


def status(ev):
    s = ev.get("X-MICROSOFT-CDO-BUSYSTATUS", "").upper()
    if s in ("FREE", "WORKINGELSEWHERE"):
        return None
    if ev.get("STATUS", "").upper() == "CANCELLED":
        return None
    if not s and ev.get("TRANSP", "").upper() == "TRANSPARENT":
        return None
    return {"TENTATIVE": "vorläufig", "OOF": "abwesend"}.get(s, "belegt")


def rrule_dates(start, rule, until_limit):
    """Yield occurrence starts (aware, local wall time kept) up to until_limit."""
    r = dict(p.split("=", 1) for p in rule.split(";") if "=" in p)
    freq = r.get("FREQ", "").upper()
    interval = int(r.get("INTERVAL", "1"))
    count = int(r["COUNT"]) if "COUNT" in r else None
    until = None
    if "UNTIL" in r:
        u, _ = parse_dt(r["UNTIL"], {})
        until = u
    byday = [x for x in r.get("BYDAY", "").split(",") if x]
    bymonthday = [int(x) for x in r.get("BYMONTHDAY", "").split(",") if x]
    bymonth = [int(x) for x in r.get("BYMONTH", "").split(",") if x]
    setpos = [int(x) for x in r.get("BYSETPOS", "").split(",") if x]
    tz, wall = start.tzinfo, start.timetz().replace(tzinfo=None)

    def mk(d):
        return datetime.combine(d, wall).replace(tzinfo=tz)

    def month_days(y, m):
        first = date(y, m, 1)
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        days = [first + timedelta(i) for i in range((nxt - first).days)]
        out = []
        if byday:
            for spec in byday:
                mm = re.fullmatch(r"([+-]?\d+)?([A-Z]{2})", spec)
                n, wd = (int(mm.group(1)) if mm.group(1) else None), WEEKDAYS.index(mm.group(2))
                hits = [d for d in days if d.weekday() == wd]
                out += hits if n is None else ([hits[n - 1]] if n > 0 and n <= len(hits) else
                                                [hits[n]] if n < 0 and -n <= len(hits) else [])
        if bymonthday:
            md = [days[k - 1] if k > 0 else days[k] for k in bymonthday if abs(k) <= len(days)]
            out = [d for d in out if d in md] if byday else md
        if not byday and not bymonthday:
            out = [date(y, m, start.day)] if start.day <= len(days) else []
        out = sorted(set(out))
        if setpos:
            out = sorted({out[p - 1] if p > 0 else out[p] for p in setpos if abs(p) <= len(out)})
        return out

    n = 0
    d0 = start.date()
    step = 0
    while True:
        if freq == "DAILY":
            cands = [d0 + timedelta(days=step * interval)]
        elif freq == "WEEKLY":
            monday = d0 - timedelta(days=d0.weekday()) + timedelta(weeks=step * interval)
            wds = [WEEKDAYS.index(x[-2:]) for x in byday] or [d0.weekday()]
            cands = sorted(monday + timedelta(days=w) for w in wds)
        elif freq == "MONTHLY":
            mi = d0.month - 1 + step * interval
            cands = month_days(d0.year + mi // 12, mi % 12 + 1)
        elif freq == "YEARLY":
            y = d0.year + step * interval
            cands = []
            for m in (bymonth or [d0.month]):
                if byday or bymonthday:
                    cands += month_days(y, m)
                elif start.day <= 28 or m != 2:
                    cands.append(date(y, m, start.day))
        else:
            warnings.add(f"Wiederholung FREQ={freq} nicht unterstützt")
            yield start
            return
        step += 1
        if not cands and step > 5000:
            return
        for d in cands:
            if d < d0:
                continue
            occ = mk(d)
            if until and occ > until:
                return
            if count is not None and n >= count:
                return
            n += 1
            if occ > until_limit:
                return
            yield occ
        if step > 20000:
            return


def busy_blocks(events, w_start, w_end):
    overrides = {}
    for ev in events:
        if "RECURRENCE-ID" in ev:
            overrides.setdefault(ev.get("UID"), {})[ev["RECURRENCE-ID"][0]] = ev
    blocks = []
    for ev in events:
        if "DTSTART" not in ev or "RECURRENCE-ID" in ev:
            continue
        start, allday = ev["DTSTART"]
        if "DTEND" in ev:
            length = ev["DTEND"][0] - start
        elif "DURATION" in ev and parse_duration(ev["DURATION"]) is not None:
            length = parse_duration(ev["DURATION"])
        else:
            length = timedelta(days=1) if allday else timedelta(0)
        starts = rrule_dates(start, ev["RRULE"], w_end) if "RRULE" in ev else [start]
        exdates = set(ev["EXDATE"])
        mine = overrides.get(ev.get("UID"), {})
        for s in starts:
            if s in exdates or s in mine:
                continue
            e = s + length
            st = status(ev)
            if st and e > w_start and s < w_end:
                blocks.append((s, e, st, allday))
    for evs in overrides.values():
        for ev in evs.values():
            if "DTSTART" not in ev:
                continue
            s, allday = ev["DTSTART"]
            e = ev["DTEND"][0] if "DTEND" in ev else s + (parse_duration(ev.get("DURATION", "")) or timedelta(0))
            st = status(ev)
            if st and e > w_start and s < w_end:
                blocks.append((s, e, st, allday))
    return sorted((s.astimezone(LOCAL), e.astimezone(LOCAL), st, ad) for s, e, st, ad in blocks)


def merge(blocks):
    """Join overlapping or touching blocks of the same status."""
    out = []
    for s, e, st, ad in sorted(blocks):
        for i, (s2, e2, st2, ad2) in enumerate(out):
            if st2 == st and s <= e2 and e >= s2:
                out[i] = (min(s, s2), max(e, e2), st, ad and ad2)
                break
        else:
            out.append((s, e, st, ad))
    return sorted(out)


def free_slots(blocks, day, t_start, t_end, min_len, not_before=None):
    lo = datetime.combine(day, t_start, LOCAL)
    hi = datetime.combine(day, t_end, LOCAL)
    if not_before and not_before > lo:
        lo = not_before
    cur, out = lo, []
    for s, e, st, _ in blocks:
        if e <= lo or s >= hi:
            continue
        if s > cur and s - cur >= min_len:
            out.append((cur, min(s, hi)))
        cur = max(cur, e)
    if hi > cur and hi - cur >= min_len:
        out.append((cur, hi))
    return out


def hm(t):
    return t.strftime("%H:%M")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ics")
    ap.add_argument("--von", help="erster Tag, JJJJ-MM-TT (Standard: heute)")
    ap.add_argument("--tage", type=int, default=10, help="Anzahl Kalendertage (max. 62)")
    ap.add_argument("--dauer", type=int, default=30, help="Mindestlänge einer freien Lücke in Minuten")
    ap.add_argument("--start", default="08:00")
    ap.add_argument("--ende", default="18:00")
    ap.add_argument("--wochenende", action="store_true", help="auch Sa/So zeigen")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    first = date.fromisoformat(a.von) if a.von else datetime.now(LOCAL).date()
    days = max(1, min(a.tage, 62))
    t0, t1 = time.fromisoformat(a.start), time.fromisoformat(a.ende)
    w_start = datetime.combine(first, time(0), LOCAL)
    w_end = w_start + timedelta(days=days)
    blocks = busy_blocks(read_events(read_source(a.ics)), w_start, w_end)
    now = datetime.now(LOCAL)
    # free time starts at the next quarter hour, never in the past
    soonest = (now + timedelta(minutes=15 - now.minute % 15)).replace(second=0, microsecond=0)

    result = []
    for i in range(days):
        d = first + timedelta(days=i)
        if d.weekday() >= 5 and not a.wochenende:
            continue
        lo, hi = datetime.combine(d, time(0), LOCAL), datetime.combine(d, time(0), LOCAL) + timedelta(days=1)
        todays = merge(b for b in blocks if b[1] > lo and b[0] < hi)
        result.append({
            "datum": d.isoformat(),
            "wochentag": WT_DE[d.weekday()],
            "belegt": [{"von": hm(max(s, lo)), "bis": "24:00" if e >= hi else hm(e), "status": st}
                       for s, e, st, _ in todays],
            "frei": [{"von": hm(s), "bis": hm(e)}
                     for s, e in free_slots(todays, d, t0, t1, timedelta(minutes=a.dauer), soonest)],
        })

    if a.json:
        print(json.dumps({"zeitzone": "Europe/Zurich", "tage": result,
                          "hinweise": sorted(warnings)}, ensure_ascii=False, indent=1))
        return
    print(f"Frei/Belegt (Europe/Zurich), Arbeitszeit {a.start}–{a.ende}, Lücken ab {a.dauer} min")
    for r in result:
        tag = f"{r['wochentag']} {date.fromisoformat(r['datum']).strftime('%d.%m.%Y')}"
        frei = ", ".join(f"{x['von']}–{x['bis']}" for x in r["frei"]) or "keine Lücke"
        belegt = ", ".join(f"{x['von']}–{x['bis']}" + ("" if x["status"] == "belegt" else f" ({x['status']})")
                           for x in r["belegt"]) or "–"
        print(f"{tag}: frei {frei} | belegt {belegt}")
    for w in sorted(warnings):
        print(f"Hinweis: {w}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Stock and date computation for the mai-drugs skill. Standard library only.

Reads the real date from the system clock, never from the conversation.
Example: python3 calcola.py --units 87 --per-day 3 --advance 2 --country IT --tz Europe/Rome
"""
import argparse
import json
import math
from datetime import date, datetime, timedelta
from fractions import Fraction


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(y, month, day + 1)


def holidays(country, y):
    if country != "IT":
        return set()
    fixed = [(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15),
             (11, 1), (12, 8), (12, 25), (12, 26)]
    if y >= 2026:
        fixed.append((10, 4))
    return {date(y, m, d) for m, d in fixed} | {easter(y) + timedelta(days=1)}


def is_working(d, country, extra):
    return d.weekday() < 5 and d not in extra and d not in holidays(country, d.year)


def step_working(d, n, country, extra):
    """Move n working days from d (negative = backwards)."""
    step = timedelta(days=1 if n > 0 else -1)
    left = abs(n)
    while left:
        d += step
        if is_working(d, country, extra):
            left -= 1
    return d


def number(v):
    try:
        return Fraction(v.replace(",", "."))
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError(f"not a number: {v}")


def compute(today, units, per_day, advance, as_of=None, add=0, country="", extra=()):
    if units < 0 or add < 0 or per_day <= 0 or advance < 0:
        raise ValueError("units, add and advance must be >= 0 and per-day > 0")
    as_of = as_of or today
    if as_of > today:
        raise ValueError(f"as-of {as_of} is in the future: today is {today}")
    left = max(units - per_day * (today - as_of).days, 0) + add
    run_out = today + timedelta(days=math.floor(left / per_day))
    send = step_working(run_out, -advance, country, set(extra))
    return {
        "today": today.isoformat(),
        "units_left": float(left),
        "estimated": as_of < today,
        "run_out": run_out.isoformat(),
        "send_date": send.isoformat(),
        "send_weekday": send.strftime("%A"),
        "send_due": send <= today,
        "group_until": step_working(send, 1, country, set(extra)).isoformat(),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--today", action="store_true", help="only print the current date")
    p.add_argument("--units", type=number, help="units left at --as-of, before --add")
    p.add_argument("--per-day", type=number)
    p.add_argument("--advance", type=int, help="working days before run-out")
    p.add_argument("--as-of", type=date.fromisoformat, help="date of the count (default: today)")
    p.add_argument("--add", type=number, default=Fraction(0), help="units just picked up")
    p.add_argument("--country", default="", type=str.upper, help="IT = Italian public holidays")
    p.add_argument("--holiday", type=date.fromisoformat, action="append", default=[],
                   help="extra non-working day, repeatable")
    p.add_argument("--tz", help="e.g. Europe/Rome (default: system time zone)")
    a = p.parse_args()
    if a.tz:
        from zoneinfo import ZoneInfo
        try:
            today = datetime.now(ZoneInfo(a.tz)).date()
        except (KeyError, ValueError):
            p.error(f"unknown time zone: {a.tz}")
    else:
        today = date.today()
    if a.today:
        print(json.dumps({"today": today.isoformat(), "weekday": today.strftime("%A")}))
        return
    if a.units is None or a.per_day is None or a.advance is None:
        p.error("--units, --per-day and --advance are required")
    try:
        r = compute(today, a.units, a.per_day, a.advance, a.as_of, a.add, a.country, a.holiday)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(r))


if __name__ == "__main__":
    main()

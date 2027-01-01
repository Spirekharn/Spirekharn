import json
import os
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
CAL = "contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}"


def gql(query, **variables):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 json.dumps({"query": query, "variables": variables}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if out.get("errors"):
        raise SystemExit(out["errors"])
    return out["data"]["user"]


def days(u):
    return {date.fromisoformat(d["date"]): (d["contributionCount"], LEVELS.index(d["contributionLevel"]))
            for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]}


def streaks(counts, today):
    longest = run = 0
    prev = None
    for d in sorted(d for d, n in counts.items() if n):
        run = run + 1 if prev and d - prev == timedelta(1) else 1
        longest, prev = max(longest, run), d
    return (run if prev and (today - prev).days <= 1 else 0), longest


def collect(user):
    today = datetime.now(timezone.utc).date()
    u = gql("query($u:String!){user(login:$u){createdAt contributionsCollection{%s}"
            "repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){"
            "totalCount nodes{stargazerCount isFork primaryLanguage{name}}}}}" % CAL, u=user)
    year, every = days(u), {}
    for y in range(int(u["createdAt"][:4]), today.year + 1):
        every |= days(gql("query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){"
                          "contributionsCollection(from:$a,to:$b){%s}}}" % CAL,
                          u=user, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z"))
    every |= year
    counts = {d: n for d, (n, _) in every.items() if d <= today}
    active = [d for d in counts if counts[d]]
    best = max(active, key=lambda d: (counts[d], d), default=None)
    mine = [r for r in u["repositories"]["nodes"] if not r["isFork"]]

    months = []
    for i in range(11, -1, -1):
        y, m = divmod(today.year * 12 + today.month - 1 - i, 12)
        months.append((date(y, m + 1, 1), sum(n for d, n in counts.items() if (d.year, d.month) == (y, m + 1))))

    row = lambda d: (d.weekday() + 1) % 7       # sunday on top
    sunday = min(year) - timedelta(row(min(year)))
    skip = max(0, (max(year) - sunday).days // 7 - 52)
    cells = {((d - sunday).days // 7 - skip, row(d)): (n, lvl, d) for d, (n, lvl) in year.items() if d <= today}
    cells = {k: v for k, v in cells.items() if k[0] >= 0}

    current, longest = streaks(counts, today)
    return {"today": today, "cells": cells, "months": months, "current": current, "longest": longest,
            "year_total": sum(n for d, (n, _) in year.items() if d <= today), "all_total": sum(counts.values()),
            "since": min(active, default=today).year, "best": (best, counts[best]) if best else None,
            "repos": u["repositories"]["totalCount"], "stars": sum(r["stargazerCount"] for r in mine),
            "languages": Counter(r["primaryLanguage"]["name"] for r in mine if r["primaryLanguage"])}

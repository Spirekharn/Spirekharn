"""Collect public GitHub numbers for one user. Standard library only.

With GITHUB_TOKEN set (as in the workflow) it asks the GraphQL API; without one,
or if that fails, it reads the same numbers from the public profile pages.
"""
import html
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def _get(url, body=None, token=None):
    headers = {"User-Agent": "profile-readme-builder"}
    if token:
        headers["Authorization"] = "bearer " + token
    payload = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode("utf-8")


# ---------------------------------------------------------------- GraphQL
CAL = """contributionCalendar{weeks{contributionDays{
         date contributionCount contributionLevel}}}"""


def _gql(query, variables, token):
    out = json.loads(_get("https://api.github.com/graphql",
                          {"query": query, "variables": variables}, token))
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]["user"]


def _days(calendar):
    return {d["date"]: (d["contributionCount"], LEVELS[d["contributionLevel"]])
            for w in calendar["weeks"] for d in w["contributionDays"]}


def from_graphql(user, token, today):
    u = _gql("""query($u:String!){user(login:$u){createdAt
        contributionsCollection{%s}
        repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){
          totalCount nodes{stargazerCount isFork primaryLanguage{name}}}}}""" % CAL,
             {"u": user}, token)
    year = _days(u["contributionsCollection"]["contributionCalendar"])
    history = {}
    for y in range(int(u["createdAt"][:4]), today.year + 1):
        c = _gql("""query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){
            contributionsCollection(from:$a,to:$b){%s}}}""" % CAL,
                 {"u": user, "a": f"{y}-01-01T00:00:00Z", "b": f"{y}-12-31T23:59:59Z"}, token)
        history.update(_days(c["contributionsCollection"]["contributionCalendar"]))
    nodes = u["repositories"]["nodes"]
    return {"year": year, "history": history,
            "repos": u["repositories"]["totalCount"],
            "stars": sum(n["stargazerCount"] for n in nodes if not n["isFork"]),
            "languages": Counter(n["primaryLanguage"]["name"] for n in nodes
                                 if n["primaryLanguage"] and not n["isFork"])}


# ------------------------------------------------------------ public pages
def parse_calendar(page):
    tips = dict(re.findall(r'<tool-tip[^>]* for="([^"]+)"[^>]*>([^<]*)<', page))
    days = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        n = re.match(r"([\d,]+) contribution", tips.get(attr["id"], ""))
        days[attr["data-date"]] = (int(n[1].replace(",", "")) if n else 0, int(attr["data-level"]))
    if not days:
        raise RuntimeError("no contribution calendar found on the page")
    return days


def parse_repos(page):
    repos = []
    for block in re.split(r'<li class="[^"]*(?=\b(?:source|fork)\b)', page)[1:]:
        lang = re.search(r'programmingLanguage">([^<]+)<', block)
        star = re.search(r'/stargazers"[^>]*>(?:\s|<svg.*?</svg>)*([\d,]+)', block, re.S)
        repos.append({"fork": block.startswith("fork"),
                      "lang": html.unescape(lang[1]) if lang else None,
                      "stars": int(star[1].replace(",", "")) if star else 0})
    return repos


def from_pages(user, today):
    root = f"https://github.com/users/{user}/contributions"
    year = parse_calendar(_get(root))
    with ThreadPoolExecutor(6) as pool:      # GitHub opened in 2008; empty years cost nothing
        pages = pool.map(lambda y: _get(f"{root}?from={y}-01-01&to={y}-12-31"), range(2008, today.year + 1))
        history = {k: v for page in pages for k, v in parse_calendar(page).items()}
    repos, n = [], 1
    while True:
        found = parse_repos(_get(f"https://github.com/{user}?tab=repositories&page={n}"))
        repos += found
        if len(found) < 30:
            break
        n += 1
    return {"year": year, "history": history, "repos": len(repos),
            "stars": sum(r["stars"] for r in repos if not r["fork"]),
            "languages": Counter(r["lang"] for r in repos if r["lang"] and not r["fork"])}


# ----------------------------------------------------------------- summary
def streaks(counts, today):
    """(current, longest). A quiet *today* does not break the current streak."""
    longest = run = 0
    prev = None
    for d in sorted(k for k, n in counts.items() if n > 0 and k <= today):
        run = run + 1 if prev and d - prev == timedelta(1) else 1
        longest, prev = max(longest, run), d
    current = run if prev and (today - prev).days <= 1 else 0
    return current, longest


def summarise(raw, today):
    counts = {date.fromisoformat(k): v[0] for k, v in {**raw["history"], **raw["year"]}.items()
              if date.fromisoformat(k) <= today}
    year = sorted((date.fromisoformat(k), *v) for k, v in raw["year"].items()
                  if date.fromisoformat(k) <= today)
    current, longest = streaks(counts, today)
    active = [d for d, n in counts.items() if n]
    best = max(counts, key=lambda d: (counts[d], d)) if active else None
    months = []
    y, m = today.year, today.month
    for _ in range(12):
        months.insert(0, (date(y, m, 1), sum(n for d, n in counts.items() if (d.year, d.month) == (y, m))))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    # calendar grid: column = week starting Sunday, row = weekday
    first = year[0][0] - timedelta((year[0][0].weekday() + 1) % 7)
    weeks = (year[-1][0] - first).days // 7 + 1
    skip = max(0, weeks - 53)
    cells = {}
    for d, n, lvl in year:
        col = (d - first).days // 7 - skip
        if col >= 0:
            cells[col, (d.weekday() + 1) % 7] = (n, lvl, d)
    return {"today": today, "cells": cells, "year_total": sum(n for _, n, _ in year),
            "all_total": sum(counts.values()), "since": min(active).year if active else today.year,
            "current": current, "longest": longest,
            "best": (best, counts[best]) if best else None, "months": months,
            "repos": raw["repos"], "stars": raw["stars"], "languages": raw["languages"]}


def collect(user):
    today = datetime.now(timezone.utc).date()
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            return summarise(from_graphql(user, token, today), today)
        except Exception as err:  # fall through to the public pages
            print(f"GraphQL failed ({err}); reading public pages instead", file=sys.stderr)
    return summarise(from_pages(user, today), today)

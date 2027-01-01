"""Muncher: a maze chase. A basketball eats commits while four bugs hunt it.

Top-level commits are power-ups: bugs turn blue, run away and can be eaten.
"""
import heapq
import random
from collections import deque

from art import (COLS, CORAL, GOLD, GX, GY, INK, LEVEL, PINK, PITCH, ROWS, SKY, anim, cell_xy, hud,
                 months, move, popup, quiet, shown, sprite, straighten, svg, targets)

H, TICK = 200, .022
PAC, BUG, SCARED, EYES, POWER = 6, 7, 12, 3, 300       # ticks per square, and power-up length
HOME = [(26, 3), (25, 3), (27, 3), (26, 2)]
BUG_TINT = [CORAL, PINK, SKY, GOLD]
BUG_ART = ["a.......a", ".a.....a.", "..bbbbb..", ".bbbbbbb.", "abwwbwwba", ".bwkbwkb.", "abbbbbbba", ".bbbbbbb.",
           "a.bbbbb.a"]


def maze():
    """Mirrored maze on the calendar grid, with no dead ends. Same every night."""
    rng, mid = random.Random(8), COLS // 2
    links = set()

    def link(a, b):
        for p, q in ((a, b), ((COLS - 1 - a[0], a[1]), (COLS - 1 - b[0], b[1]))):
            links.add(frozenset((p, q)))

    def around(c, r):
        return [(c + a, r + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c + a <= mid and 0 <= r + b < ROWS]

    seen, stack = {(mid, 3)}, [(mid, 3)]
    while stack:
        fresh = [q for q in around(*stack[-1]) if q not in seen]
        if not fresh:
            stack.pop()
            continue
        q = rng.choice(fresh)
        link(stack[-1], q)
        seen.add(q)
        stack.append(q)
    for c in range(mid + 1):
        for r in range(ROWS):
            shut = [q for q in around(c, r) if frozenset(((c, r), q)) not in links]
            rng.shuffle(shut)
            while shut and (sum((c, r) in pair for pair in links) < 2 or rng.random() < .22):
                link((c, r), shut.pop())
    graph = {(c, r): [] for c in range(COLS) for r in range(ROWS)}
    for pair in links:
        a, b = tuple(pair)
        graph[a].append(b)
        graph[b].append(a)
    return {k: sorted(v) for k, v in graph.items()}


def distances(graph):
    table = {}
    for s in graph:
        d, queue = {s: 0}, deque([s])
        while queue:
            p = queue.popleft()
            for q in graph[p]:
                if q not in d:
                    d[q] = d[p] + 1
                    queue.append(q)
        table[s] = d
    return table


class Walker:
    """Something walking from square `src` to square `to` between ticks t0 and t1."""
    def __init__(self, at):
        self.src = self.to = self.prev = at
        self.t0 = self.t1 = 0
        self.log = [(0, *at)]

    def pos(self, t):
        k = 1 if self.t1 <= self.t0 else min(1, (t - self.t0) / (self.t1 - self.t0))
        return (self.src[0] + (self.to[0] - self.src[0]) * k, self.src[1] + (self.to[1] - self.src[1]) * k)


def play(graph, dist, food, power, seed, bugs=4, limit=9000):
    """Returns None when the muncher gets caught, so the caller can try another run."""
    rng = random.Random(seed)
    spawn = min(graph, key=lambda p: (p[0], abs(p[1] - 3)))
    pac = Walker(spawn)
    team = []
    for i in range(bugs):
        g = Walker(HOME[i])
        g.mode, g.wake, g.modes = "hunt", i * 60, [(0, "hunt")]
        team.append(g)
    left, eaten, kills, scared_till, t = set(food), [], [], -1, 0
    corners = [(COLS - 1, 0), (0, 0), (COLS - 1, ROWS - 1), (0, ROWS - 1)]

    def set_mode(g, mode):
        if g.mode != mode:
            g.mode = mode
            g.modes.append((t, mode))

    while left and t < limit:
        # --- bugs choose a turn when they reach a square
        for i, g in enumerate(team):
            if t < max(g.t1, g.wake):
                continue
            g.src, here = g.to, g.to
            if g.mode == "eyes" and here == HOME[i]:
                set_mode(g, "hunt")
            if g.mode == "scared" and t >= scared_till:
                set_mode(g, "hunt")
            ways = [q for q in graph[here] if q != g.prev] or graph[here]
            target = pac.to
            if g.mode == "eyes":
                target, ways = HOME[i], graph[here]
            elif g.mode == "scared":
                target = None
            elif t % 900 < 200:
                target = corners[i]
            elif i == 1:
                dx, dy = pac.to[0] - pac.src[0], pac.to[1] - pac.src[1]
                target = (min(COLS - 1, max(0, pac.to[0] + 4 * dx)), min(ROWS - 1, max(0, pac.to[1] + 3 * dy)))
            elif i == 2 and rng.random() < .35:
                target = rng.choice(list(graph))
            elif i == 3 and dist[here][pac.to] < 6:
                target = corners[3]
            if target is None:
                nxt = max(ways, key=lambda q: dist[q][pac.to] + rng.random() * 2)
            else:
                nxt = min(ways, key=lambda q: (dist[q][target], rng.random()))
            pace = {"hunt": BUG, "scared": SCARED, "eyes": EYES}[g.mode]
            g.prev, g.to, g.t0, g.t1 = here, nxt, t, t + pace
            if g.log[-1][0] < t:
                g.log.append((t, *here))
            g.log.append((t + pace, *nxt))

        # --- muncher reaches a square: eat, then pick the next one
        if t >= pac.t1:
            here = pac.src = pac.to
            if here in left:
                left.discard(here)
                eaten.append((t, here))
                if here in power:
                    scared_till = t + POWER
                    for g in team:
                        if g.mode == "hunt":
                            set_mode(g, "scared")
                if not left:
                    break
            hunters = [g for g in team if g.mode == "hunt" or (g.mode == "scared" and scared_till - t < 40)]
            prey = {g.to for g in team if g.mode == "scared" and dist[here][g.to] * PAC < (scared_till - t) * .5
                    and dist[here][g.to] < 9}

            def risk(p, depth):
                worst = 0
                for g in hunters:
                    lead = (dist[g.to][p] * BUG + max(0, g.t1 - t)) - depth * PAC
                    worst = max(worst, 4000 if lead <= PAC + 2 else 40 if lead < 3 * PAC else 0)
                return worst

            best, seen, heap = None, {}, [(0, 0, here, None)]
            while heap:
                cost, depth, p, first = heapq.heappop(heap)
                if p in seen:
                    continue
                seen[p] = first
                if first and (p in left or p in prey):
                    best = (cost, first)
                    break
                for q in graph[p]:
                    if q not in seen:
                        heapq.heappush(heap, (cost + 1 + risk(q, depth + 1), depth + 1, q, first or q))
            if best and best[0] < 4000:
                nxt = best[1]
            else:       # cornered: run for the square the bugs reach last
                def room(q):
                    return min((dist[g.to][q] * BUG + max(0, g.t1 - t) for g in hunters), default=99)
                nxt = max(graph[here], key=lambda q: (room(q) + max(room(z) for z in graph[q]), rng.random()))
            pac.to, pac.t0, pac.t1 = nxt, t, t + PAC
            pac.log.append((t + PAC, *nxt))

        # --- collisions, on the exact drawn positions
        px, py = pac.pos(t)
        for g in team:
            gx, gy = g.pos(t)
            if g.mode != "eyes" and abs(gx - px) + abs(gy - py) < .75:
                if g.mode == "scared":
                    set_mode(g, "eyes")
                    kills.append((t, gx, gy))
                else:
                    return None
        t += 1
    if left:
        return None
    return {"pac": pac.log, "team": [(g.log, g.modes) for g in team], "eaten": eaten, "kills": kills, "end": t}


def solve(food, power, seed):
    graph = maze()
    dist = distances(graph)
    for bugs in (4, 3, 2, 1):
        for i in range(60):
            run = play(graph, dist, food, power, seed * 1000 + i, bugs)
            if run:
                return graph, run
    raise RuntimeError("no winning run found")


def render(cells, seed=0):
    food = targets(cells)
    if not food:
        return quiet("MUNCHER", GOLD, cells, H)
    power = set(sorted(food, key=lambda p: (-food[p][0], p))[:max(1, min(8, len(food) // 5))])
    graph, run = solve(food, power, seed)
    end = run["end"] * TICK
    dur = end + 2.8
    mid = lambda p: (cell_xy(*p)[0] + 6, cell_xy(*p)[1] + 6)

    def track(log):
        fr = [(t * TICK, *mid((c, r))) for t, c, r in log if t <= run["end"]]
        later = [e for e in log if e[0] > run["end"]]
        if later:       # freeze mid-step at the moment the board is cleared
            (t0, a0, b0), (t1, a1, b1) = [e for e in log if e[0] <= run["end"]][-1], later[0]
            k = (run["end"] - t0) / (t1 - t0)
            fr.append((end + .0001, *mid((a0 + (a1 - a0) * k, b0 + (b1 - b0) * k))))
        return straighten(fr)

    body = months(cells)
    # walls: every shut edge between two days, plus the rim
    d = f"M{GX - 2} {GY - 2}h{COLS * PITCH}v{ROWS * PITCH}h-{COLS * PITCH}z"
    for c in range(COLS):
        for r in range(ROWS):
            if c + 1 < COLS and (c + 1, r) not in graph[c, r]:
                d += f"M{GX - 2 + (c + 1) * PITCH} {GY - 2 + r * PITCH}v{PITCH}"
            if r + 1 < ROWS and (c, r + 1) not in graph[c, r]:
                d += f"M{GX - 2 + c * PITCH} {GY - 2 + (r + 1) * PITCH}h{PITCH}"
    body += f'<path d="{d}" fill="none" stroke="#2c6f78" stroke-width="2" stroke-linecap="square"/>'
    # a crumb on every quiet day, gone once walked over
    passed = {}
    for t, c, r in run["pac"]:
        passed.setdefault((c, r), t * TICK)
    for p in graph:
        if p not in food:
            x, y = mid(p)
            a = anim("opacity", [(0, .55), (passed[p], 0)], dur, True) if 0 < passed.get(p, 0) <= end else ""
            if passed.get(p) != 0:
                body += f'<path fill="#93b8b2" opacity=".55" d="M{x - 1} {y - 1}h2v2h-2z">{a}</path>'
    when = {p: t * TICK for t, p in run["eaten"]}
    for p, (n, lvl, _) in food.items():
        x, y = mid(p)
        q = 5 if p in power else 3.5
        pulse = anim("fill", [(0, LEVEL[4]), (.3, INK), (.6, LEVEL[4])], .6) if p in power else ""
        body += (f'<path fill="{LEVEL[max(lvl, 2)]}" d="M{x - q} {y - q}h{2 * q}v{2 * q}h-{2 * q}z">{pulse}'
                 f'{anim("opacity", [(0, 1), (when[p], 0)], dur, True)}</path>')

    for i, (log, modes) in enumerate(run["team"]):
        spans = {"hunt": [], "scared": [], "eyes": []}
        for j, (t, m) in enumerate(modes):
            e = modes[j + 1][0] * TICK if j + 1 < len(modes) else dur
            spans[m].append((t * TICK, e))
        x, y = mid(HOME[i])
        body += f'<g transform="translate({x} {y})">{move(track(log), dur)}'
        skins = {"hunt": {"a": INK, "b": BUG_TINT[i], "w": "#fff", "k": "#04110f"},
                 "scared": {"a": INK, "b": "#3457d5", "w": "#3457d5", "k": INK},
                 "eyes": {"w": "#fff", "k": "#04110f"}}
        for m, skin in skins.items():
            if spans[m]:
                body += (f'<g opacity="{int(m == "hunt")}">{sprite(BUG_ART, skin, 1.2, -5.4, -5.4)}'
                         f'{shown(spans[m], dur)}</g>')
        body += "</g>"

    # muncher: a basketball with an appetite
    fr = track(run["pac"])
    turns = [(0, 0)]
    for (t0, x0, y0), (_, x1, y1) in zip(fr, fr[1:]):
        if (x0, y0) != (x1, y1):
            a = 0 if x1 > x0 else 180 if x1 < x0 else 90 if y1 > y0 else 270
            if a != turns[-1][1]:
                turns = turns[:-1] + [(t0, a)] if turns[-1][0] == t0 else turns + [(t0, a)]
    wide, shut = "M0 0L4.8-3.6A6 6 0 1 0 4.8 3.6Z", "M0 0L6-.3A6 6 0 1 0 6 .3Z"
    body += (f'<g transform="translate({fr[0][1]} {fr[0][2]})">{move(fr, dur)}<g>'
             f'{anim("transform", turns, dur, True, "animateTransform", chr(32) + "type=" + chr(34) + "rotate" + chr(34))}'
             f'<path fill="#f08a3c" d="{wide}">{anim("d", [(0, wide), (.13, shut), (.26, wide)], .26)}</path>'
             f'<path stroke="#7a3413" stroke-width="1.2" fill="none" d="M-6 0H-1M-3.5-4.6Q-1.5 0-3.5 4.6"/></g></g>')
    for p, (n, _, _) in food.items():
        x, y = mid(p)
        body += popup(n, x, y - 14, when[p], dur)
    body += hud(GOLD, [(when[p], food[p][0]) for p in food], sum(v[0] for v in food.values()), dur, end)
    return svg(H, "Muncher", "A maze chase: a basketball eats every commit while four bugs hunt it.", body)

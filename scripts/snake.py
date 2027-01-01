import random
from collections import deque

from art import (CELL, CORAL, COLS, GOLD, INK, LEVEL, PITCH, ROWS, W, anim, board, cell_xy, f, hud, key,
                 months, popup, svg, targets)

H, STEP, START_LEN, MAX_LEN = 200, .09, 4, 45


def near(c, r):
    return [(x, y) for x, y in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)) if 0 <= x < COLS and 0 <= y < ROWS]


def route(body, goals):
    frees = {p: len(body) - i for i, p in enumerate(body)}   # body[0] is the head
    seen, queue = {body[0]: None}, deque([(body[0], 0)])
    while queue:
        p, d = queue.popleft()
        if p in goals and d:
            path = []
            while seen[p] is not None:
                path.append(p)
                p = seen[p]
            return path[::-1]
        for q in near(*p):
            if q not in seen and frees.get(q, 0) <= d:
                seen[q] = p
                queue.append((q, d + 1))
    return None


def play(food, seed=0):
    rng = random.Random(seed)
    body = [(-1 - i, 3) for i in range(START_LEN)]
    trail, bites, left, owed = body[::-1], [], set(food), 0

    def advance(body, owed, p):
        grown = owed > 0
        return [p] + (body if grown else body[:-1]), owed - grown

    while left and len(trail) < 6000:
        path = [(0, 3)] if body[0][0] < 0 else route(body, left)
        if path and body[0][0] >= 0:                          # is the tail still reachable afterwards?
            b, o = body, owed
            for p in path:
                b, o = advance(b, o, p)
            if route(b, {b[-1]}) is None:
                path = None
        if path is None:                                      # stall safely by chasing the tail
            tail = route(body, {body[-1]})
            path = tail[:1] if tail else None
            if path is None or rng.random() < .1:
                safe = [q for q in near(*body[0]) if q not in body[:-1]]
                good = [q for q in safe if route(advance(body, owed, q)[0], {advance(body, owed, q)[0][-1]})]
                if not (good or safe):
                    return None
                path = [rng.choice(good or safe)]
        for p in path:
            body, owed = advance(body, owed, p)
            trail.append(p)
            if p in left:
                left.discard(p)
                bites.append((len(trail) - 1, p))
                if len(body) + owed < MAX_LEN:
                    owed += 1
    return (trail, bites) if not left else None


def render(cells, seed=0):
    food = targets(cells)
    trail, bites = next(g for g in (play(food, seed + i) for i in range(50)) if g)
    lead = START_LEN - 1
    end = (len(trail) - START_LEN) * STEP
    dur = end + 2.8
    when = {p: (i - lead) * STEP for i, p in bites}

    body = months(cells) + board(cells)
    for (c, r), (n, lvl, _) in food.items():
        x, y = cell_xy(c, r)
        t = when[c, r]
        body += (f'<path fill="{LEVEL[lvl]}" d="M{x} {y}h{CELL}v{CELL}h-{CELL}z">'
                 + anim("opacity", [(0, 1), (t, 0)], dur, True) + "</path>")

    pts = [(x + CELL / 2, y + CELL / 2) for x, y in (cell_xy(*p) for p in trail)]
    path = f"M{f(pts[0][0])} {f(pts[0][1])}"
    for a, b, c in zip(pts, pts[1:], pts[2:] + [None]):
        if c is None or (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            path += f"L{f(b[0])} {f(b[1])}"
    # one path for the whole route, dashed so only the snake-sized bit near the head shows
    total = (len(trail) - 1) * PITCH

    last, length = len(trail) - 1, lead
    frames = {lead: length}
    for i, _ in bites:
        if length + 1 < MAX_LEN and i < last:
            frames[i] = length
            length += 1
            frames[i + 1] = length
    frames[last] = length
    gap = total + 100
    dash = anim("stroke-dasharray", [((i - lead) * STEP, f"{ln * PITCH} {gap}") for i, ln in frames.items()], dur)
    off = anim("stroke-dashoffset", [((i - lead) * STEP, (ln - i) * PITCH) for i, ln in frames.items()], dur)
    first = f'stroke-dasharray="{lead * PITCH} {gap}" stroke-dashoffset="0"'
    body += f'<clipPath id="k"><path d="M4 {cell_xy(0, 0)[1] - 6}h{W - 8}v{ROWS * PITCH + 9}h-{W - 8}z"/></clipPath><g clip-path="url(#k)">'
    for width, colour in ((11, "#9e352e"), (7, CORAL)):
        body += f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round" {first}>{dash}{off}</path>'
    body += (f'<g><path fill="{CORAL}" d="M-6-7h11v2h2v10h-2v2h-11z"/><path fill="{INK}" d="M0-6h4v4h-4zM0 2h4v4h-4z"/>'
             f'<path fill="#04110f" d="M2-5h2v2h-2zM2 3h2v2h-2z"/><path fill="{GOLD}" d="M7-1h4v2h-4z"/>'
             f'<animateMotion dur="{f(dur)}s" repeatCount="indefinite" rotate="auto" calcMode="linear" '
             f'keyPoints="{lead * PITCH / total:.5f};1;1" keyTimes="0;{key(end, dur)};1" path="{path}"/></g></g>')
    for (c, r), (n, _, _) in food.items():
        x, y = cell_xy(c, r)
        body += popup(n, x + 6, y - 8, when[c, r], dur)
    body += hud(CORAL, [(when[p], food[p][0]) for p in food], dur, end)
    return svg(H, body)

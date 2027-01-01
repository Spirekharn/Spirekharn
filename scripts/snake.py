"""Snake: eats every commit square, grows per bite, never hits itself or a wall."""
import random
from collections import deque

from art import (CELL, CORAL, COLS, GOLD, INK, LEVEL, PITCH, ROWS, W, anim, board, cell_xy, f, hud, key,
                 months, popup, quiet, svg, targets)

H, STEP, START_LEN, MAX_LEN = 200, .09, 4, 45


def near(c, r):
    return [(c + a, r + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c + a < COLS and 0 <= r + b < ROWS]


def route(body, goals):
    """Shortest path from the head, allowing for the tail moving out of the way."""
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
            if q not in seen and frees.get(q, 0) <= d + 1 - 1:
                seen[q] = p
                queue.append((q, d + 1))
    return None


def play(food, seed=0):
    """Returns (trail, bites); trail includes the lead-in squares left of the board."""
    rng = random.Random(seed)
    body = [(-1 - i, 3) for i in range(START_LEN)]
    trail, bites, left, owed = body[::-1], [], set(food), 0

    def advance(body, owed, p):
        grown = owed > 0
        return [p] + (body if grown else body[:-1]), owed - grown

    def first_step(body):
        return [(0, 3)] if body[0][0] < 0 else None

    while left and len(trail) < 6000:
        path = first_step(body) or route(body, left)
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
    if not food:
        return quiet("SNAKE", CORAL, cells, H)
    trail, bites = next(g for g in (play(food, seed + i) for i in range(50)) if g)
    lead = START_LEN - 1
    end = (len(trail) - 1 - lead) * STEP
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
    total = (len(trail) - 1) * PITCH

    # One long line; only a moving window of it (the snake) is ever painted.
    frames, length = [(0, lead, START_LEN - 1)], START_LEN - 1
    for i, _ in bites:
        if length + 1 < MAX_LEN and i < len(trail) - 1:
            frames += [(i, i, length), (i + 1, i + 1, length + 1)]
            length += 1
    frames.append((len(trail) - 1, len(trail) - 1, length))
    frames[0] = (lead, lead, START_LEN - 1)
    clean = [fr for i, fr in enumerate(frames) if i == 0 or fr[0] > frames[i - 1][0]]
    gap = total + 100
    dash = anim("stroke-dasharray", [((i - lead) * STEP, f"{ln * PITCH} {gap}") for i, _, ln in clean], dur)
    off = anim("stroke-dashoffset", [((i - lead) * STEP, (ln - s) * PITCH) for i, s, ln in clean], dur)
    first = f'stroke-dasharray="{(START_LEN - 1) * PITCH} {gap}" stroke-dashoffset="0"'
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
    total_n = sum(v[0] for v in food.values())
    body += hud(CORAL, [(when[p], food[p][0]) for p in food], total_n, dur, end)
    return svg(H, "Contribution snake", "A snake eats every commit from the last year and grows with each one.", body)

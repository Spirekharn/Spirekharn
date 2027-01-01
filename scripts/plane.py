"""Sky ace: a plane lines up under each commit and shoots it down.

A commit takes as many hits as its contribution level (1-4).
"""
import random

from art import (BG, CELL, COLS, CORAL, GOLD, GX, GY, INK, LEVEL, PITCH, PINK, ROWS, SKY, W, anim, cell_xy, f,
                 hud, months, move, popup, quiet, shown, sprite, svg, targets)

H, PLANE_Y, FLY_V, BULLET_V, GAP = 330, 290, 330, 560, .11
NOSE = PLANE_Y - 18
PLANE = [".......c.......", "......ccc......", "......cwc......", "......cwc......", "......ccc......",
         "..g..ccccc..g..", "..c..ccccc..c..", "..ccccccccccc..", ".ccccccccccccc.", "cccddcccccddccc",
         "cdd..ccccc..ddc", ".....dcccd.....", "....ccdddcc....", "....cd...dc...."]


def play(food, seed=0):
    """Shots are exact: (fired, lands, square, kills). Each bullet meets the lowest live square."""
    rng = random.Random(seed)
    hp = {p: max(1, v[1]) for p, v in food.items()}
    col_x = lambda c: GX + c * PITCH + CELL / 2
    t, x, track, shots = .5, W / 2, [(0, W / 2), (.5, W / 2)], []
    left = {c for c, _ in hp}
    while left:
        c = min(left, key=lambda q: abs(col_x(q) - x) * rng.uniform(.6, 1.6))
        left.discard(c)
        t += abs(col_x(c) - x) / FLY_V + .05
        x = col_x(c)
        track.append((t, x))
        for r in sorted((r for q, r in hp if q == c), reverse=True):
            for k in range(hp[c, r]):
                lands = t + (NOSE - (GY + r * PITCH + CELL)) / BULLET_V
                shots.append((t, lands, (c, r), k == hp[c, r] - 1))
                t += GAP
        track.append((t, x))
    end = max(s[1] for s in shots)
    return {"track": track, "shots": shots, "end": end}


def render(cells, seed=0):
    food = targets(cells)
    if not food:
        return quiet("SKY ACE", PINK, cells, H)
    run = play(food, seed)
    end = run["end"]
    dur = end + 2.8
    rng = random.Random(4)
    body = f'<clipPath id="s"><path d="M6 52h{W - 12}v{H - 62}h-{W - 12}z"/></clipPath><g clip-path="url(#s)"><path fill="{BG}" d="M6 52h{W - 12}v{H - 62}h-{W - 12}z"/>'
    for size, secs, count, op in ((1.5, 16, 50, .35), (2.5, 8, 26, .6)):      # two star layers, drifting down
        d = "".join(f"M{x} {y + k}h{size}v{size}h-{size}z" for x, y in
                    [(rng.randint(8, W - 10), rng.randint(0, 279)) for _ in range(count)] for k in (-230, 50))
        body += f'<path fill="{INK}" opacity="{op}" d="{d}">{move([(0, 0, 0), (secs, 0, 280)], secs)}</path>'
    body += "</g>" + months(cells)
    d = "".join(f"M{x + 5} {y + 5}h2v2h-2z" for p in cells for x, y in [cell_xy(*p)])
    body += f'<path fill="#2c6f78" d="{d}"/>'
    when = {}
    for p, (n, lvl, _) in food.items():
        x, y = cell_xy(*p)
        mine = [s for s in run["shots"] if s[2] == p]
        when[p] = mine[-1][1]
        hue, k = [(0, LEVEL[max(1, lvl)])], max(1, lvl)
        for s in mine[:-1]:
            k -= 1
            hue += [(s[1], "#ffffff"), (s[1] + .05, LEVEL[k])]
        body += (f'<path fill="{LEVEL[max(1, lvl)]}" d="M{x} {y}h{CELL}v{CELL}h-{CELL}z">'
                 f'{anim("fill", hue, dur, True) if len(hue) > 1 else ""}'
                 f'{anim("opacity", [(0, 1), (when[p], 0)], dur, True)}</path>')
        a, b = when[p], min(dur, when[p] + .45)
        bits = ""
        for dx, dy in ((-15, -9), (15, -9), (-11, 13), (11, 13), (0, -17), (0, 17)):
            bits += f'<path fill="{GOLD if dx else CORAL}" d="M-2-2h4v4h-4z">{move([(a, 0, 0), (b, dx, dy)], dur)}</path>'
        body += f'<g opacity="0"><g transform="translate({x + 6} {y + 6})">{bits}</g>{shown([(a, b)], dur)}</g>'
    at = {}
    for fired, lands, p, _ in run["shots"]:
        x, y = cell_xy(*p)
        body += (f'<path fill="{GOLD}" opacity="0" d="M{x + 5} 0h3v9h-3z">'
                 f'{move([(fired, 0, NOSE), (lands, 0, y + CELL)], dur)}{shown([(fired, lands)], dur)}</path>')
    track = [(t, x, PLANE_Y) for t, x in run["track"]]
    body += (f'<g transform="translate({W // 2} {PLANE_Y})">{move(track, dur)}'
             f'<path fill="{CORAL}" d="M-4 11h3v8h-3zM1 11h3v8h-3z">{anim("opacity", [(0, 1), (.08, .3), (.16, 1)], .16)}</path>'
             f'{sprite(PLANE, {"c": INK, "w": SKY, "g": GOLD, "d": PINK}, 2.2, -16.5, -18)}</g>')
    for p, (n, _, _) in food.items():
        x, y = cell_xy(*p)
        body += popup(n, x + 6, y - 8, when[p], dur)
    body += hud(PINK, [(when[p], food[p][0]) for p in food], sum(v[0] for v in food.values()), dur, end)
    return svg(H, "Sky ace", "A plane shoots down every commit from the last year.", body)

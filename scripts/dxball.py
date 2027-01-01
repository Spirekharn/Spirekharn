"""DX ball: paddle, bricks and falling power-ups, simulated at 120 steps a second.

Bricks are commit squares; busier days take two hits. Capsules: W wide paddle,
M two extra balls, F fireball that burns straight through bricks.
"""
import math
import random

from art import (BG, CELL, CORAL, GOLD, GX, INK, LEVEL, PINK, SKY, W, anim, board, cell_xy, f, hud,
                 months, move, pix, popup, quiet, shown, straighten, svg, targets)

H, DT, SPEED, R = 340, 1 / 120, 430, 4
LEFT, RIGHT, TOP, PADDLE_Y, FLOOR = 14, W - 14, 54, 306, 330
BRICKS_END = 74 + 7 * 15 + R
PADDLE_V, WIDE_T, FIRE_T, FALL_V = 820, 9, 3.5, 120


class Ball:
    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy

    def copy(self):
        return Ball(self.x, self.y, self.vx, self.vy)


def near_bricks(b, bricks):
    c0, r0 = int((b.x - GX) // 15), int((b.y - 74) // 15)
    for c in (c0 - 1, c0, c0 + 1):
        for r in (r0 - 1, r0, r0 + 1):
            if (c, r) in bricks:
                yield c, r


def step(b, bricks, fire=False):
    """Advance one tick. Returns (bounced, brick hit or None)."""
    b.x += b.vx * DT
    b.y += b.vy * DT
    turned = False
    if (b.x < LEFT + R and b.vx < 0) or (b.x > RIGHT - R and b.vx > 0):
        b.vx, turned = -b.vx, True
    if b.y < TOP + R and b.vy < 0:
        b.vy, turned = -b.vy, True
    if b.y > BRICKS_END:
        return turned, None
    for p in near_bricks(b, bricks):
        x, y = cell_xy(*p)
        dx = b.x - max(x, min(b.x, x + CELL))
        dy = b.y - max(y, min(b.y, y + CELL))
        if dx * dx + dy * dy < R * R:
            if not fire:
                ox = R + CELL / 2 - abs(b.x - x - CELL / 2)
                oy = R + CELL / 2 - abs(b.y - y - CELL / 2)
                if ox < oy:
                    b.vx = math.copysign(b.vx, b.x - x - CELL / 2)
                else:
                    b.vy = math.copysign(b.vy, b.y - y - CELL / 2)
            return True, p
    return turned, None


def flight(ball, bricks, fire=0, limit=900):
    """Look ahead to the next paddle contact: (seconds, x, first-hit time, hits)."""
    b, left, first, hits = ball.copy(), dict(bricks), None, 0
    for i in range(limit):
        _, p = step(b, left, i * DT < fire)
        if p:
            hits += 1
            first = first if first is not None else i * DT
            left[p] -= 1
            if left[p] <= 0:
                del left[p]
        if b.vy > 0 and b.y >= PADDLE_Y - R:
            return i * DT, b.x, first, hits
    return limit * DT, b.x, first, hits


def launch(offset, half):
    a = math.radians(62) * max(-1, min(1, offset / half))
    return SPEED * math.sin(a), -SPEED * math.cos(a)


def aim(x, bricks, half, rng, fire):
    """Paddle offset whose rebound clears most, soonest."""
    n, best = (24 if len(bricks) > 6 else 60), None
    for i in range(-n, n + 1):
        off = half * .94 * i / n
        if not LEFT + half <= x - off <= RIGHT - half:
            continue
        _, _, first, hits = flight(Ball(x, PADDLE_Y - R, *launch(off, half)), bricks, fire)
        score = (hits * 2 - first if hits else -5) + rng.random() * .4
        if best is None or score > best[0]:
            best = (score, off)
    return best[1] if best else 0


def play(food, seed, limit=150):
    rng = random.Random(seed)
    bricks = {p: 2 if v[1] >= 3 else 1 for p, v in food.items()}
    px, t = W / 2, 0.0
    first = Ball(px, PADDLE_Y - R, 0, 0)
    first.vx, first.vy = launch(aim(px, bricks, 34, rng, 0), 34)
    first.log, first.born = [(0, first.x, first.y)], 0
    balls, every = [first], [first]
    caps, hits, pad = [], [], [(0, px)]
    wide, fires, lost = [], [], 0
    order = list(bricks)
    rng.shuffle(order)
    gifts = dict(zip(order[:max(3, min(9, len(order) // 4))], "MWFMWFMWF"))
    plan, stale = {}, True
    while bricks and t < limit:
        t += DT
        half = 48 if wide and t < wide[-1][1] else 34
        fire = max(0, fires[-1][1] - t) if fires else 0
        for b in list(balls):
            turned, p = step(b, bricks, fire > 0)
            if p:
                bricks[p] -= 1
                stale = True
                hits.append((t, p, bricks[p] <= 0))
                if bricks[p] <= 0:
                    del bricks[p]
                    if p in gifts:
                        x, y = cell_xy(*p)
                        caps.append({"kind": gifts[p], "x": x + 6, "y": y + 6, "t0": t, "t1": None, "got": False})
            if b.vy > 0 and PADDLE_Y - R <= b.y < PADDLE_Y + 6 and abs(b.x - px) <= half + R:
                b.y = PADDLE_Y - R
                b.vx, b.vy = launch(b.x - px, half)
                turned = stale = True
            if turned:
                b.log.append((t, b.x, b.y))
            if b.y > FLOOR:
                b.log.append((t, b.x, b.y))
                b.died = t
                balls.remove(b)
                stale = True
        if not balls:
            return None
        for cap in caps:
            if cap["t1"] is None:
                cap["y"] += FALL_V * DT
                if PADDLE_Y - 5 <= cap["y"] <= PADDLE_Y + 8 and abs(cap["x"] - px) < half + 8:
                    cap["t1"], cap["got"], stale = t, True, True
                    if cap["kind"] == "W":
                        wide.append((t, t + WIDE_T))
                    elif cap["kind"] == "F":
                        fires.append((t, t + FIRE_T))
                    elif len(balls) < 4:
                        for turn in (-.35, .35):
                            a = math.atan2(balls[0].vy, balls[0].vx) + turn
                            if abs(math.sin(a)) < .3:
                                a = -math.pi / 2 + turn
                            n = Ball(balls[0].x, balls[0].y, SPEED * math.cos(a), SPEED * math.sin(a))
                            n.log, n.born = [(t, n.x, n.y)], t
                            balls.append(n)
                            every.append(n)
                elif cap["y"] > FLOOR:
                    cap["t1"] = t
        # --- paddle: meet the soonest ball it can reach, grab capsules in spare time
        if stale:
            plan, stale = [], False
            for b in balls:
                eta, x, _, _ = flight(b, bricks, fire)
                plan.append([t + eta, x, None])
            plan.sort(key=lambda q: q[0])
        goal = W / 2
        for q in plan:
            if q[0] >= t and abs(q[1] - px) - half * .9 <= PADDLE_V * (q[0] - t):
                if q[2] is None and bricks and q[0] - t < .22:      # pick the rebound once the ball is close
                    q[2] = aim(q[1], bricks, half, rng, max(0, fire - (q[0] - t)))
                goal = q[1] - (q[2] or 0)
                spare = q[0] - t
                for cap in caps:
                    if cap["t1"] is None:
                        drop = (PADDLE_Y - cap["y"]) / FALL_V
                        if 0 <= drop < spare and abs(cap["x"] - px) < PADDLE_V * spare * .9 \
                                and drop + abs(cap["x"] - goal) / PADDLE_V + .06 < spare:
                            goal = cap["x"]
                            break
                break
        goal = max(LEFT + half, min(RIGHT - half, goal))
        px += max(-PADDLE_V * DT, min(PADDLE_V * DT, goal - px))
        pad.append((t, px))
    if bricks:
        return None
    for b in balls:
        b.log.append((t, b.x, b.y))
    for b in every:
        b.died = getattr(b, "died", None)
    for cap in caps:
        cap["t1"] = cap["t1"] or t
    return {"balls": every, "caps": caps, "hits": hits, "pad": pad, "end": t,
            "wide": wide, "fires": fires}


def thin(track, tol=.6):
    """Ramer-Douglas-Peucker in time/position."""
    keep, stack = {0, len(track) - 1}, [(0, len(track) - 1)]
    while stack:
        a, b = stack.pop()
        (ta, xa), (tb, xb) = track[a], track[b]
        worst, at = tol, None
        for i in range(a + 1, b):
            e = abs(track[i][1] - xa - (xb - xa) * (track[i][0] - ta) / (tb - ta))
            if e > worst:
                worst, at = e, i
        if at:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [track[i] for i in sorted(keep)]


def merge(spans, end):
    out = []
    for a, b in spans:
        b = min(b, end)
        if out and a <= out[-1][1]:
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return out


def solve(food, seed):
    for i in range(40):
        run = play(food, seed * 1000 + i)
        if run:
            return run
    raise RuntimeError("no winning run found")


def render(cells, seed=0):
    food = targets(cells)
    if not food:
        return quiet("DX BALL", SKY, cells, H)
    run = solve(food, seed)
    end = run["end"]
    dur = end + 2.8
    body = months(cells) + f'<path fill="{BG}" opacity=".45" d="M{LEFT} {PADDLE_Y + 14}h{RIGHT - LEFT}v8h-{RIGHT - LEFT}z"/>' + board(cells)
    when = {}
    for p, (n, lvl, _) in food.items():
        x, y = cell_xy(*p)
        own = [(t, dead) for t, q, dead in run["hits"] if q == p]
        when[p] = own[-1][0]
        tough = anim("fill", [(0, LEVEL[lvl]), (own[0][0], INK), (own[0][0] + .08, LEVEL[2])], dur, True) if len(own) > 1 else ""
        body += (f'<path fill="{LEVEL[lvl]}" d="M{x} {y}h{CELL}v{CELL}h-{CELL}z">{tough}'
                 f'{anim("opacity", [(0, 1), (when[p], 0)], dur, True)}</path>')
    for cap in run["caps"]:
        tint = {"W": SKY, "M": PINK, "F": CORAL}[cap["kind"]]
        y0 = cap["y"] - FALL_V * (cap["t1"] - cap["t0"])
        body += (f'<g opacity="0"><g><path fill="{tint}" d="M-8-5h16v2h2v6h-2v2h-16v-2h-2v-6h2z"/>'
                 f'{pix(cap["kind"], 0, -3.5, 1, BG, "middle")}'
                 f'{move([(cap["t0"], cap["x"], y0), (cap["t1"], cap["x"], cap["y"])], dur)}</g>'
                 f'{shown([(cap["t0"], cap["t1"])], dur)}</g>')
    spans, fires = merge(run["wide"], dur), merge(run["fires"], dur)
    pad = [(t, x, PADDLE_Y) for t, x in thin(run["pad"])]
    body += f'<g transform="translate({f(float(pad[0][1]))} {PADDLE_Y})">{move(pad, dur)}'
    for half, on in ((34, False), (48, True)):
        if on and not spans:
            continue
        gate = ""
        if spans:
            off = [(a, b) for a, b in zip([0] + [s[1] for s in spans], [s[0] for s in spans] + [dur]) if b > a]
            gate = shown(spans if on else off, dur)
        body += (f'<g opacity="{int(not on)}"><path fill="{SKY}" d="M{-half + 4} 0h{2 * half - 8}v2h4v6h-4v2h-{2 * half - 8}v-2h-4v-6h4z"/>'
                 f'<path fill="{INK}" d="M{-half + 12} 2h{2 * half - 24}v2h-{2 * half - 24}z"/>{gate}</g>')
    body += "</g>"
    heat = anim("fill", [x for a, b in fires for x in ((a, CORAL), (b, INK))], dur, True) if fires else ""
    if fires:
        heat = heat.replace(f'values="{CORAL}', f'values="{INK}', 1)
    for b in run["balls"]:
        x0, y0 = b.log[0][1:]
        gate = shown([(b.born, b.died or dur)], dur) if b.born or b.died else ""
        body += (f'<g opacity="{int(not b.born)}"><g transform="translate({f(float(x0))} {f(float(y0))})">'
                 f'<path fill="{INK}" d="M-2-4h4v1h1v1h1v4h-1v1h-1v1h-4v-1h-1v-1h-1v-4h1v-1h1z">{heat}</path>'
                 f'{move(straighten(b.log), dur)}</g>{gate}</g>')
    for p, (n, _, _) in food.items():
        x, y = cell_xy(*p)
        body += popup(n, x + 6, y - 8, when[p], dur)
    body += hud(SKY, [(when[p], food[p][0]) for p in food], sum(v[0] for v in food.values()), dur, end)
    return svg(H, "DX ball", "A paddle and ball break every commit brick, with falling power-ups.", body)

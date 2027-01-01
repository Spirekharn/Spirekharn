"""Shared drawing kit: palette, home-made pixel font, frames, SMIL helpers."""
from datetime import date
from xml.sax.saxutils import escape

W = 840
BG, PANEL, EDGE, EMPTY = "#06181b", "#0a2226", "#1d4a50", "#113037"
INK, MUTED = "#fdf3d8", "#93b8b2"
CORAL, GOLD, SKY, PINK = "#ff6b5e", "#ffc93c", "#58c4f6", "#ff8fd0"
LEVEL = [EMPTY, "#1c6b57", "#22966a", "#41d07f", "#baf26d"]
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

PITCH, CELL, COLS, ROWS, GX, GY = 15, 12, 53, 7, 24, 74

_F = """
A 01110 10001 10001 11111 10001 10001 10001|B 11110 10001 10001 11110 10001 10001 11110
C 01111 10000 10000 10000 10000 10000 01111|D 11110 10001 10001 10001 10001 10001 11110
E 11111 10000 10000 11110 10000 10000 11111|F 11111 10000 10000 11110 10000 10000 10000
G 01111 10000 10000 10011 10001 10001 01111|H 10001 10001 10001 11111 10001 10001 10001
I 111 010 010 010 010 010 111|J 00111 00010 00010 00010 00010 10010 01100
K 10001 10010 10100 11000 10100 10010 10001|L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 10101 10101 10001 10001 10001|N 10001 11001 10101 10011 10001 10001 10001
O 01110 10001 10001 10001 10001 10001 01110|P 11110 10001 10001 11110 10000 10000 10000
Q 01110 10001 10001 10001 10101 10010 01101|R 11110 10001 10001 11110 10100 10010 10001
S 01111 10000 10000 01110 00001 00001 11110|T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 10001 01110|V 10001 10001 10001 10001 10001 01010 00100
W 10001 10001 10001 10101 10101 11011 10001|X 10001 10001 01010 00100 01010 10001 10001
Y 10001 10001 01010 00100 00100 00100 00100|Z 11111 00001 00010 00100 01000 10000 11111
0 01110 10001 10011 10101 11001 10001 01110|1 010 110 010 010 010 010 111
2 01110 10001 00001 00110 01000 10000 11111|3 11110 00001 00001 01110 00001 00001 11110
4 00010 00110 01010 10010 11111 00010 00010|5 11111 10000 11110 00001 00001 10001 01110
6 01110 10000 10000 11110 10001 10001 01110|7 11111 00001 00010 00100 01000 01000 01000
8 01110 10001 10001 01110 10001 10001 01110|9 01110 10001 10001 01111 00001 00001 01110
. 0 0 0 0 0 0 1|, 00 00 00 00 00 01 10|: 0 0 1 0 1 0 0|! 1 1 1 1 1 0 1|' 1 1 0 0 0 0 0
/ 00001 00010 00010 00100 01000 01000 10000|- 000 000 000 111 000 000 000|+ 000 000 010 111 010 000 000
# 01010 01010 11111 01010 11111 01010 01010
"""
FONT = {g.split()[0]: g.split()[1:] for line in _F.strip().splitlines() for g in line.split("|")}


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def bitmap(rows, x, y, s, on="1"):
    """Path data for one colour of a sprite, merging horizontal runs."""
    d = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] in on:
                e = c
                while e < len(row) and row[e] in on:
                    e += 1
                w = (e - c) * s
                d.append(f"M{f(x + c * s)} {f(y + r * s)}h{f(w)}v{f(s)}h-{f(w)}z")
                c = e
            else:
                c += 1
    return "".join(d)


def pix_width(text, s):
    return sum(3 * s if ch == " " else (len(FONT[ch][0]) + 1) * s for ch in text.upper()) - s


def pix(text, x, y, s, fill=INK, anchor="start", extra=""):
    text = text.upper()
    if anchor != "start":
        x -= pix_width(text, s) / (2 if anchor == "middle" else 1)
    d = ""
    for ch in text:
        if ch == " ":
            x += 3 * s
            continue
        d += bitmap(FONT[ch], x, y, s)
        x += (len(FONT[ch][0]) + 1) * s
    return f'<path fill="{fill}" d="{d}"{extra}/>'


def mono(text, x, y, size=12, fill=MUTED, anchor="start", weight=400, inner=""):
    return (f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f' font-weight="{weight}">{escape(text)}{inner}</text>')


def sprite(rows, colours, s, x=0, y=0):
    return "".join(f'<path fill="{c}" d="{bitmap(rows, x, y, s, k)}"/>' for k, c in colours.items())


def notched(x, y, w, h, n=4):
    """Rectangle with stepped, pixel-art corners."""
    return (f"M{x + 2 * n} {y}h{w - 4 * n}v{n}h{n}v{n}h{n}v{h - 4 * n}h-{n}v{n}h-{n}v{n}"
            f"h-{w - 4 * n}v-{n}h-{n}v-{n}h-{n}v-{h - 4 * n}h{n}v-{n}h{n}z")


def svg(h, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" '
            f'role="img" aria-labelledby="t d" font-family="{MONO}"><title id="t">{escape(title)}</title>'
            f'<desc id="d">{escape(desc)}</desc><path fill="{EDGE}" d="{notched(0, 0, W, h)}"/>'
            f'<path fill="{PANEL}" d="{notched(3, 3, W - 6, h - 6)}"/>{body}</svg>\n')


# ------------------------------------------------------------------- SMIL
def key(t, dur):
    return f"{min(1, max(0, t / dur)):.5f}".rstrip("0").rstrip(".") or "0"


def anim(attr, frames, dur, discrete=False, tag="animate", extra=""):
    """frames: [(seconds, value)], looped forever over dur seconds."""
    frames = list(frames)
    if frames[0][0] > 0:
        frames.insert(0, (0, frames[0][1]))
    if not discrete and frames[-1][0] < dur:
        frames.append((dur, frames[-1][1]))
    mode = ' calcMode="discrete"' if discrete else ""
    return (f'<{tag} attributeName="{attr}"{extra} dur="{f(float(dur))}s" repeatCount="indefinite"{mode} '
            f'keyTimes="{";".join(key(t, dur) for t, _ in frames)}" '
            f'values="{";".join(f(v) for _, v in frames)}"/>')


def move(frames, dur):
    return anim("transform", [(t, f"{f(float(x))} {f(float(y))}") for t, x, y in frames], dur,
                tag="animateTransform", extra=' type="translate"')


def shown(windows, dur):
    """Visible only inside the given [start, end) windows."""
    fr = [(0, 0)]
    for a, b in windows:
        if a <= fr[-1][0]:
            fr[-1] = (fr[-1][0], 1)
        else:
            fr.append((a, 1))
        if b < dur:
            fr.append((b, 0))
    return anim("opacity", fr, dur, True)


def straighten(frames):
    """Drop keyframes that sit on a constant-velocity line between neighbours."""
    out = []
    for p in frames:
        while len(out) > 1:
            (t0, x0, y0), (t1, x1, y1), (t2, x2, y2) = out[-2], out[-1], p
            k = (t1 - t0) / (t2 - t0) if t2 > t0 else 0
            if abs(x0 + (x2 - x0) * k - x1) < .05 and abs(y0 + (y2 - y0) * k - y1) < .05:
                out.pop()
            else:
                break
        out.append(p)
    return out


# --------------------------------------------------------- game furniture
def cell_xy(c, r):
    return GX + c * PITCH, GY + r * PITCH


def months(cells):
    out, last, last_col = "", None, -9
    for c in range(COLS):
        d = next((cells[c, r][2] for r in range(ROWS) if (c, r) in cells), None)
        if d and (d.year, d.month) != last:
            last = (d.year, d.month)
            if c - last_col >= 3 and c < COLS - 1:
                out += mono(d.strftime("%b"), GX + c * PITCH, GY - 9, 11)
                last_col = c
    return out


def board(cells):
    """Empty calendar squares behind every game."""
    d = "".join(f"M{x} {y}h{CELL}v{CELL}h-{CELL}z" for c, r in sorted(cells) for x, y in [cell_xy(c, r)])
    return f'<path fill="{EMPTY}" d="{d}"/>'


def hud(tint, events, total, dur, clear_at):
    """Live commit counter and the stage-clear flash. events: [(t, commits)]"""
    out = ""
    score, marks = 0, [(0, 0)]
    for t, n in sorted(events):
        score += n
        marks.append((t, score))
    for i, (t, v) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else dur
        if end > t:
            out += (f'<g opacity="{int(i == 0)}">{pix(f"{v}/{total}", 24, 20, 3, tint)}{mono("commits", 34 + pix_width(f"{v}/{total}", 3), 40, 13)}'
                    f'{shown([(t, end)], dur) if len(marks) > 1 else ""}</g>')
    if clear_at is not None:
        out += (f'<g opacity="0">{pix("STAGE CLEAR", W / 2, 20, 3, GOLD, "middle")}'
                f'{shown([(clear_at + k * .5, clear_at + k * .5 + .35) for k in range(5)], dur)}</g>')
    return out


def popup(n, x, y, t, dur):
    """+n floating off a square that was just cleared."""
    return (f'<g opacity="0"><g>{pix(f"+{n}", x, y, 1.5, INK, "middle")}'
            f'{move([(t, 0, 0), (min(t + .7, dur), 0, -12)], dur)}</g>'
            f'{shown([(t, min(t + .7, dur))], dur)}</g>')


def targets(cells):
    return {k: v for k, v in cells.items() if v[0] > 0}


def quiet(name, tint, cells, h):
    """Used when the year has no contributions at all: nothing to play with yet."""
    return svg(h, name, "No contributions in the last year yet.",
               months(cells) + board(cells) + hud(tint, [], 0, 1, None)
               + mono("waiting for the first commit", W / 2, h - 24, 13, anchor="middle"))


def nice(d: date, year=True):
    return f"{d.day} {d.strftime('%b %Y' if year else '%b')}"

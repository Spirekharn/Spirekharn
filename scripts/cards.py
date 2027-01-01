"""The still cards: header, scoreboard and inventory."""
from art import (BG, CORAL, EDGE, EMPTY, GOLD, INK, LEVEL, MUTED, SKY, W, anim, mono, move, nice, notched,
                 pix, pix_width, shown, sprite, svg)

# h hood, H hood shade, f face shadow, e eyes, j jersey trim, p trousers, s shoes, a hands
HERO = {
    "stand": ["....hhhhhh....", "...hhhhhhhh...", "..hhhhhhhhhh..", "..hhffffffhh..", "..hffffffffh..",
              "..hffeffeffh..", "..hffeffeffh..", "..hHffffffHh..", "...HHHHHHHH...", "..hhhjjjjhhh..",
              ".hhhhjhhjhhhh.", ".hhhhjjjjhhhh.", ".hh.hhhhhh.hh.", ".hh.hhhhhh.hh.", ".aa.HHHHHH.aa.",
              "....pppppp....", "....pp..pp....", "....pp..pp....", "...sss..sss..."],
    "shoot": ["....hhhhhh.aa.", "...hhhhhhhhhh.", "..hhhhhhhhhhh.", "..hhffffffhhh.", "..hffffffffhh.",
              "..hffeffeffhh.", "..hffeffeffhh.", "..hHffffffHh..", "...HHHHHHHH...", "..hhhjjjjhh...",
              ".hhhhjhhjhh...", ".hhhhjjjjhh...", ".hh.hhhhhh....", ".hh.hhhhhh....", ".aa.HHHHHH....",
              "....pppppp....", "...pp...pp....", "...pp....pp...", "..sss....sss.."]}
HUES = {"h": CORAL, "H": "#b8413b", "f": "#04110f", "e": GOLD, "j": INK, "p": "#2f6f8f", "s": INK, "a": "#e0a877"}


def header():
    h, floor, dur = 250, 206, 4.0
    b = f'<clipPath id="c"><path d="{notched(3, 3, W - 6, h - 6)}"/></clipPath><g clip-path="url(#c)">'
    b += f'<rect width="{W}" height="{h}" fill="{BG}"/>'
    # skyline made of contribution squares, court underneath
    heights = [3, 5, 4, 7, 6, 3, 8, 5, 4, 6, 9, 7, 4, 5, 3, 6, 8, 5, 7, 4, 3, 5, 6, 4, 8, 6, 5, 3, 4, 6, 7, 5]
    sky = "".join(f"M{440 + i * 13} {floor - 13 * k}h11v11h-11z" for i, n in enumerate(heights) for k in range(1, n + 1))
    lit = [(1, 4), (3, 6), (6, 3), (6, 7), (10, 5), (10, 8), (12, 2), (16, 7), (18, 4), (21, 3), (24, 6), (28, 2), (30, 5)]
    b += f'<path fill="#0b272b" d="{sky}"/>'
    for i, (c, k) in enumerate(lit):
        b += (f'<rect x="{440 + c * 13}" y="{floor - 13 * k}" width="11" height="11" fill="{LEVEL[1 + i % 3]}">'
              + anim("opacity", [(0, .35), (1 + i % 4, 1), (5, .35)], 5) + "</rect>")
    for i, (x, y) in enumerate([(470, 30), (540, 52), (596, 24), (664, 44), (700, 20), (742, 62), (800, 28), (420, 60), (390, 26)]):
        b += f'<rect x="{x}" y="{y}" width="3" height="3" fill="{INK}">{anim("opacity", [(0, .2), (1.5, .9), (3, .2)], 3 + i % 3)}</rect>'
    b += f'<rect y="{floor}" width="{W}" height="{h - floor}" fill="#14383d"/><rect y="{floor}" width="{W}" height="3" fill="{EDGE}"/>'
    # hoop: backboard, rim, net
    b += (f'<path fill="{MUTED}" d="M792 84h6v{floor - 84}h-6z"/><path fill="{INK}" d="M780 58h6v56h-6z"/>'
          f'<path stroke="{INK}" stroke-width="2" opacity=".7" fill="none" d="M748 104l6 26M757 104l3 26M766 104l-2 26M775 104l-5 26M750 113h23M752 122h19"/>')
    # player: 3px sprite, feet on the floor
    hx, hy = 500, floor - 57
    release, land = .9, 2.0
    for pose, windows in (("stand", [(0, .6), (1.5, dur)]), ("shoot", [(.6, 1.5)])):
        b += (f'<g opacity="{int(pose == "stand")}">{sprite(HERO[pose], HUES, 3, hx, hy)}{shown(windows, dur)}</g>')
    # ball: dribble, shot through the hoop, bounce back to hand
    arc = [(0, hx + 44, 160), (.3, hx + 44, 198), (.6, hx + 44, 160), (release, hx + 38, 142)]
    x0, y0, x1, y1, rise = hx + 38, 142, 762, 100, 78
    for i in range(1, 13):
        k = i / 12
        arc.append((release + (land - release) * k, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - 4 * rise * k * (1 - k)))
    arc.append((2.35, 762, 198))
    for i in range(1, 9):
        k = i / 8
        arc.append((2.35 + .75 * k, 762 - 120 * k, 198 - 4 * 50 * k * (1 - k)))
    for i in range(1, 9):
        k = i / 8
        arc.append((3.1 + .9 * k, 642 - (642 - hx - 44) * k, 198 - 38 * k - 4 * 24 * k * (1 - k)))
    b += (f'<g transform="translate({hx + 44} 160)"><path fill="#f08a3c" d="M-4-8h8v2h2v2h2v8h-2v2h-2v2h-8v-2h-2v-2h-2v-8h2v-2h2z"/>'
          f'<path fill="#7a3413" d="M-1-8h2v16h-2zM-8-1h16v2h-16z"/>{move(arc, dur)}</g>')
    b += f'<path fill="{CORAL}" d="M744 101h37v4h-37z"/>'
    b += f'<g opacity="0">{pix("SWISH!", 762, 36, 2, GOLD, "middle")}{shown([(2.0, 2.8)], dur)}</g>'
    # name plate
    b += pix("PLAYER 1", 36, 34, 2, SKY)
    b += pix("SWAGOTO", 41, 69, 10, "#7d2f2c") + pix("SWAGOTO", 36, 64, 10, INK)
    b += f'<path fill="{GOLD}" d="M36 158h{pix_width("FINAL SEMESTER", 3) + 24}v33h-{pix_width("FINAL SEMESTER", 3) + 24}z"/>'
    b += pix("FINAL SEMESTER", 48, 164, 3, BG)
    b += mono("CSE student. Main quest: shipping my own game.", 36, 230, 14, INK)
    return svg(h, "Swagoto, CSE student in the final semester",
               "Pixel art banner: a hooded player shoots a basketball through a hoop.", b + "</g>")


def scoreboard(s):
    h = 420
    b = pix("SCOREBOARD", 24, 24, 3, GOLD) + mono(f"updated {nice(s['today'])}", W - 24, 41, 13, anchor="end")
    plural = lambda n, w: f"{w}" if n == 1 else f"{w}s"
    big = [(s["year_total"], "contributions", "in the last year"),
           (s["current"], f"{plural(s['current'], 'day')} in a row", "current streak"),
           (s["longest"], f"{plural(s['longest'], 'day')} in a row", "longest streak"),
           (s["all_total"], "contributions", f"since {s['since']}")]
    for i, (n, l1, l2) in enumerate(big):
        x = 24 + i * 202
        if i:
            b += f'<path fill="{EDGE}" d="M{x - 20} 74h2v100h-2z"/>'
        b += pix(f"{n:,}", x, 76, 6 if n < 10000 else 5, INK) + mono(l1, x, 146, 14, INK) + mono(l2, x, 166, 13)
    best = f"{s['best'][1]} on {nice(s['best'][0])}" if s["best"] else "none yet"
    b += f'<path fill="{BG}" d="{notched(24, 192, W - 48, 40, 3)}"/>'
    extra = ("stars earned", s["stars"]) if s["stars"] else ("days with commits", sum(n > 0 for n, _, _ in s["cells"].values()))
    for x, label, val in ((42, "public repos", s["repos"]), (262, *extra), (520, "busiest day", best)):
        b += mono(label, x, 217, 13) + mono(str(val), x + len(label) * 7.9 + 10, 217, 14, INK, weight=700)
    # months: one series, one hue, value on every bar because there is no hover in an <img>
    b += mono("Contributions per month", 24, 264, 14, INK, weight=700)
    top, base = max(n for _, n in s["months"]) or 1, 382
    for i, (m, n) in enumerate(s["months"]):
        x, bar = 24 + i * 40, 84 * n / top
        if n:
            bar = max(bar, 3)
            b += f'<path fill="{LEVEL[3]}" d="M{x} {base}v-{bar:.1f}h28v{bar:.1f}z"/>'
        b += mono(str(n), x + 14, base - bar - 6, 12, INK if n else MUTED, "middle") + mono(m.strftime("%b"), x + 14, base + 18, 12, anchor="middle")
    b += f'<path fill="{EDGE}" d="M24 {base}h468v2h-468z"/>'
    # repositories by main language, one block per repository
    b += mono("Repos by main language", 540, 264, 14, INK, weight=700)
    langs = s["languages"].most_common(5)
    unit = min(18, 110 / max([n for _, n in langs] or [1]))
    for i, (name, n) in enumerate(langs):
        y = 288 + i * 25
        b += mono(name if len(name) < 17 else name[:15] + "..", 540, y + 11, 13)
        b += f'<path fill="{LEVEL[3]}" d="' + "".join(f"M{672 + k * unit:.1f} {y}h{max(unit - 2, .5):.1f}v14h-{max(unit - 2, .5):.1f}z" for k in range(n)) + '"/>'
        b += mono(str(n), 672 + n * unit + 6, y + 11, 13, INK)
    return svg(h, "GitHub scoreboard",
               f"{s['year_total']} contributions in the last year, current streak {s['current']}, longest streak "
               f"{s['longest']}, {s['all_total']} contributions since {s['since']}, {s['repos']} public repositories, "
               f"{s['stars']} stars.", b)


def inventory():
    names = ["JAVA", "PYTHON", "C", "C++", "C#", "HTML5", "CSS3"]
    b, gap = pix("INVENTORY", 24, 24, 3, SKY), 8
    pad = (W - 48 - gap * (len(names) - 1) - sum(pix_width(n, 3) for n in names)) // len(names)
    x = 24
    for name in names:
        w = pix_width(name, 3) + pad
        b += f'<path fill="{EDGE}" d="{notched(x, 62, w, 54, 3)}"/><path fill="{BG}" d="{notched(x + 2, 64, w - 4, 50, 3)}"/>'
        b += pix(name, x + w / 2, 79, 3, INK, "middle")
        x += w + gap
    return svg(138, "Languages and tools", "Java, Python, C, C++, C#, HTML5 and CSS3.", b)

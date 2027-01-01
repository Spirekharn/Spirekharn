"""Redraw every picture in assets/. Usage: python scripts/build.py [github-username]"""
import os
import sys
import xml.dom.minidom
from pathlib import Path

import cards
import data
import dxball
import muncher
import plane
import snake

OUT = Path(__file__).resolve().parent.parent / "assets"


def draw(stats):
    seed, cells = stats["today"].toordinal(), stats["cells"]       # a new match every day
    return {"header": cards.header(), "scoreboard": cards.scoreboard(stats), "inventory": cards.inventory(),
            "snake": snake.render(cells, seed), "muncher": muncher.render(cells, seed),
            "dxball": dxball.render(cells, seed), "plane": plane.render(cells, seed)}


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROFILE_USER", "Spirekharn")
    pictures = draw(data.collect(user))
    for text in pictures.values():
        xml.dom.minidom.parseString(text)          # never publish a broken file
    OUT.mkdir(exist_ok=True)
    for name, text in pictures.items():
        (OUT / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}.svg  {len(text) / 1024:.0f} KB")


if __name__ == "__main__":
    main()

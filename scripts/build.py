# GITHUB_TOKEN=... python scripts/build.py
import os
from pathlib import Path

import cards
import data
import dxball
import muncher
import plane
import snake

stats = data.collect(os.environ.get("PROFILE_USER", "Spirekharn"))
seed = stats["today"].toordinal()       # new match every day
out = Path(__file__).parent.parent / "assets"

pics = {"header": cards.header(), "scoreboard": cards.scoreboard(stats), "inventory": cards.inventory()}
for game in (snake, muncher, dxball, plane):
    pics[game.__name__] = game.render(stats["cells"], seed)
for name, svg in pics.items():
    (out / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")

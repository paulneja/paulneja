#!/usr/bin/env python3
import sys

import make

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://raw.githubusercontent.com/paulneja/paulneja/output"
GH = "https://github.com/paulneja"


def img(name, w, alt):
    return f'<img src="{BASE}/{name}.svg" width="{w}" align="top" alt="{alt}">'


def link(href, inner):
    return f'<a href="{href}">{inner}</a>'


name, tag = make.PROFILE["name"], make.PROFILE["tagline"]
buttons = "".join(link(href, img(f"link-{kind}", make.button_width(label), label))
                  for kind, label, href in make.PROFILE["links"])
cards = [link(f"{GH}/{n}", img(f"card-{n.lower()}", 418, f"{n}. {d}")) for n, d in make.CARDS]
rows = "\n".join(f'<p align="center">{a}{b}</p>' for a, b in zip(cards[0::2], cards[1::2]))
repo, title, desc = make.FEATURED

print(f'''<p align="center">{img("header", 836, f"{name}. {tag}")}</p>

<p align="center">{buttons}</p>

<p align="center">{link(f"{GH}/{repo}", img("featured", 836, f"{title}. {desc}"))}</p>

{rows}''')

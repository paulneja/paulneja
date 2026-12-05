#!/usr/bin/env python3
import html, json, sys

layout_path = sys.argv[1] if len(sys.argv) > 1 else "dist/layout.json"
BASE = sys.argv[2] if len(sys.argv) > 2 else "https://raw.githubusercontent.com/paulneja/paulneja/output"

with open(layout_path) as f:
    layout = json.load(f)

blocks = []
for group in layout:
    out, line = [], 0.0
    for p in group:
        tag = f'<img src="{BASE}/{p["name"]}.svg" width="{p["width"]:g}%" align="top" alt="{html.escape(p["alt"])}">'
        if p["href"]:
            tag = f'<a href="{p["href"]}">{tag}</a>'
        out.append(tag)
        line += p["width"]
        if line > 99.9 and p is not group[-1]:
            out.append("<br>")
            line = 0.0
    blocks.append(f'<p align="center">{"".join(out)}</p>')

print("\n\n".join(blocks))

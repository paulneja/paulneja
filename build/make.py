#!/usr/bin/env python3
import datetime, json, math, os, sys

import hero
from hero import PALETTES, font, text

COS30, SIN30 = math.cos(math.pi / 6), 0.5


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def iso(x, y, z):
    return (x - y) * COS30, (x + y) * SIN30 - z


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def shade(c, f):
    return mix(c, "#000000", 1 - f) if f < 1 else mix(c, "#ffffff", f - 1)


def ibox(x, y, z, w, d, h, col, op=1.0, edge=None, cls=""):
    pts = lambda P: " ".join(f"{a:.1f},{b:.1f}" for a, b in (iso(*q) for q in P))
    top = [(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)]
    right = [(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)]
    left = [(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)]
    e = f' stroke="{edge}" stroke-width=".8" stroke-linejoin="round"' if edge else ""
    o = f' fill-opacity="{op}"' if op < 1 else ""
    c = f' class="{cls}"' if cls else ""
    return (f'<g{c}><polygon points="{pts(left)}" fill="{shade(col, .62)}"{o}{e}/><polygon points="{pts(right)}" fill="{shade(col, .8)}"{o}{e}/>'
            f'<polygon points="{pts(top)}" fill="{col}"{o}{e}/></g>')


def doc(w, h, p, body, extra_css="", defs=""):
    css = f"""@font-face{{font-family:Mono;src:url(data:font/woff2;base64,{font('mono.woff2')}) format('woff2')}}
@font-face{{font-family:Grotesk;src:url(data:font/woff2;base64,{font('grotesk-medium.woff2')}) format('woff2')}}
@font-face{{font-family:GroteskBold;src:url(data:font/woff2;base64,{font('grotesk-bold.woff2')}) format('woff2')}}
.rise{{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
@keyframes rise{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
{extra_css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<style>{css}</style><defs>{defs}<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{p["grid"]}"/></pattern></defs>{body}</svg>\n')


def panel(w, h, p, inset=6, glow=None):
    g = ""
    if glow:
        g = (f'<radialGradient id="pg" cx="{glow[0]}" cy="{glow[1]}" r=".75"><stop offset="0" stop-color="{glow[2]}" stop-opacity=".22"/>'
             f'<stop offset="1" stop-color="{glow[2]}" stop-opacity="0"/></radialGradient>')
    return g, (f'<rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" rx="14" fill="{p["bg0"]}"/>'
               f'<rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" rx="14" fill="url(#dots)"/>'
               + (f'<rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" rx="14" fill="url(#pg)"/>' if glow else "")
               + f'<rect x="{inset + .5}" y="{inset + .5}" width="{w - 2 * inset - 1}" height="{h - 2 * inset - 1}" rx="13.5" fill="none" stroke="{p["grid"]}" stroke-width="1.5"/>')


LFPS = 24


def loop(name, dur, fn):
    n = round(dur * LFPS)
    assert abs(n - dur * LFPS) < 1e-6, (name, dur)
    return f"@keyframes {name}{{{''.join(f'{i / n * 100:.3f}%{{{fn(i / n)}}}' for i in range(n + 1))}}}"


def run(cls, name, dur, delay=0.0, extra=""):
    d = round(delay * LFPS) / LFPS
    return f".{cls}{{animation:{name} {dur}s steps(1,end) {d:.4f}s infinite{extra}}}"


def wave(t, ph=0.0):
    return math.sin(2 * math.pi * (t + ph))


def bob(amp):
    return lambda t: f"transform:translateY({-amp * (wave(t) * .5 + .5):.2f}px)"


def pulse(lo, hi, sharp=1):
    return lambda t: f"opacity:{lo + (hi - lo) * ((wave(t, -.25) * .5 + .5) ** sharp):.3f}"


def sheen(w, h, p, inset, delay):
    defs = (f'<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{p["glass"]}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{p["glass"]}" stop-opacity=".10"/><stop offset="1" stop-color="{p["glass"]}" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="pc"><rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" rx="14"/></clipPath>')
    el = f'<g clip-path="url(#pc)"><g class="sheen"><rect x="-260" y="-20" width="140" height="{h + 40}" fill="url(#sh)" transform="skewX(-18)"/></g></g>'
    span = w + 420
    css = (loop("sw", 8, lambda t: f"transform:translateX({span * min(1, t / .22):.1f}px)")
           + run("sheen", "sw", 8, delay))
    return defs, el, css


GLYPHS = {}


def glyph(name):
    def reg(f):
        GLYPHS[name] = f
        return f
    return reg


@glyph("linux-esp32s3")
def g_kernel(p):
    out = [ibox(0, 0, 0, 70, 46, 5, "#1a1d23")]
    for i, col in enumerate((p["amber"], p["glass"], p["glass2"])):
        out.append(f'<g class="f{i}">' + ibox(6, 6, 12 + i * 15, 58, 34, 4, col, .55, p["edge"], f"rise r{i}") + "</g>")
    out.append(f'<g class="pk">{ibox(31, 19, 4, 8, 8, 4, "#ffffff", 1)}</g>')
    return out


IDLE = {}
IDLE["linux-esp32s3"] = lambda: ("".join(loop(f"fl{i}", 4, bob(2 + i * 3)) + run(f"f{i}", f"fl{i}", 4) for i in range(3))
                                 + loop("pkz", 3, lambda t: f"transform:translateY({-62 * t:.1f}px);opacity:{min(1, 4 * t, 4 * (1 - t)):.2f}") + run("pk", "pkz", 3, 1.5))
IDLE["Zevory-Linux"] = lambda: (loop("col", 3, lambda t: f"transform:translateY({-9 * max(0, wave(t)) ** 2:.2f}px)")
                                + loop("lit", 3, lambda t: f"opacity:{.15 + .85 * max(0, wave(t)) ** 3:.3f}")
                                + "".join(run(f"c{i}", "col", 3, -i * .25) + run(f"l{i}", "lit", 3, -i * .25) for i in range(4)))
IDLE["Syscage"] = lambda: (loop("scan", 4, lambda t: f"transform:translateY({-56 * (.5 - .5 * math.cos(2 * math.pi * t)):.1f}px)")
                           + loop("cb", 4, bob(4)) + run("scan", "scan", 4) + run("cb", "cb", 4, -1))
IDLE["Quorvi-Launcher"] = lambda: (loop("tile", 2.5, lambda t: f"transform:translateY({-5 * max(0, wave(t)) ** 2:.2f}px)")
                                   + "".join(run(f"t{k}", "tile", 2.5, -k * 2 / 12) for k in range(6)))
IDLE["vitrilyr"] = lambda: (loop("sing", 4.5, lambda t: f"opacity:{max(0, wave(t)) ** 2:.3f}")
                            + "".join(run(f"s{i}", "sing", 4.5, -i * 1.5) for i in range(3)))
IDLE["Archdroid"] = lambda: (loop("hov", 4, bob(5)) + loop("key", 1, lambda t: f"opacity:{1 if t < .5 else .25}")
                             + run("hov", "hov", 4) + run("key", "key", 1))


@glyph("Zevory-Linux")
def g_boot(p):
    out = []
    names = (p["faint"], p["amber"], p["glass"], p["glass2"])
    for i, col in enumerate(names):
        out.append(f'<g class="rise r{i}"><g class="c{i}">' + ibox(i * 22, 0, 0, 16, 16, 10 + i * 9, col, .85 if i else .6, p["edge"])
                   + f'<g class="l{i}">{ibox(i * 22, 0, 10 + i * 9, 16, 16, 0, "#ffffff", .5)}</g></g></g>')
    return out


@glyph("Syscage")
def g_cage(p):
    out = [f'<g class="cb">{ibox(19, 11, 8, 22, 22, 22, p["amber"], .9, None, "rise r0")}</g>']
    pts = [(4, -4, 0), (56, -4, 0), (56, 48, 0), (4, 48, 0)]
    lines = []
    for (x, y, z) in pts:
        a, b = iso(x, y, 0), iso(x, y, 56)
        lines.append(f'M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}')
    for z in (0, 28, 56):
        ring = [iso(x, y, z) for x, y, _ in pts]
        lines.append("M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in ring) + "Z")
    out.append(f'<path class="rise r1" d="{" ".join(lines)}" fill="none" stroke="{p["glass"]}" stroke-width="1.4" stroke-opacity=".8"/>')
    ring = [iso(x, y, 0) for x, y, _ in pts]
    out.append(f'<g class="rise r2"><path class="scan" d="M{"L".join(f"{a:.1f} {b:.1f}" for a, b in ring)}Z" fill="{p["glass"]}" fill-opacity=".14" stroke="{p["glass"]}" stroke-width="2"/></g>')
    return out


@glyph("Quorvi-Launcher")
def g_phone(p):
    out = [ibox(14, -10, 0, 36, 70, 4, "#1a1d23")]
    for i in range(3):
        for j in range(4):
            out.append(f'<g class="t{i + j}">' + ibox(19 + i * 10.5, -2 + j * 12, 4 + (i + j) % 2 * 3, 8, 8, 3, p["glass2"] if (i + j) % 3 else p["glass"], .7, p["edge"], f"rise r{(i + j) % 4}") + "</g>")
    return out


@glyph("vitrilyr")
def g_lyrics(p):
    out = []
    for i, (w, col) in enumerate(((62, p["faint"]), (78, p["glass"]), (54, p["faint"]))):
        out.append(f'<g class="rise r{i}">' + ibox(0, i * 14, 18 + i * 6, w, 9, 3, p["faint"], .4)
                   + f'<g class="s{i}">{ibox(0, i * 14, 18 + i * 6, w, 9, 3, p["glass"], .8, p["edge"])}</g></g>')
    return out


@glyph("Archdroid")
def g_arch(p):
    out = [ibox(0, 0, 0, 40, 72, 4, "#1a1d23")]
    out.append(f'<g class="hov">{ibox(6, 8, 4, 28, 40, 18, p["glass"], .45, p["edge"], "rise r1")}</g>')
    out.append(f'<g class="key">{ibox(10, 52, 4, 20, 12, 6, p["amber"], .8, None, "rise r2")}</g>')
    return out


CARDS = [
    ("linux-esp32s3", "C", "The kernel tree behind the port.", "Drivers and fork() without an MMU."),
    ("Zevory-Linux", "Rust", "Kernel, initramfs and boot", "for a small distro with its own Rust PID 1."),
    ("Syscage", "Shell", "A pure Bash sandbox for", "untrusted Linux and Windows binaries."),
    ("Quorvi-Launcher", "Kotlin", "Android launcher with liquid glass", "and a real terminal built in."),
    ("vitrilyr", "Rust", "Native Spotify lyrics overlay", "for Linux, with glass styles."),
    ("Archdroid", "Kotlin", "Arch Linux ARM on rooted Android,", "with a terminal and a full desktop."),
]


def card(name, lang, d1, d2, repo, p, index):
    w, h = 418, 172
    gdefs, bg = panel(w, h, p, glow=(".9", ".15", p["glass"] if index % 2 else p["glass2"]))
    meta = [lang]
    if repo.get("release"):
        meta.append(repo["release"])
    if repo.get("stars"):
        meta.append(f"{repo['stars']} star" + ("s" if repo["stars"] != 1 else ""))
    g = "".join(GLYPHS[name](p))
    sd, sel, scss = sheen(w, h, p, 6, 1.5 + index * .5)
    body = (bg + f'<g transform="translate(332 104)">{g}</g>'
            + f'<g class="rise">{text(28, 48, esc("  ".join(meta).upper()), 10.5, p["dim"], extra=" letter-spacing=\"1.6\"")}</g>'
            + f'<g class="rise d1">{text(27, 86, esc(name), 25, p["ink"], "gb", extra=" letter-spacing=\"-.6\"")}</g>'
            + f'<g class="rise d2">{text(28, 124, esc(d1), 13.5, p["ink"], "g")}{text(28, 144, esc(d2), 13.5, p["dim"], "g")}</g>' + sel)
    extra = (".d1{animation-delay:.08s}.d2{animation-delay:.16s}"
             + "".join(f".r{i}{{animation:rise .9s cubic-bezier(.2,.8,.2,1) {0.25 + i * 0.12:.2f}s both}}" for i in range(4))
             + IDLE[name]() + scss)
    return doc(w, h, p, body, extra, gdefs + sd)


def featured(repo, p):
    w, h = 836, 230
    gdefs, bg = panel(w, h, p, glow=(".82", ".3", p["glass"]))
    stars, forks = repo.get("stars", 0), repo.get("forks", 0)
    board = []
    board.append(ibox(0, 0, 0, 150, 56, 4, "#16181d"))
    board.append(ibox(4, 6, 4, 52, 40, 2, "#1b2a22"))
    board.append(ibox(14, 9, 6, 36, 34, 6, "#d9dee6"))
    board.append(ibox(132, 4, 4, 15, 18, 7, "#b4bbc6"))
    board.append(ibox(132, 32, 4, 15, 18, 7, "#b4bbc6"))
    board.append(f'<g class="led">{ibox(96, 36, 4, 7, 7, 2.5, "#ffcf6a", 1)}</g>')
    for k, (px, py) in enumerate(((30, 22), (80, 14), (112, 30))):
        board.append(f'<g class="q{k}">{ibox(px, py, 8, 5, 5, 3, "#ffffff", 1)}</g>')
    for i, col in enumerate((p["glass"], p["glass2"], p["glass"])):
        board.append(f'<g class="f{i}">' + ibox(10, 6, 26 + i * 18, 130, 44, 3, col, .35, p["edge"], f"rise r{i}") + "</g>")
    stat = lambda x, big, small: (f'<g class="rise d3">{text(x, 176, big, 30, p["ink"], "gb", extra=" letter-spacing=\"-1\"")}'
                                  f'{text(x + 1, 196, small, 10.5, p["dim"], extra=" letter-spacing=\"1.4\"")}</g>')
    sd, sel, scss = sheen(w, h, p, 6, 1)
    body = (bg + f'<g transform="translate(632 120)">{"".join(board)}</g>'
            + f'<g class="rise">{text(30, 50, "C  NOMMU  XTENSA", 10.5, p["dim"], extra=" letter-spacing=\"1.6\"")}</g>'
            + f'<g class="rise d1">{text(29, 92, "Linux on the ESP32-S3", 32, p["ink"], "gb", extra=" letter-spacing=\"-1\"")}</g>'
            + f'<g class="rise d2">{text(30, 122, "Real Linux on the chip, not emulated. WiFi, SSH, Bash and fork().", 14, p["ink"], "g")}</g>'
            + stat(30, f"{stars}", "STARS") + stat(150, f"{forks}", "FORKS") + stat(262, "15 s", "BOOT TO LOGIN") + stat(410, "8 MB", "PSRAM, NO MMU")
            + f'<g class="rise d3"><rect x="263" y="205" width="118" height="3" rx="1.5" fill="{p["grid"]}"/>'
            + f'<rect class="bootbar" x="263" y="205" width="118" height="3" rx="1.5" fill="{p["amber"]}"/></g>' + sel)
    boot = lambda t: (f"transform:scaleX({min(1, t * 17 / 15):.4f})" if t < 15 / 17 else "transform:scaleX(1)") + (";opacity:1" if t < 16 / 17 else ";opacity:0")
    extra = (".d1{animation-delay:.08s}.d2{animation-delay:.16s}.d3{animation-delay:.3s}"
             + "".join(f".r{i}{{animation:rise 1s cubic-bezier(.2,.8,.2,1) {0.4 + i * 0.18:.2f}s both}}" for i in range(3))
             + "".join(loop(f"fl{i}", 4, bob(3 + i * 5)) + run(f"f{i}", f"fl{i}", 4) for i in range(3))
             + loop("qz", 3, lambda t: f"transform:translateY({-78 * t:.1f}px);opacity:{min(1, 5 * t, 4 * (1 - t)):.2f}")
             + "".join(run(f"q{k}", "qz", 3, -k) for k in range(3))
             + loop("ledb", 1.5, lambda t: f"opacity:{1 if (t < .1 or .2 <= t < .3) else .3}") + run("led", "ledb", 1.5)
             + ".bootbar{transform-box:fill-box;transform-origin:left center}" + loop("boot", 17, boot) + run("bootbar", "boot", 17, 1)
             + scss)
    return doc(w, h, p, body, extra, gdefs + sd)


def year(data, p):
    w, h = 836, 300
    gdefs, bg = panel(w, h, p, glow=(".7", ".7", p["glass2"]))
    sd, sel, scss = sheen(w, h, p, 6, 2)
    days = data["contributions"]["days"]
    weeks = []
    for i in range(0, len(days), 7):
        chunk = days[i:i + 7]
        weeks.append((chunk[0][0], sum(n for _, n in chunk)))
    peak = max(n for _, n in weeks) or 1
    total = data["contributions"]["total"]
    best = max(weeks, key=lambda x: x[1])
    best_day = datetime.date.fromisoformat(best[0]).strftime("%b %-d")
    bars = []
    st, cell = 5.0, 4.1
    base = []
    for i, (d, c) in enumerate(weeks):
        t = math.sqrt(c / peak)
        hgt = 1.5 + t * 120
        col = mix(p["faint"], p["glass"], min(1, t * 1.6)) if t < .6 else mix(p["glass"], p["glass2"], (t - .6) / .4)
        x, y = i * st, -i * st
        bars.append(f'<g class="b" style="animation-delay:{0.2 + i * 0.022:.3f}s"><g class="w" style="animation-delay:{-(i % 24) / 4:.2f}s">{ibox(x, y, 0, cell, cell, hgt, col, .95 if c else .55)}</g></g>')
        if d[8:10] <= "07":
            mx, my = iso(x + 6, y + 6, 0)
            base.append(text(mx, my + 14, datetime.date.fromisoformat(d).strftime("%b").upper(), 8.5, p["faint"], anchor="middle", extra=' letter-spacing=".8"'))
    bars = [ibox(-3, -len(weeks) * st + 1, -2, st * len(weeks) + 3, 0, 0, p["bg1"])] + bars
    lx, ly = iso((len(weeks) - 1) * st + cell / 2, -(len(weeks) - 1) * st + cell / 2, 0)
    bars += base
    bars.append(f'<g class="now"><circle cx="{lx:.1f}" cy="{ly:.1f}" r="7" fill="none" stroke="{p["amber"]}" stroke-width="1.5"/></g>'
                f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.5" fill="{p["amber"]}"/>')
    ox = 330
    body = (bg + f'<g transform="translate({ox} 222)">{"".join(bars)}</g>'
            + f'<g class="rise">{text(30, 50, "THE LAST 12 MONTHS", 10.5, p["dim"], extra=" letter-spacing=\"1.6\"")}</g>'
            + f'<g class="rise d1">{text(29, 98, f"{total:,}", 46, p["ink"], "gb", extra=" letter-spacing=\"-1.5\"")}'
            + f'{text(30, 124, "contributions", 13.5, p["dim"], "g")}</g>'
            + f'<g class="rise d2">{text(30, 236, f"busiest week {best_day}", 10.5, p["dim"], extra=" letter-spacing=\".6\"")}'
            + f'{text(30, 254, f"{best[1]:,} contributions", 10.5, p["faint"], extra=" letter-spacing=\".6\"")}</g>' + sel)
    extra = (".d1{animation-delay:.08s}.d2{animation-delay:.6s}"
             ".b{animation:grow .9s cubic-bezier(.2,.8,.2,1) both}@keyframes grow{from{opacity:0;transform:translateY(40px)}to{opacity:1;transform:none}}"
             + loop("wv", 6, lambda t: f"transform:translateY({-7 * max(0, wave(t)) ** 4:.2f}px)") + ".w{animation:wv 6s steps(1,end) infinite}"
             + ".now{transform-box:fill-box;transform-origin:center}"
             + loop("ping", 2, lambda t: f"transform:scale({1 + 1.4 * t:.3f});opacity:{1 - t:.3f}") + run("now", "ping", 2)
             + scss)
    return doc(w, h, p, body, extra, gdefs + sd)


def strip(title, hint, p, accent):
    w, h = 836, 64
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{p["bg0"]}" stroke="{p["grid"]}" stroke-width="1.5"/>'
            f'<rect x="22" y="22" width="20" height="20" rx="5" fill="none" stroke="{accent}" stroke-width="1.6"/>'
            f'<rect class="ring" x="22" y="22" width="20" height="20" rx="5" fill="none" stroke="{accent}" stroke-width="1.2"/>'
            f'<path class="nudge" d="M29 28l4 4-4 4" fill="none" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            + text(58, 38, esc(title), 17, p["ink"], "gb", extra=' letter-spacing="-.3"')
            + text(w - 24, 37, esc(hint), 10.5, p["dim"], anchor="end", extra=' letter-spacing="1.4"'))
    css = (".ring{transform-box:fill-box;transform-origin:center}"
           + loop("rg", 2.5, lambda t: f"transform:scale({1 + .6 * min(1, t / .5):.3f});opacity:{max(0, 1 - t / .5):.3f}") + run("ring", "rg", 2.5, .5)
           + loop("ng", 2.5, lambda t: f"transform:translateX({3 * max(0, math.sin(math.pi * t / .3)) if t < .3 else 0:.2f}px)") + run("nudge", "ng", 2.5, .5))
    return doc(w, h, p, body, css)


def console(p):
    lines = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "console.txt")).read().rstrip("\n").split("\n")
    w, nv, lh = 836, 24, 15.5
    top, left = 52, 24
    h = top + nv * lh + 22
    t, times = 0.4, []
    for i, l in enumerate(lines):
        prev = lines[i - 1] if i else ""
        if l.startswith("# "):
            t += 1.3
        elif prev.startswith("# "):
            t += 0.45
        elif l.startswith("[") or l.startswith("(crosstool"):
            t += 0.35
        elif l.startswith("Starting") or l.startswith("Running") or l.startswith("Clock"):
            t += 0.28
        elif l.startswith("Welcome") or l.startswith("buildroot login") or l.startswith("Password"):
            t += 0.8
        else:
            t += 0.07
        times.append(t)
    total = t + 5
    rows = []
    for i, l in enumerate(lines):
        col = p["ink"] if l.startswith("# ") else (p["glass"] if l.startswith("[") else p["dim"])
        rows.append(text(left, top + (i + 1) * lh - 4, esc(l).replace(" ", "&#160;"), 11, col))
    cover, scroll = ["0%{transform:translateY(0)}"], ["0%{transform:translateY(0)}"]
    for i, ti in enumerate(times):
        pct = ti / total * 100
        cover.append(f"{pct:.3f}%{{transform:translateY({(i + 1) * lh:.1f}px)}}")
        scroll.append(f"{pct:.3f}%{{transform:translateY({-max(0, i + 1 - nv) * lh:.1f}px)}}")
    cover.append(f"100%{{transform:translateY({len(lines) * lh:.1f}px)}}")
    scroll.append(f"100%{{transform:translateY({-max(0, len(lines) - nv) * lh:.1f}px)}}")
    big = len(lines) * lh + 400
    dots = "".join(f'<circle cx="{24 + i * 18}" cy="25" r="5" fill="{c}"/>' for i, c in enumerate(("#ff5f58", "#ffbd2e", "#18c132")))
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{p["bg0"]}" stroke="{p["grid"]}" stroke-width="1.5"/>{dots}'
            + text(w / 2, 29, "ttyACM0  115200 8N1  real capture from the board", 10.5, p["faint"], anchor="middle", extra=' letter-spacing=".6"')
            + f'<clipPath id="win"><rect x="0" y="{top}" width="{w}" height="{nv * lh + 6}"/></clipPath>'
            + f'<g clip-path="url(#win)"><g class="scroll">{"".join(rows)}'
            + f'<g class="cover" transform="translate(0 {top})"><rect x="0" y="0" width="{w}" height="{big}" fill="{p["bg0"]}"/>'
            + f'<rect class="cur" x="{left}" y="2" width="7" height="{lh - 3}" fill="{p["glass"]}"/></g></g></g>')
    extra = (f".scroll{{animation:sc {total:.2f}s steps(1,end) .3s infinite}}.cover>*{{animation:cv {total:.2f}s steps(1,end) .3s infinite}}"
             f".cur{{animation:cv {total:.2f}s steps(1,end) .3s infinite}}"
             f"@keyframes sc{{{''.join(scroll)}}}@keyframes cv{{{''.join(cover)}}}")
    return doc(w, h, p, body, extra)


def fork(p):
    w, h = 836, 340
    a, b = p["glass"], p["amber"]
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{p["bg0"]}" stroke="{p["grid"]}" stroke-width="1.5"/>'
            + text(28, 30, "ONE ADDRESS RANGE, TWO PROCESSES", 10.5, p["dim"], extra=' letter-spacing="1.6"')
            + f'<rect x="28" y="70" width="230" height="200" rx="10" fill="none" stroke="{p["faint"]}" stroke-width="1.5" stroke-dasharray="4 5"/>'
            + text(143, 62, "WHAT THE CPU SEES", 10.5, p["ink"], anchor="middle", extra=' letter-spacing="1.6"')
            + text(143, 296, "cache MMU entries", 10.5, p["faint"], anchor="middle", extra=' letter-spacing=".6"'))
    for k in range(5):
        y = 92 + k * 36
        body += f'<rect x="44" y="{y}" width="198" height="24" rx="5" fill="{p["bg1"]}"/>'
    banks = ""
    for name, x, col, cls in (("parent", 560, a, "pa"), ("child", 700, b, "pb")):
        for k in range(5):
            y = 104 + k * 36
            body += f'<path class="ln {cls}l" d="M242 {y}C400 {y} 420 {y} {x} {y}" fill="none" stroke="{col}" stroke-width="2"/>'
        banks += f'<g class="{cls}">'
        for k in range(5):
            y = 92 + k * 36
            banks += f'<rect x="{x}" y="{y}" width="110" height="24" rx="5" fill="{p["bg0"]}"/><rect x="{x}" y="{y}" width="110" height="24" rx="5" fill="{col}" fill-opacity=".22" stroke="{col}" stroke-opacity=".7"/>'
        banks += text(x + 55, 76, name.upper(), 10.5, col, anchor="middle", extra=' letter-spacing="1.6"') + "</g>"
    body += banks
    body += (text(560, 296, "PSRAM banks, 64 KiB each", 10.5, p["faint"], extra=' letter-spacing=".6"')
             + f'<g class="swap">{text(418, 64, "context switch", 12, p["ink"], "gb", anchor="middle")}</g>'
             + text(28, 326, "Swapping is exchanging MMU entries, about 47 times faster than copying the memory.", 12, p["dim"], "g"))
    extra = (f".pal{{animation:on 4s steps(1,end) infinite}}.pbl{{animation:off 4s steps(1,end) infinite}}"
             f".pa{{animation:dim 4s ease-in-out infinite}}.pb{{animation:dim 4s ease-in-out -2s infinite}}"
             f".swap{{animation:flash 2s ease-out infinite}}"
             f"@keyframes on{{0%{{opacity:1}}50%{{opacity:0}}}}@keyframes off{{0%{{opacity:0}}50%{{opacity:1}}}}"
             f"@keyframes dim{{0%,45%{{opacity:1}}55%,95%{{opacity:.35}}100%{{opacity:1}}}}"
             f"@keyframes flash{{0%{{opacity:1}}40%,100%{{opacity:.25}}}}")
    return doc(w, h, p, body, extra)


def main(data_path, out):
    data = json.load(open(data_path))
    os.makedirs(out, exist_ok=True)
    for t, p in PALETTES.items():
        for part in ("text", "scene"):
            open(os.path.join(out, f"hero-{part}-{t}.svg"), "w").write(hero.build(t, part))
        open(os.path.join(out, f"featured-{t}.svg"), "w").write(featured(data["repos"].get("Linux-on-esp32-S3", {}), p))
        for i, (name, lang, d1, d2) in enumerate(CARDS):
            open(os.path.join(out, f"card-{name.lower()}-{t}.svg"), "w").write(card(name, lang, d1, d2, data["repos"].get(name, {}), p, i))
        open(os.path.join(out, f"year-{t}.svg"), "w").write(year(data, p))
        open(os.path.join(out, f"console-{t}.svg"), "w").write(console(p))
        open(os.path.join(out, f"fork-{t}.svg"), "w").write(fork(p))
        open(os.path.join(out, f"open-boot-{t}.svg"), "w").write(strip("Boot the board", "OPEN TO REPLAY THE SERIAL CONSOLE", p, p["glass"]))
        open(os.path.join(out, f"open-fork-{t}.svg"), "w").write(strip("fork() without an MMU", "OPEN TO SEE HOW", p, p["amber"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "dist")

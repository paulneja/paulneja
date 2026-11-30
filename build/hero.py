#!/usr/bin/env python3
import base64, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 836, 470
MM = 5.0


def font(name):
    with open(os.path.join(HERE, "fonts", name), "rb") as f:
        return base64.b64encode(f.read()).decode()


PALETTES = {
    "dark": dict(
        bg0="#06080c", bg1="#0b1018", grid="#ffffff0b", ink="#eef2f8", dim="#8b95a7", faint="#566072",
        glow1="#1fb6d633", glow2="#7c5cff2e", glass="#7fdcff", glass2="#9d8bff", amber="#ffb547",
        glass_top=0.16, glass_side=0.34, edge="#cfefff", edge_op=0.55, label="#e9f6ff", shadow="#000000",
        pcb_top="#16181d", pcb_side="#0a0b0e", metal_dk="#4a5260", metal_lt="#d9dee6",
    ),
    "light": dict(
        bg0="#f7f8fb", bg1="#eceff5", grid="#0a14280c", ink="#0b0e14", dim="#4d5666", faint="#8a93a3",
        glow1="#22b8d933", glow2="#7c5cff24", glass="#1ea6cf", glass2="#6d4dff", amber="#e08a00",
        glass_top=0.13, glass_side=0.30, edge="#ffffff", edge_op=0.85, label="#0b2633", shadow="#1b2440",
        pcb_top="#1a1c22", pcb_side="#0c0d10", metal_dk="#5a6372", metal_lt="#e6eaf0",
    ),
}


class Scene:
    def __init__(self):
        self.objs = []

    def box(self, x0, x1, y0, y1, z0, h, top, px, py, k=0, cls="", top_extra="", py_extra="", px_extra="", style="", stroke=None):
        self.objs.append(dict(x0=x0 * MM, x1=x1 * MM, y0=y0 * MM, y1=y1 * MM, z0=z0 * MM, h=h * MM, k=k, top=top, px=px, py=py,
                              cls=cls, top_extra=top_extra, py_extra=py_extra, px_extra=px_extra, style=style, stroke=stroke))

    def render(self):
        out = []
        for o in self.objs:
            x0, x1, y0, y1, h = o["x0"], o["x1"], o["y0"], o["y1"], o["h"]
            st = f"--z0:{o['z0']:.2f};--k:{o['k']};--h:{h:.2f};{o['style']}"
            sk = f' stroke="{o["stroke"]}"' if o["stroke"] else ""
            out.append(f'<g class="o {o["cls"]}" style="{st}">')
            if h > 0:
                out.append(f'<g class="fx" style="--x0:{x1:.2f}"><rect x="{y0:.2f}" y="{-h:.2f}" width="{y1 - y0:.2f}" height="{h:.2f}" fill="{o["px"]}"{sk}/><rect class="shx" x="{y0:.2f}" y="{-h:.2f}" width="{y1 - y0:.2f}" height="{h:.2f}"/>{o["px_extra"]}</g>')
                out.append(f'<g class="fy" style="--y0:{y1:.2f}"><rect x="{x0:.2f}" y="{-h:.2f}" width="{x1 - x0:.2f}" height="{h:.2f}" fill="{o["py"]}"{sk}/><rect class="shy" x="{x0:.2f}" y="{-h:.2f}" width="{x1 - x0:.2f}" height="{h:.2f}"/>{o["py_extra"]}</g>')
            out.append(f'<g class="top"><rect x="{x0:.2f}" y="{y0:.2f}" width="{x1 - x0:.2f}" height="{y1 - y0:.2f}" fill="{o["top"]}"{sk}/>{o["top_extra"]}</g>')
            out.append("</g>")
        return "\n".join(out)


def text(x, y, s, size, fill, family="m", weight=None, anchor="start", extra=""):
    fam = {"m": "Mono", "g": "Grotesk", "gb": "GroteskBold"}[family]
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.2f}" y="{y:.2f}" font-family="{fam}" font-size="{size}" fill="{fill}"{a}{extra}>{s}</text>'


def board(sc, p):
    L, Wd, T = 69.0, 25.4, 1.6
    hx, hy = L / 2, Wd / 2
    pitch = 2.54
    for y in (-hy + 1.27, hy - 1.27):
        pins = "".join(f'<rect x="{((i - 10.5) * pitch - 0.3) * MM:.2f}" y="0" width="{0.6 * MM:.2f}" height="{3.4 * MM:.2f}" fill="url(#gold)"/>' for i in range(22))
        sc.box(-11 * pitch, 11 * pitch, y - 1.27, y + 1.27, -T - 2.5, 2.5, "#0d0e11", "#08090b", "#101114", py_extra=pins if y > 0 else "")
    traces = []
    for i, (yy, x_end) in enumerate(((-3.2, 30.0), (-1.0, 26.0), (1.2, 22.0), (3.4, 30.0))):
        d = f"M{-9.0 * MM:.1f} {yy * MM:.1f} H{(x_end - 6) * MM:.1f} L{(x_end - 3) * MM:.1f} {(yy * 1.9) * MM:.1f} H{x_end * MM:.1f}"
        traces.append(f'<path d="{d}" class="trace"/><path d="{d}" class="pulse p{i}"/>')
    for i in range(18):
        x = -hx + 26.5 + (i % 9) * 1.1
        traces.append(f'<rect x="{x * MM:.1f}" y="{(-hy + 0.7 + (i // 9) * 23.2) * MM:.1f}" width="{0.5 * MM:.1f}" height="{0.9 * MM:.1f}" fill="#3a3524"/>')
    silk = text(-8 * MM, 9.6 * MM, "CORE 0 RADIO  CORE 1 LINUX", 7.2, "#7d8794", extra=' letter-spacing="1.2"')
    led_glow = f'<circle cx="{9.95 * MM:.1f}" cy="{6.35 * MM:.1f}" r="{5.5 * MM:.1f}" fill="url(#ledglow)" class="ledhalo"/>'
    sc.box(-hx, hx, -hy, hy, -T, T, p["pcb_top"], p["pcb_side"], "#101216", top_extra="".join(traces) + silk + led_glow,
           py_extra=f'<rect x="{-hx * MM:.1f}" y="{-T * MM:.1f}" width="{L * MM:.1f}" height="1" fill="#ffffff22"/>')
    sc.box(-hx, -hx + 25.5, -9.0, 9.0, 0, 0.8, "#1b2a22", "#0b120e", "#111a15",
           top_extra=f'<path d="M{(-hx + 1.2) * MM:.1f} {-7.6 * MM:.1f} h{3.6 * MM:.1f} v{3.2 * MM:.1f} h{-2.4 * MM:.1f} v{3.2 * MM:.1f} h{2.4 * MM:.1f} v{3.2 * MM:.1f} h{-2.4 * MM:.1f} v{3.2 * MM:.1f} h{2.4 * MM:.1f}" fill="none" stroke="#c9a54a" stroke-width="2.2" opacity=".8"/>')
    shield_top = (f'<rect x="{(-hx + 6.6) * MM:.1f}" y="{-7.9 * MM:.1f}" width="{17.6 * MM:.1f}" height="{15.8 * MM:.1f}" fill="url(#brushed)"/>'
                  + text((-hx + 15.4) * MM, -1.2 * MM, "ESP32-S3", 13, "#3c4350", "g", anchor="middle", extra=' letter-spacing="1.5"')
                  + text((-hx + 15.4) * MM, 3.4 * MM, "N16R8", 9, "#4d5563", "m", anchor="middle", extra=' letter-spacing="2"'))
    sc.box(-hx + 6.6, -hx + 24.2, -7.9, 7.9, 0.8, 2.3, p["metal_lt"], "#8b939f", "#b4bbc6", top_extra=shield_top)
    sc.box(9.6, 13.6, -6.4, -2.4, 0, 0.85, "#1c1d22", "#0b0b0d", "#141418")
    sc.box(-1.2, 5.3, -7.2, -3.7, 0, 1.7, "#202127", "#0d0d10", "#17181c")
    for (x, y) in ((-4.5, 5.0), (-1.6, 5.0), (1.3, 5.0), (15.6, 0.4), (15.6, -1.8), (5.6, 0.8)):
        sc.box(x, x + 1.6, y, y + 0.8, 0, 0.55, "#b08a52", "#6d5530", "#8a6c40")
    sc.box(8.2, 11.7, 4.6, 8.1, 0, 1.0, "#fff4d6", "#d9a94a", "#f0c46a", cls="led")
    for y in (-8.3, 8.3):
        sc.box(18.4, 22.6, y - 1.6, y + 1.6, 0, 1.9, "#c8ced8", "#7e8693", "#a7aeb9")
        sc.box(19.6, 21.4, y - 0.9, y + 0.9, 1.9, 0.6, "#2a2c33", "#141519", "#1d1f24")
    for y in (-6.2, 6.2):
        sc.box(hx - 6.8, hx + 0.5, y - 4.47, y + 4.47, 0, 3.2, "url(#brushed)", "#7b8390", "#a9b1bc",
               px_extra=f'<rect x="{(y - 3.6) * MM:.1f}" y="{-2.6 * MM:.1f}" width="{7.2 * MM:.1f}" height="{2.0 * MM:.1f}" rx="{1.0 * MM:.1f}" fill="#16181d"/>')


def stack(sc, p):
    levels = []
    gt, gs = p["glass_top"], p["glass_side"]

    def glass(col, a):
        return f"color-mix(in oklab,{col} {a * 100:.0f}%,transparent)"

    def lab(x, y, s, size=10.5, fill=None, fam="m", anchor="start", extra=""):
        return text(x * MM, y * MM, s, size, fill or p["label"], fam, anchor=anchor, extra=extra)

    z = 10.0
    t = 1.6
    sheen = '<rect class="sheen" x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#sheen)"/>'
    edge = f'stroke="{p["edge"]}" stroke-opacity="{p["edge_op"]}" stroke-width="1"'

    def slab(x0, x1, y0, y1, zz, k, col, extra, cls):
        top = f'url(#g_{cls})'
        sc.box(x0, x1, y0, y1, zz, t, top, glass(col, gs * 0.8), glass(col, gs), k=k, cls=f"slab {cls}",
               top_extra=f'<rect x="{x0 * MM:.1f}" y="{y0 * MM:.1f}" width="{(x1 - x0) * MM:.1f}" height="{(y1 - y0) * MM:.1f}" fill="none" {edge}/>' + extra,
               py_extra=f'<rect x="{x0 * MM:.1f}" y="{-t * MM:.1f}" width="{(x1 - x0) * MM:.1f}" height="1.2" fill="{p["edge"]}" opacity="{p["edge_op"]}"/>')
        levels.append(cls)

    slab(-29, -2, -10.5, 10.5, z, 30, p["amber"],
         lab(-27, -5.5, "CORE 0", 12.5, fam="gb", extra=' letter-spacing="1.5"') + lab(-27, -1.2, "espressif firmware", 10.5) + lab(-27, 2.6, "wifi and ble", 10.5, fill=p["dim"]), "l0a")
    slab(2, 29, -10.5, 10.5, z, 30, p["glass"],
         lab(4, -5.5, "CORE 1", 12.5, fam="gb", extra=' letter-spacing="1.5"') + lab(4, -1.2, "linux, nommu", 10.5) + lab(4, 2.6, "xip from flash", 10.5, fill=p["dim"]), "l0b")
    slab(-29, 29, -10.5, 10.5, z + 8, 60, "color-mix(in oklab," + p["glass"] + "," + p["glass2"] + ")",
         lab(-27, -5.2, "KERNEL", 12.5, fam="gb", extra=' letter-spacing="1.5"') + lab(-27, -0.8, "fork() with no mmu, memory banks", 10.5)
         + lab(-27, 3.0, "swap on every context switch", 10.5, fill=p["dim"]), "l1")
    slab(-29, 29, -10.5, 10.5, z + 16, 92, p["glass2"],
         lab(-27, -5.2, "USERLAND", 12.5, fam="gb", extra=' letter-spacing="1.5"') + lab(-27, -0.8, "bash  busybox  micropython", 10.5)
         + lab(-27, 3.0, "dropbear ssh  cron  curl", 10.5, fill=p["dim"]), "l2")
    slab(-29, 29, -10.5, 10.5, z + 24, 124, p["glass"],
         lab(-27, -4.6, "buildroot login: root", 11.5) + lab(-27, -0.4, "# uname -m", 11.5)
         + lab(-27, 3.8, "xtensa", 11.5, fill=p["dim"])
         + f'<rect class="cursor" x="{-27 * MM:.1f}" y="{5.6 * MM:.1f}" width="{1.6 * MM:.1f}" height="{2.6 * MM:.1f}" fill="{p["label"]}"/>'
         + lab(-23, 8.0, "", 10), "l3")
    for i, (x, y, col) in enumerate(((-12.0, -3.0, p["glass"]), (-16.0, 2.5, p["amber"]), (-9.5, 4.0, p["glass2"]), (-14.0, -5.5, p["glass"]))):
        sc.box(x, x + 1.8, y, y + 1.8, 3.2, 1.8, col, col, col, cls=f"pk pk{i}",
               top_extra=f'<circle cx="{(x + 0.7) * MM:.1f}" cy="{(y + 0.7) * MM:.1f}" r="{6.5 * MM:.1f}" fill="url(#pglow)" style="color:{col}"/>')
    return levels


FPS = 24


def kf(name, prop, a, b, unit, dur, ease, n):
    steps = round(dur * FPS / n)
    assert abs(steps * n - dur * FPS) < 1e-6, (name, dur, n)
    rows = []
    for i in range(n + 1):
        t = i / n
        e = {"sine": (1 - math.cos(math.pi * t)) / 2, "in": t ** 2.2, "lin": t}[ease]
        rows.append(f"{t * 100:.3f}%{{{prop}:{a + (b - a) * e:.4f}{unit}}}")
    return f"@keyframes {name}{{{''.join(rows)}}}", f"steps({steps})"


def css(p, levels):
    lv = "".join(
        f".{c}{{animation:drop 1.5s cubic-bezier(.2,.9,.25,1) {0.35 + i * 0.22:.2f}s both}}" for i, c in enumerate(levels))
    k_yaw, s_yaw = kf("yaw", "--yaw", 16, 58, "deg", 17, "sine", 17)
    k_ex, s_ex = kf("ex", "--ex", 1, .55, "", 6, "sine", 12)
    pks = []
    for i, (dur, delay, n) in enumerate(((3.25, 2.25, 13), (3.75, 3.0, 15), (2.875, 3.875, 23), (4.25, 4.625, 17))):
        k, st = kf(f"pk{i}", "--pz", 0, 1, "", dur, "in", n)
        pks.append(f"{k}.pk{i}{{animation:pk{i} {dur}s {st} {delay}s infinite both}}")
    k_led, s_led = kf("halo", "opacity", .95, .35, "", 2.25, "sine", 9)
    pkcss = "\n".join(pks)
    return f"""
@font-face{{font-family:Mono;src:url(data:font/woff2;base64,{font('mono.woff2')}) format('woff2')}}
@font-face{{font-family:Grotesk;src:url(data:font/woff2;base64,{font('grotesk-medium.woff2')}) format('woff2')}}
@font-face{{font-family:GroteskBold;src:url(data:font/woff2;base64,{font('grotesk-bold.woff2')}) format('woff2')}}
@property --yaw{{syntax:'&lt;angle&gt;';inherits:true;initial-value:36deg}}
@property --ex{{syntax:'&lt;number&gt;';inherits:true;initial-value:.85}}
@property --pz{{syntax:'&lt;number&gt;';inherits:true;initial-value:0}}
@property --in{{syntax:'&lt;number&gt;';inherits:true;initial-value:1}}
.scene{{--pitch:31deg;--s:sin(var(--yaw));--c:cos(var(--yaw));--sp:sin(var(--pitch));--cp:cos(var(--pitch));
animation:yaw 17s {s_yaw} -4s infinite alternate,ex 6s {s_ex} 2.625s infinite alternate}}
{k_yaw}
{k_ex}
@keyframes drop{{from{{--in:0}}to{{--in:1}}}}
.o{{--zo:calc(var(--z0) + var(--ex) * var(--k) + (1 - var(--in)) * 220)}}
.slab{{opacity:var(--in)}}
.pk{{--zo:calc(var(--z0) + var(--pz) * (var(--ex) * 124 + 140));opacity:calc(min(1,var(--pz) * 6) * (1 - var(--pz)))}}
{pkcss}
.top{{transform:matrix(var(--c),calc(var(--s) * var(--sp)),calc(-1 * var(--s)),calc(var(--c) * var(--sp)),0,calc(-1 * (var(--zo) + var(--h)) * var(--cp)))}}
.fy{{transform:matrix(var(--c),calc(var(--s) * var(--sp)),0,var(--cp),calc(-1 * var(--y0) * var(--s)),calc(var(--y0) * var(--c) * var(--sp) - var(--zo) * var(--cp)))}}
.fx{{transform:matrix(calc(-1 * var(--s)),calc(var(--c) * var(--sp)),0,var(--cp),calc(var(--x0) * var(--c)),calc(var(--x0) * var(--s) * var(--sp) - var(--zo) * var(--cp)))}}
.shx{{fill:#000;opacity:calc(.5 - var(--s) * .5)}}
.shy{{fill:#000;opacity:calc(.42 - var(--c) * .42)}}
.slab .shx,.slab .shy{{opacity:0}}
{lv}
.trace{{fill:none;stroke:#2c3540;stroke-width:2.4;stroke-linejoin:round}}
.pulse{{fill:none;stroke:{p['glass']};stroke-width:2.4;stroke-linecap:round;stroke-dasharray:10 150;animation:flow 2.625s steps(63) infinite}}
.p1{{animation:flow 3.125s steps(75) -.708333s infinite}}.p2{{animation-delay:-1.5s;stroke:{p['amber']}}}.p3{{animation:flow 3.625s steps(87) -2.125s infinite}}
@keyframes flow{{from{{stroke-dashoffset:160}}to{{stroke-dashoffset:0}}}}
.ledhalo{{animation:halo 2.25s {s_led} infinite alternate}}
{k_led}
.cursor{{animation:blink 1.125s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.sheenband{{animation:sweep 2.4s cubic-bezier(.5,0,.3,1) 1.1s both}}
@keyframes sweep{{from{{transform:translateX(-420px)}}45%,to{{transform:translateX(520px)}}}}
.intro{{animation:rise 1.1s cubic-bezier(.2,.8,.2,1) both}}
.d1{{animation-delay:.15s}}.d2{{animation-delay:.3s}}.d3{{animation-delay:.45s}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
.orb{{animation:drift 14s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}}
.orb2{{animation-duration:19s;animation-direction:alternate-reverse}}
@keyframes drift{{from{{transform:translate(-30px,10px) scale(1)}}to{{transform:translate(40px,-20px) scale(1.15)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def build(theme, part):
    p = PALETTES[theme]
    sc = Scene()
    board(sc, p)
    levels = stack(sc, p)
    defs = f"""
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a6430"/><stop offset=".35" stop-color="#f3d58a"/><stop offset="1" stop-color="#8d7031"/></linearGradient>
<linearGradient id="brushed" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eef1f5"/><stop offset=".45" stop-color="#c3c9d2"/><stop offset=".55" stop-color="#dde2e8"/><stop offset="1" stop-color="#aeb5c0"/></linearGradient>
<radialGradient id="pglow"><stop offset="0" stop-color="currentColor" stop-opacity=".9"/><stop offset=".25" stop-color="currentColor" stop-opacity=".35"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></radialGradient>
<radialGradient id="ledglow"><stop offset="0" stop-color="#ffcf6a" stop-opacity=".9"/><stop offset=".3" stop-color="#ffb547" stop-opacity=".35"/><stop offset="1" stop-color="#ffb547" stop-opacity="0"/></radialGradient>
<radialGradient id="floor" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{p['shadow']}" stop-opacity=".55"/><stop offset="1" stop-color="{p['shadow']}" stop-opacity="0"/></radialGradient>
<radialGradient id="glowa" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{p['glow1']}"/><stop offset="1" stop-color="{p['glow1'][:7]}00"/></radialGradient>
<radialGradient id="glowb" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{p['glow2']}"/><stop offset="1" stop-color="{p['glow2'][:7]}00"/></radialGradient>
<linearGradient id="namefill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p['ink']}"/><stop offset="1" stop-color="color-mix(in oklab,{p['ink']} 78%,{p['glass2']})"/></linearGradient>
<linearGradient id="band" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="{p['glass']}" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{p['grid']}"/></pattern>
<clipPath id="stage"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<clipPath id="nameclip"><text x="44" y="240" font-family="GroteskBold" font-size="88" letter-spacing="-3.5">paulneja</text></clipPath>
"""
    for c, col, a in (("l0a", p["amber"], p["glass_top"]), ("l0b", p["glass"], p["glass_top"]), ("l1", p["glass"], p["glass_top"]),
                      ("l2", p["glass2"], p["glass_top"]), ("l3", p["glass"], p["glass_top"] * 0.9)):
        defs += (f'<linearGradient id="g_{c}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{col}" stop-opacity="{a * 2.4:.2f}"/>'
                 f'<stop offset=".55" stop-color="{col}" stop-opacity="{a:.2f}"/><stop offset="1" stop-color="{col}" stop-opacity="{a * 1.7:.2f}"/></linearGradient>')
    SPLIT = 396
    bg = f"""<rect width="{W}" height="{H}" fill="{p['bg0']}"/>
<rect width="{W}" height="{H}" fill="url(#dots)"/>
<ellipse cx="600" cy="230" rx="250" ry="190" fill="url(#glowa)"/>
<ellipse cx="700" cy="320" rx="220" ry="170" fill="url(#glowb)"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{p['grid']}"/>"""
    if part == "text":
        x0, w = 0, SPLIT
        content = f"""<g class="intro"><path d="M46 146h26" stroke="{p['glass']}" stroke-width="2.5"/>
{text(82, 150, "LINUX ON A MICROCONTROLLER", 12.5, p['dim'], extra=' letter-spacing="2.2"')}</g>
<g class="intro d1"><text x="44" y="240" font-family="GroteskBold" font-size="88" letter-spacing="-3.5" fill="url(#namefill)">paulneja</text>
<g clip-path="url(#nameclip)"><rect class="sheenband" x="0" y="158" width="150" height="100" fill="url(#band)" opacity=".55"/></g></g>
<g class="intro d2">{text(47, 284, "Kernels, boot chains and software", 19, p['ink'], "g")}
{text(47, 310, "for machines too small to run them.", 19, p['dim'], "g")}</g>"""
    else:
        x0, w = SPLIT, W - SPLIT
        content = f"""<ellipse cx="614" cy="418" rx="240" ry="48" fill="url(#floor)"/>
<g transform="translate(614 378)"><g class="scene">
{sc.render()}
</g></g>"""
    r = 18
    if part == "text":
        clip = f"M{r} 0H{SPLIT}V{H}H{r}A{r} {r} 0 0 1 0 {H - r}V{r}A{r} {r} 0 0 1 {r} 0Z"
    else:
        clip = f"M{SPLIT} 0H{W - r}A{r} {r} 0 0 1 {W} {r}V{H - r}A{r} {r} 0 0 1 {W - r} {H}H{SPLIT}Z"
    body = f'<clipPath id="part"><path d="{clip}"/></clipPath><g clip-path="url(#part)">{bg}{content}</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{H}" viewBox="{x0} 0 {w} {H}" role="img">'
            f'<title>paulneja</title><style>{css(p, levels)}</style><defs>{defs}</defs>{body}</svg>\n')


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(out, exist_ok=True)
    for t in PALETTES:
        for part in ("text", "scene"):
            with open(os.path.join(out, f"hero-{part}-{t}.svg"), "w") as f:
                f.write(build(t, part))

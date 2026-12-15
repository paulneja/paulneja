#!/usr/bin/env python3
import base64, datetime, io, json, math, os, sys, urllib.request

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = {k: os.path.join(HERE, "fonts", f) for k, f in (("r", "sans.ttf"), ("b", "sans-bold.ttf"))}
with open(os.path.join(HERE, "icons.json")) as fh:
    ICONS = json.load(fh)

W = 836
PROFILE = {
    "name": "paulneja",
    "tagline": "Kernels, boot chains and software for machines too small to run them.",
    "links": [
        ("mail", "Email", "mailto:paulnejacontacto@gmail.com"),
        ("discord", "Discord", "https://discord.com/users/1043524905116905482"),
        ("x", "X", "https://x.com/Paulnejadev"),
    ],
}
ABOUT = [
    ("m-memory", "Linux on chips that have no MMU"),
    ("m-terminal", "Kernels, drivers and boot chains"),
    ("m-smartphone", "Android and desktop apps with Material and glass"),
]
STACK = [
    ("Languages", [("s-c", "C"), ("s-rust", "Rust"), ("s-kotlin", "Kotlin"), ("s-python", "Python"), ("s-gnubash", "Bash")]),
    ("Tools", [("s-archlinux", "Arch Linux"), ("s-espressif", "ESP32"), ("s-qemu", "QEMU"), ("s-android", "Android"),
               ("s-docker", "Docker"), ("s-githubactions", "GitHub Actions"), ("s-git", "Git")]),
]
FEATURED = ("Linux-on-esp32-S3", "Linux on the ESP32-S3",
            "Real Linux on the chip's Xtensa cores, not emulated. WiFi, SSH, Bash and fork() without an MMU.")
CARDS = [
    ("linux-esp32s3", "The kernel tree behind it: platform code, drivers and NOMMU fork() for the S3."),
    ("Zevory-Linux", "Kernel, initramfs, boot and install backend for Zevory Linux."),
    ("Syscage", "Bare metal sandbox in plain Bash for watching untrusted Linux binaries run."),
    ("Quorvi-Launcher", "Android launcher with liquid glass, an optional AI agent and a real Unix terminal."),
    ("vitrilyr", "Synced Spotify lyrics as a glass overlay on Linux, for Wayland and X11."),
    ("Archdroid", "Arch Linux ARM on rooted Android, with a desktop, backups and mount controls."),
]
LANG = {"C": "#555555", "Kotlin": "#A97BFF", "Rust": "#DEA584", "Shell": "#89E051", "Python": "#3572A5"}
SPRING = "cubic-bezier(.34,1.45,.64,1)"
EMPH = "cubic-bezier(.05,.7,.1,1)"


# color: CIE LCh with L* as the M3 tone

def lch_rgb(L, C, h):
    def conv(C):
        a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
        fy = (L + 16) / 116
        fx, fz = fy + a / 500, fy - b / 200
        f = lambda t: t ** 3 if t ** 3 > 216 / 24389 else (116 * t - 16) / (24389 / 27)
        X, Y, Z = .95047 * f(fx), 1.0 * (fy ** 3 if L > 8 else L / (24389 / 27)), 1.08883 * f(fz)
        return (3.2404542 * X - 1.5371385 * Y - .4985314 * Z,
                -.969266 * X + 1.8760108 * Y + .041556 * Z,
                .0556434 * X - .2040259 * Y + 1.0572252 * Z)
    lo, hi = 0.0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if all(-1e-4 <= v <= 1.0001 for v in conv(mid)):
            lo = mid
        else:
            hi = mid
    g = lambda v: 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return "#" + "".join(f"{round(min(1, max(0, g(v))) * 255):02x}" for v in conv(lo))


def rgb_lch(r, g, b):
    lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    r, g, b = lin(r / 255), lin(g / 255), lin(b / 255)
    X = (.4124564 * r + .3575761 * g + .1804375 * b) / .95047
    Y = .2126729 * r + .7151522 * g + .072175 * b
    Z = (.0193339 * r + .119192 * g + .9503041 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    L = 116 * f(Y) - 16
    a, bb = 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def seed_hue(img):
    bins = [0.0] * 36
    sums = [[0.0, 0.0] for _ in bins]
    px = img.convert("RGB").resize((64, 64)).tobytes()
    for r, g, b in zip(px[0::3], px[1::3], px[2::3]):
        L, C, h = rgb_lch(r, g, b)
        if C < 14 or not 20 < L < 88:
            continue
        i = int(h // 10) % 36
        w = C * C
        bins[i] += w
        sums[i][0] += w * math.cos(math.radians(h))
        sums[i][1] += w * math.sin(math.radians(h))
    if not any(bins):
        return 290.0
    best = max(range(36), key=lambda i: bins[i - 1] + 2 * bins[i] + bins[(i + 1) % 36])
    x = sum(sums[j % 36][0] for j in (best - 1, best, best + 1))
    y = sum(sums[j % 36][1] for j in (best - 1, best, best + 1))
    return math.degrees(math.atan2(y, x)) % 360


def scheme(h):
    P = lambda t: lch_rgb(t, 44, h)
    S = lambda t: lch_rgb(t, 16, h)
    T = lambda t: lch_rgb(t, 30, (h + 60) % 360)
    N = lambda t: lch_rgb(t, 4, h)
    V = lambda t: lch_rgb(t, 9, h)
    light = dict(p=P(40), op=P(100), pc=P(90), opc=P(10), sx=S(40), sc=S(90), osc=S(10), t=T(40), tc=T(90), otc=T(10),
                 s0=N(96), s1=N(92), s2=N(89), on=N(10), onv=V(30), ol=V(50), olv=V(80))
    dark = dict(p=P(80), op=P(20), pc=P(30), opc=P(90), sx=S(80), sc=S(30), osc=S(90), t=T(80), tc=T(30), otc=T(90),
                s0=N(10), s1=N(15), s2=N(20), on=N(90), onv=V(80), ol=V(60), olv=V(30))
    return light, dark


# fonts, subset per file to the glyphs it uses

class Face:
    def __init__(self, path):
        self.path = path
        f = TTFont(path)
        self.upm = f["head"].unitsPerEm
        self.cmap = f.getBestCmap()
        self.hmtx = f["hmtx"]
        self.cache = {}

    def width(self, s, size):
        return sum(self.hmtx[self.cmap.get(ord(c), self.cmap[32])][0] for c in s) * size / self.upm

    def wrap(self, s, size, maxw):
        lines, cur = [], ""
        for word in s.split():
            t = f"{cur} {word}".strip()
            if cur and self.width(t, size) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = t
        return lines + [cur]

    def balance(self, s, size, maxw):
        n = len(self.wrap(s, size, maxw))
        lo, hi = 0.0, maxw
        while hi - lo > 1:
            mid = (lo + hi) / 2
            if len(self.wrap(s, size, mid)) > n:
                lo = mid
            else:
                hi = mid
        return self.wrap(s, size, hi)

    def woff(self, chars):
        key = "".join(sorted(chars))
        if key not in self.cache:
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "liga", "calt"]
            opts.name_IDs = []
            font = subset.load_font(self.path, opts)
            sub = subset.Subsetter(opts)
            sub.populate(text=key)
            sub.subset(font)
            buf = io.BytesIO()
            subset.save_font(font, buf, opts)
            self.cache[key] = base64.b64encode(buf.getvalue()).decode()
        return self.cache[key]


FACE = {k: Face(p) for k, p in FONTS.items()}
USED = {"r": set(), "b": set()}
PAL = None


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, cls, w="r", anchor="start", extra=""):
    USED[w].update(s)
    fam = "S" if w == "r" else "SB"
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" class="{cls}"{a}{extra}>{esc(s)}</text>'


def icon(name, cx, cy, size, cls):
    ic = ICONS[name]
    mx, my, vw, vh = map(float, ic["vb"].split())
    k = size / vw
    return (f'<path d="{ic["d"]}" class="{cls}" '
            f'transform="translate({cx - size / 2:.2f} {cy - size / 2:.2f}) scale({k:.5f}) translate({-mx} {-my})"/>')


# M3 shapes as polar curves, all sampled with the same point count so any two can morph

N = 64


def lobes(n, depth, k=1.0):
    return lambda t: (1 - depth) + depth * abs(math.cos(n * t / 2)) ** k


def squircle(m):
    peak = 2 ** (1 / m)
    return lambda t: 1 / (abs(math.cos(t)) ** m + abs(math.sin(t)) ** m) ** (1 / m) / peak


SHAPES = {
    "circle": lambda t: 1.0,
    "cookie9": lobes(9, .14, .9),
    "cookie12": lobes(12, .1, .8),
    "clover": lobes(4, .3, .6),
    "flower": lobes(8, .26, .6),
    "sunny": lobes(8, .09),
    "burst": lobes(10, .16, .5),
    "gem": lobes(5, .1, 1.4),
    "square": squircle(3.2),
}


def smooth(pts):
    n = len(pts)
    d = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return "".join(d) + "Z"


def shape(name, cx, cy, r):
    f = SHAPES[name]
    return smooth([(cx + r * f(t) * math.cos(t - math.pi / 2), cy + r * f(t) * math.sin(t - math.pi / 2))
                   for t in (2 * math.pi * i / N for i in range(N))])


def morph(names, cx, cy, r, hold=2.2, move=.9, offset=0.0):
    vals, times, splines = [], [], []
    total = len(names) * (hold + move)
    t = 0.0
    for n in names:
        p = shape(n, cx, cy, r)
        vals += [p, p]
        times += [t / total, (t + hold) / total]
        t += hold + move
        splines += ["0 0 1 1", ".3 0 0 1"]
    vals.append(shape(names[0], cx, cy, r))
    times.append(1.0)
    begin = f' begin="{-offset * total:.2f}s"' if offset else ""
    return (f'<animate attributeName="d" dur="{total:.2f}s" repeatCount="indefinite" calcMode="spline"{begin} '
            f'values="{";".join(vals)}" keyTimes="{";".join(f"{x:.4f}" for x in times)}" keySplines="{";".join(splines)}"/>')


def spin(cx, cy, dur, rev=False):
    a, b = (360, 0) if rev else (0, 360)
    return (f'<animateTransform attributeName="transform" type="rotate" from="{a} {cx} {cy}" to="{b} {cx} {cy}" '
            f'dur="{dur}s" repeatCount="indefinite"/>')


def blob(name, cx, cy, r, cls, dur=30, rev=False, names=None, offset=0.0, hold=2.4, move=1.0):
    m = morph(names, cx, cy, r, hold, move, offset) if names else ""
    return f'<path d="{shape(name, cx, cy, r)}" class="{cls}">{m}{spin(cx, cy, dur, rev)}</path>'


def badge(name, cx, cy, r, bg, fg, ico, dur=24, names=None, offset=0.0):
    return blob(name, cx, cy, r, bg, dur, False, names, offset) + icon(ico, cx, cy, r * 1.05, fg)


def doc(w, h, body, defs="", css=""):
    light, dark = PAL
    var = lambda p: "".join(f"--{k}:{v};" for k, v in p.items())
    cls = "".join(f".f-{k}{{fill:var(--{k})}}.s-{k}{{stroke:var(--{k})}}" for k in light)
    fonts = "".join(f"@font-face{{font-family:{fam};src:url(data:font/woff;base64,{FACE[k].woff(USED[k])})}}"
                    for k, fam in (("r", "S"), ("b", "SB")) if USED[k])
    for k in USED:
        USED[k] = set()
    style = (f"{fonts}svg{{{var(light)}}}@media (prefers-color-scheme:dark){{svg{{{var(dark)}}}}}{cls}"
             f".in{{animation:in .9s {EMPH} backwards}}"
             "@keyframes in{from{opacity:0;transform:translateY(16px)}}"
             f".pop{{transform-box:fill-box;transform-origin:center;animation:pop .7s {SPRING} backwards}}"
             "@keyframes pop{from{opacity:0;transform:scale(.4)}}"
             f"{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"<style>{style}</style><defs>{defs}</defs>{body}</svg>\n")


def delay(s):
    return f' style="animation-delay:{s:.2f}s"'


def rrect(x, y, w, h, tl, tr, br, bl, cls):
    return (f'<path class="{cls}" d="M{x + tl} {y}H{x + w - tr}Q{x + w} {y} {x + w} {y + tr}V{y + h - br}'
            f'Q{x + w} {y + h} {x + w - br} {y + h}H{x + bl}Q{x} {y + h} {x} {y + h - bl}V{y + tl}Q{x} {y} {x + tl} {y}Z"/>')


def head(y, title, ico, names):
    return (f'<g class="in">{badge(names[0], 52, y, 24, "f-pc", "f-opc", ico, 26, names)}'
            + text(90, y + 9, title, 26, "f-on", "b", extra=' letter-spacing="-.3"') + "</g>")


def star(cx, cy, s, cls):
    pts = []
    for i in range(10):
        r = s if i % 2 == 0 else s * .45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" class="{cls} {cls.replace("f-", "s-")}" stroke-linejoin="round" stroke-width="1.6"/>'


def wave_path(x0, x1, y, lam, amp):
    n = int((x1 - x0) / lam) + 3
    return f"M{x0 - lam} {y}" + "".join(
        f"Q{x0 - lam + (i + .25) * lam:.1f} {y - 2 * amp} {x0 - lam + (i + .5) * lam:.1f} {y}T{x0 - lam + (i + 1) * lam:.1f} {y}"
        for i in range(n))


# hero

def hero(avatar, langs):
    H = 300
    cx, cy, r = 150, 150, 100
    tx = 296
    name, tag = PROFILE["name"], PROFILE["tagline"]
    body = [f'<rect width="{W}" height="{H}" rx="32" class="f-s0"/>',
            f'<g clip-path="url(#hc)">',
            blob("clover", 790, 6, 150, "f-pc", 70, False, ["clover", "cookie9", "flower"], 0, 5, 1.8),
            blob("cookie12", 812, 262, 40, "f-sc", 20, True),
            blob("burst", 690, 340, 80, "f-tc", 46, True, ["burst", "sunny", "gem"], .4, 5, 1.8),
            "</g>",
            f'<g class="pop">{blob("cookie12", cx, cy, r + 16, "f-sc", 40)}'
            f'<g clip-path="url(#av)"><rect x="{cx - r - 2}" y="{cy - r - 2}" width="{2 * r + 4}" height="{2 * r + 4}" class="f-pc"/>'
            f'<image href="data:image/jpeg;base64,{avatar}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" preserveAspectRatio="xMidYMid slice"/></g></g>']
    x = tx
    for i, ch in enumerate(name):
        body.append(f'<g class="ch"{delay(.15 + i * .045)}>' + text(x, 122, ch, 64, "f-on", "b") + "</g>")
        x += FACE["b"].width(ch, 64) - 1.2
    lines = FACE["r"].balance(tag, 20, 420)
    for i, ln in enumerate(lines):
        body.append(f'<g class="in"{delay(.5 + i * .06)}>' + text(tx, 164 + i * 28, ln, 20, "f-onv") + "</g>")
    cy0 = 164 + (len(lines) - 1) * 28 + 30
    label = " · ".join(langs)
    cw = FACE["b"].width(label, 15) + 58
    body.append(f'<g class="in"{delay(.7)}><rect x="{tx}" y="{cy0}" width="{cw:.1f}" height="38" rx="12" class="f-sc"/>'
                + icon("m-code", tx + 22, cy0 + 19, 20, "f-osc") + text(tx + 40, cy0 + 24.5, label, 15, "f-osc", "b") + "</g>")
    defs = (f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="32"/></clipPath>'
            f'<clipPath id="av"><path d="{shape("cookie9", cx, cy, r)}">'
            f'{morph(["cookie9", "clover", "sunny", "flower", "square"], cx, cy, r, 2.6, 1.0)}{spin(cx, cy, 30, True)}</path></clipPath>')
    css = (f".ch{{animation:ch .8s {SPRING} backwards}}"
           "@keyframes ch{from{opacity:0;transform:translateY(34px)}}")
    return doc(W, H, "".join(body), defs, css)


# links bar: one rounded container cut into pieces so every button is its own link

def links():
    H = 88
    pieces = []
    for i, (kind, label, href) in enumerate(PROFILE["links"]):
        filled = i == 0
        bg, fg = ("p", "op") if filled else ("sc", "osc")
        ico = {"x": "s-x", "mail": "m-mail", "discord": "s-discord"}.get(kind, "m-language")
        bw = round(FACE["b"].width(label, 17) + 84)
        w = bw + 12
        body = (f'<rect width="{w}" height="{H}" class="f-s0"/>'
                f'<g class="pop"{delay(.1 + i * .08)}><rect x="6" y="16" width="{bw}" height="56" rx="28" class="f-{bg}"/>'
                + icon(ico, 6 + 34, 44, 18 if kind == "x" else (20 if kind == "discord" else 22), f"f-{fg}")
                + text(6 + 56, 50, label, 17, f"f-{fg}", "b") + "</g>")
        pieces.append((f"link-{kind}", doc(w, H, body), w, href, label))
    side = (W - sum(p[2] for p in pieces)) / 2
    left = doc(side, H, f'<rect width="{side + 60}" height="{H}" rx="28" class="f-s0"/>')
    right = doc(side, H, f'<rect x="-60" width="{side + 60}" height="{H}" rx="28" class="f-s0"/>')
    return [("links-l", left, side, None, "")] + pieces + [("links-r", right, side, None, "")]


# about

def about():
    rows = len(ABOUT)
    H = 104 + rows * 60 + 24
    body = [f'<rect width="{W}" height="{H}" rx="32" class="f-s0"/>', head(52, "About me", "m-person", ["cookie9", "sunny", "clover"])]
    for i, (ico, label) in enumerate(ABOUT):
        y = 100 + i * 60
        top = 22 if i == 0 else 6
        bot = 22 if i == rows - 1 else 6
        body.append(f'<g class="row"{delay(.2 + i * .09)}>' + rrect(28, y, W - 56, 56, top, top, bot, bot, "f-s1")
                    + f'<circle cx="64" cy="{y + 28}" r="18" class="f-sc"/>' + icon(ico, 64, y + 28, 20, "f-osc")
                    + text(98, y + 34, label, 18, "f-on") + "</g>")
    css = f".row{{animation:row .8s {EMPH} backwards}}@keyframes row{{from{{opacity:0;transform:translateX(-24px)}}}}"
    return doc(W, H, "".join(body), css=css)


# projects: header, featured, card rows and a bottom piece, stacked without gaps

def projects(repos):
    out = []
    H = 92
    out.append(("projects-top", doc(W, H, f'<rect width="{W}" height="{H + 60}" rx="32" class="f-s0"/>'
                                    + head(52, "Projects", "m-deployed_code", ["gem", "cookie12", "square"])), W, None, ""))
    repo = repos.get(FEATURED[0], {})
    FH = 214
    x0, cw = 24, W - 48
    body = [f'<rect width="{W}" height="{FH + 12}" class="f-s0"/>',
            f'<clipPath id="fc"><rect x="{x0}" width="{cw}" height="{FH}" rx="28"/></clipPath>',
            f'<g class="in"><rect x="{x0}" width="{cw}" height="{FH}" rx="28" class="f-pc"/><g clip-path="url(#fc)">']
    bx, by = x0 + cw - 112, FH / 2
    body.append(blob("cookie12", bx, by, 96, "f-p", 50))
    body.append(blob("flower", bx - 104, by + 66, 20, "f-tc", 16, True, ["flower", "clover", "gem", "sunny"], .3))
    pins = "".join(
        f'<rect x="{bx - 34 + k * 22 - 3}" y="{by - 52}" width="6" height="14" rx="3" class="f-op"/>'
        f'<rect x="{bx - 34 + k * 22 - 3}" y="{by + 38}" width="6" height="14" rx="3" class="f-op"/>'
        f'<rect x="{bx - 52}" y="{by - 34 + k * 22 - 3}" width="14" height="6" rx="3" class="f-op"/>'
        f'<rect x="{bx + 38}" y="{by - 34 + k * 22 - 3}" width="14" height="6" rx="3" class="f-op"/>' for k in range(4))
    body.append(f'<g>{pins}<rect x="{bx - 40}" y="{by - 40}" width="80" height="80" rx="16" class="f-op"/>'
                + text(bx, by + 10, "S3", 28, "f-p", "b", "middle") + "</g></g>")
    body.append(text(x0 + 32, 66, FEATURED[1], 32, "f-opc", "b", extra=' letter-spacing="-.4"'))
    for i, ln in enumerate(FACE["r"].balance(FEATURED[2], 17, 500)):
        body.append(text(x0 + 32, 100 + i * 24, ln, 17, "f-opc", extra=' opacity=".82"'))
    x = x0 + 32
    for lead, label in (("star", str(repo.get("stars", 0))), (repo.get("language"), repo.get("language"))):
        if not label:
            continue
        tw = FACE["r"].width(label, 14) + 42
        body.append(f'<rect x="{x}" y="150" width="{tw:.1f}" height="32" rx="10" class="f-op"/>')
        body.append(star(x + 18, 166, 6.2, "f-opc") if lead == "star" else
                    f'<circle cx="{x + 17}" cy="166" r="5" fill="{LANG.get(lead, "#888")}" class="s-opc" stroke-opacity=".3"/>')
        body.append(text(x + 30, 171, label, 14, "f-opc"))
        x += tw + 8
    body.append("</g>")
    out.append(("featured", doc(W, FH + 12, "".join(body)), W, f"https://github.com/paulneja/{FEATURED[0]}", f"{FEATURED[1]}. {FEATURED[2]}"))
    for i, (name, desc) in enumerate(CARDS):
        out.append((f"card-{name.lower()}", card(i, name, desc, repos.get(name, {}), i >= len(CARDS) - 2), W / 2,
                    f"https://github.com/paulneja/{name}", f"{name}. {desc}"))
    out.append(("projects-bottom", doc(W, 32, f'<rect y="-60" width="{W}" height="92" rx="32" class="f-s0"/>'), W, None, ""))
    return out


ROLES = [("pc", "opc"), ("sc", "osc"), ("tc", "otc")]
SETS = [["cookie9", "clover", "sunny"], ["gem", "flower", "square"], ["burst", "cookie12", "clover"],
        ["square", "cookie9", "flower"], ["flower", "sunny", "gem"], ["clover", "burst", "cookie9"]]


def card(i, name, desc, repo, last=False):
    w, ch = W // 2, 156
    H = ch if last else ch + 12
    left = i % 2 == 0
    x0 = 24 if left else 6
    cw = w - 30
    bg, fg = ROLES[i % 3]
    cx, cy, r = x0 + 44, 46, 25
    body = [f'<rect width="{w}" height="{H}" class="f-s0"/>',
            f'<g class="in"{delay(.1 + i * .07)}>',
            f'<rect x="{x0}" width="{cw}" height="{ch}" rx="24" class="f-s1"/>',
            blob(SETS[i][0], cx, cy, r, f"f-{bg}", 24 + i * 3, i % 2 == 1, SETS[i], i / 6),
            text(cx, cy + 7, name[0].upper(), 20, f"f-{fg}", "b", "middle"),
            text(x0 + 84, 43, name, 20, "f-on", "b", extra=' letter-spacing="-.2"')]
    x = x0 + 84
    if repo.get("language"):
        body.append(f'<circle cx="{x + 5}" cy="60" r="5" fill="{LANG.get(repo["language"], "#888")}" class="s-onv" stroke-opacity=".3"/>'
                    + text(x + 15, 65, repo["language"], 14, "f-onv"))
        x += 15 + FACE["r"].width(repo["language"], 14) + 16
    body.append(star(x + 6, 60, 6.2, "f-onv") + text(x + 17, 65, str(repo.get("stars", 0)), 14, "f-onv"))
    for j, ln in enumerate(FACE["r"].balance(desc, 15, cw - 44)[:2]):
        body.append(text(x0 + 22, 106 + j * 22, ln, 15, "f-onv"))
    body.append("</g>")
    return doc(w, H, "".join(body))


# tech stack

def stack():
    body, y = [], 100
    k = 0
    for label, items in STACK:
        body.append(f'<g class="in"{delay(.15)}>' + text(30, y + 12, label.upper(), 12, "f-onv", "b", extra=' letter-spacing="1.6"') + "</g>")
        y += 26
        x = 28
        for ico, name in items:
            cw = FACE["r"].width(name, 16) + 62
            if x + cw > W - 28:
                x, y = 28, y + 52
            body.append(f'<g class="pop"{delay(.2 + k * .05)}><rect x="{x + .75}" y="{y + .75}" width="{cw - 1.5:.1f}" height="42.5" rx="14" '
                        f'class="f-s1 s-olv" stroke-width="1.5"/>' + icon(ico, x + 24, y + 22, 20, "f-p")
                        + text(x + 44, y + 27.5, name, 16, "f-on") + "</g>")
            x += cw + 10
            k += 1
        y += 66
    H = y + 6
    return doc(W, H, f'<rect width="{W}" height="{H}" rx="32" class="f-s0"/>'
               + head(52, "Tech stack", "m-code", ["sunny", "gem", "burst"]) + "".join(body))


# activity

def odometer(x, y, value, size, cls, d0, anchor="start"):
    s = f"{value:,}"
    lh = size * 1.2
    widths = [FACE["b"].width(c, size) for c in s]
    total = sum(widths)
    if anchor == "middle":
        x -= total / 2
    out = [f'<g clip-path="url(#od{x:.0f}{y:.0f})">']
    clip = f'<clipPath id="od{x:.0f}{y:.0f}"><rect x="{x - 2}" y="{y - size}" width="{total + 4}" height="{size * 1.3}"/></clipPath>'
    cx = x
    digits = [c for c in s if c.isdigit()]
    di = 0
    for c, w in zip(s, widths):
        if not c.isdigit():
            out.append(text(cx, y, c, size, cls, "b"))
        else:
            d = int(c)
            stop = (10 + d) * lh
            col = "".join(text(cx + w / 2, y + j * lh, str(j % 10), size, cls, "b", "middle") for j in range(10 + d + 1))
            out.append(f'<g class="od" style="transform:translateY(-{stop:.1f}px);animation-delay:{d0 + (len(digits) - di) * .08:.2f}s">{col}</g>')
            di += 1
        cx += w
    return "".join(out) + "</g>", clip


def streaks(days, today):
    days = [(d, c) for d, c in days if d <= today]
    cur = 0
    seq = days[:-1] if days and days[-1][1] == 0 else days
    for _, c in reversed(seq):
        if c == 0:
            break
        cur += 1
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    return cur, best


def lang_share(repos, login):
    share = {}
    for name, r in repos.items():
        if name.lower() == login.lower() or name.endswith(".github.io"):
            continue
        tot = sum(r["languages"].values())
        for l, v in r["languages"].items():
            share[l] = share.get(l, 0) + v / tot if tot else 0
    tot = sum(share.values()) or 1
    top = sorted(share.items(), key=lambda kv: -kv[1])
    main = [(l, v / tot) for l, v in top[:4]]
    rest = 1 - sum(v for _, v in main)
    return main + ([("Other", rest)] if rest > .005 else [])


def activity(data):
    today = data["today"]
    days = [d for w in data["weeks"] for d in w]
    cur, best = streaks(days, today)
    stars = sum(r["stars"] for r in data["repos"].values())
    tiles = [("m-star", stars, "Stars earned"), ("m-commit", data["contributions"], "Contributions in a year"),
             ("m-book", data["public_repos"], "Public repos"), ("m-group", data["followers"], "Followers")]
    body, clips = [], []
    for i, (ico, val, label) in enumerate(tiles):
        tx, ty = 28 + (i % 2) * 212, 96 + (i // 2) * 112
        num, clip = odometer(tx + 68, ty + 50, val, 32, "f-on", .3 + i * .1)
        clips.append(clip)
        body.append(f'<g class="in"{delay(.15 + i * .07)}><rect x="{tx}" y="{ty}" width="200" height="100" rx="22" class="f-s1"/>'
                    + badge(["burst", "cookie9", "gem", "flower"][i], tx + 36, ty + 38, 20, "f-pc", "f-opc", ico, 18 + i * 4)
                    + num + text(tx + 18, ty + 84, label, 14, "f-onv") + "</g>")
    gx, gy, cs, gap = 466, 96, 42, 8
    body.append(text(gx, gy + 14, "Last 21 days", 16, "f-on", "b"))
    for j, wd in enumerate("SMTWTFS"):
        body.append(text(gx + j * (cs + gap) + cs / 2, gy + 42, wd, 13, "f-onv", "b", "middle"))
    weeks = data["weeks"][-3:]
    peak = max([c for w in weeks for _, c in w] + [1])
    k = 0
    for row, week in enumerate(weeks):
        for d, c in week:
            col = datetime.date.fromisoformat(d).isoweekday() % 7
            x, y = gx + col * (cs + gap), gy + 54 + row * (cs + gap)
            if d > today:
                continue
            lvl = 0 if c == 0 else min(4, 1 + int(3 * c / peak))
            fill = "f-s2" if lvl == 0 else "f-p"
            op = ["", ' fill-opacity=".38"', ' fill-opacity=".58"', ' fill-opacity=".8"', ""][lvl]
            fg = "f-op" if lvl >= 3 else "f-on"
            ring = (f'<rect x="{x - 3}" y="{y - 3}" width="{cs + 6}" height="{cs + 6}" rx="17" fill="none" class="s-p today" stroke-width="2.5"/>'
                    if d == today else "")
            body.append(f'<g class="pop"{delay(.3 + k * .03)}><rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="14" class="{fill}"{op}/>'
                        + text(x + cs / 2, y + cs / 2 + 5, str(int(d[8:])), 14, fg, "b", "middle") + ring + "</g>")
            k += 1
    ly = 336
    langs = lang_share(data["repos"], data["login"])
    body.append(f'<g class="in"{delay(.4)}>' + text(30, ly, "Languages across my repositories", 16, "f-on", "b") + "</g>")
    cols = ["f-p", "f-t", "f-sx", "f-ol", "f-olv"]
    x, bw = 28, W - 56 - 6 * (len(langs) - 1)
    lx = 28
    for i, (l, v) in enumerate(langs):
        w = max(8, bw * v)
        body.append(f'<rect x="{x:.1f}" y="{ly + 18}" width="{w:.1f}" height="14" rx="7" class="{cols[i]} bar"{delay(.5 + i * .08)}/>')
        x += w + 6
        lab = f"{l} {v * 100:.1f}%"
        body.append(f'<g class="in"{delay(.6 + i * .08)}><circle cx="{lx + 5}" cy="{ly + 56}" r="5" class="{cols[i]}"/>'
                    + text(lx + 15, ly + 61, lab, 14, "f-onv") + "</g>")
        lx += 15 + FACE["r"].width(lab, 14) + 20
    sy = ly + 90
    frac = cur / best if best else 0
    rcx, rcy, R = 76, sy + 50, 30
    track = smooth([(rcx + R * math.cos(t), rcy + R * math.sin(t)) for t in (2 * math.pi * i / 48 for i in range(48))])
    pts = []
    steps = max(2, int(160 * frac))
    for i in range(steps + 1):
        t = 2 * math.pi * frac * i / steps - math.pi / 2
        rr = R + 2.6 * math.sin(12 * (t + math.pi / 2))
        pts.append(f"{rcx + rr * math.cos(t):.1f} {rcy + rr * math.sin(t):.1f}")
    prog = f'<path d="M{"L".join(pts)}" fill="none" class="s-p ring" stroke-width="5" stroke-linecap="round" pathLength="1"/>' if frac else ""
    unit = lambda n: "day" if n == 1 else "days"
    n1, c1 = odometer(124, sy + 52, cur, 34, "f-opc", .9)
    n2, c2 = odometer(124 + 396, sy + 52, best, 34, "f-on", 1.0)
    clips += [c1, c2]
    body.append(f'<g class="in"{delay(.7)}><rect x="28" y="{sy}" width="384" height="100" rx="22" class="f-pc"/>'
                f'<path d="{track}" fill="none" class="s-op" stroke-width="5" stroke-opacity=".7"/>{prog}'
                + icon("m-local_fire_department", rcx, rcy, 26, "f-p")
                + n1 + text(124 + FACE["b"].width(str(cur), 34) + 8, sy + 52, unit(cur), 16, "f-opc", "b")
                + text(124, sy + 78, "Current streak", 14, "f-opc", extra=' opacity=".8"') + "</g>")
    body.append(f'<g class="in"{delay(.78)}><rect x="424" y="{sy}" width="384" height="100" rx="22" class="f-s1"/>'
                + badge("burst", 76 + 396, rcy, 30, "f-sc", "f-osc", "m-emoji_events", 30)
                + n2 + text(124 + 396 + FACE["b"].width(str(best), 34) + 8, sy + 52, unit(best), 16, "f-on", "b")
                + text(124 + 396, sy + 78, "Longest in a year", 14, "f-onv") + "</g>")
    H = sy + 128
    css = (f".od{{animation:od 1.6s {EMPH} backwards}}@keyframes od{{from{{transform:translateY(0)}}}}"
           f".bar{{transform-box:fill-box;transform-origin:left;animation:bar 1.2s {EMPH} backwards}}@keyframes bar{{from{{transform:scaleX(0)}}}}"
           f".ring{{stroke-dasharray:1 1;animation:ring 1.8s {EMPH} 1s backwards}}@keyframes ring{{from{{stroke-dashoffset:1}}}}"
           ".today{animation:today 2.4s ease-in-out infinite}@keyframes today{50%{stroke-opacity:.25}}")
    return doc(W, H, f'<rect width="{W}" height="{H}" rx="32" class="f-s0"/>'
               + head(52, "Activity", "m-monitoring", ["clover", "gem", "cookie12"]) + "".join(body), "".join(clips), css)


def footer():
    H = 36
    lam = 30
    return doc(W, H, f'<g clip-path="url(#fw)"><path d="{wave_path(0, W, H / 2, lam, 4.5)}" fill="none" class="s-p" stroke-width="5" stroke-linecap="round">'
               f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{lam} 0" dur="1.4s" repeatCount="indefinite"/></path></g>',
               f'<clipPath id="fw"><rect x="4" width="{W - 8}" height="{H}"/></clipPath>')


def load_avatar(url):
    if url.startswith("http"):
        req = urllib.request.Request(url, headers={"User-Agent": "profile-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
    else:
        with open(url, "rb") as f:
            raw = f.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    buf = io.BytesIO()
    img.resize((220, 220), Image.LANCZOS).save(buf, "JPEG", quality=86, optimize=True)
    return img, base64.b64encode(buf.getvalue()).decode()


def top_langs(repos, n=4):
    count = {}
    for r in repos.values():
        if r.get("language"):
            count[r["language"]] = count.get(r["language"], 0) + 1
    return [l for l, _ in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def build(data):
    global PAL
    img, av = load_avatar(os.environ.get("AVATAR") or data["avatar"])
    PAL = scheme(seed_hue(img))
    data.setdefault("today", max(d for w in data["weeks"] for d, _ in w))
    parts = [[("hero", hero(av, top_langs(data["repos"])), W, None, f"{PROFILE['name']}. {PROFILE['tagline']}")],
             links(),
             [("about", about(), W, None, "About me. " + ". ".join(l for _, l in ABOUT))],
             projects(data["repos"]),
             [("stack", stack(), W, None, "Tech stack. " + ", ".join(n for _, items in STACK for _, n in items))],
             [("activity", activity(data), W, None, "Stars, contributions, the last 21 days, languages and streak")],
             [("footer", footer(), W, None, "")]]
    return parts


def main(data_path, out):
    with open(data_path) as f:
        data = json.load(f)
    os.makedirs(out, exist_ok=True)
    layout = []
    for group in build(data):
        row = []
        for name, svg, w, href, alt in group:
            with open(os.path.join(out, f"{name}.svg"), "w") as f:
                f.write(svg)
            row.append({"name": name, "width": round(w / W * 100, 3), "href": href, "alt": alt})
        layout.append(row)
    with open(os.path.join(out, "layout.json"), "w") as f:
        json.dump(layout, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data.json", sys.argv[2] if len(sys.argv) > 2 else "dist")

#!/usr/bin/env python3
import base64, io, json, math, os, sys, urllib.request

from fontTools.ttLib import TTFont
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = {k: os.path.join(HERE, "fonts", f) for k, f in (("r", "sans.ttf"), ("b", "sans-bold.ttf"))}

PROFILE = {
    "name": "paulneja",
    "tagline": "Kernels, boot chains and software for machines too small to run them.",
    "links": [
        ("email", "Email", "mailto:paulnejacontacto@gmail.com"),
        ("web", "Website", "https://paulnejaweb.duckdns.org/"),
        ("x", "X", "https://x.com/Paulnejadev"),
    ],
}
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


# color: CIE LCh with L* as the M3 tone

def lch_rgb(L, C, h):
    def conv(C):
        a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
        fy = (L + 16) / 116
        fx, fz = fy + a / 500, fy - b / 200
        f = lambda t: t ** 3 if t ** 3 > 216 / 24389 else (116 * t - 16) / (24389 / 27)
        X, Y, Z = .95047 * f(fx), 1.0 * (fy ** 3 if L > 8 else L / (24389 / 27)), 1.08883 * f(fz)
        lin = (3.2404542 * X - 1.5371385 * Y - .4985314 * Z,
               -.969266 * X + 1.8760108 * Y + .041556 * Z,
               .0556434 * X - .2040259 * Y + 1.0572252 * Z)
        return lin
    lo, hi = 0.0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if all(-1e-4 <= v <= 1.0001 for v in conv(mid)):
            lo = mid
        else:
            hi = mid
    rgb = conv(lo)
    g = lambda v: 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return "#" + "".join(f"{round(min(1, max(0, g(v))) * 255):02x}" for v in rgb)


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
    light = dict(p=P(40), op=P(100), pc=P(90), opc=P(10), sc=S(90), osc=S(10), tc=T(90), otc=T(10),
                 s0=N(96), s1=N(94), s2=N(92), on=N(10), onv=V(30), ol=V(50), olv=V(80))
    dark = dict(p=P(80), op=P(20), pc=P(30), opc=P(90), sc=S(30), osc=S(90), tc=T(30), otc=T(90),
                s0=N(10), s1=N(12), s2=N(17), on=N(90), onv=V(80), ol=V(60), olv=V(30))
    return light, dark


# fonts

class Face:
    def __init__(self, path):
        self.f = TTFont(path)
        self.upm = self.f["head"].unitsPerEm
        self.cmap = self.f.getBestCmap()
        self.hmtx = self.f["hmtx"]
        with open(path, "rb") as fh:
            self.b64 = base64.b64encode(fh.read()).decode()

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


FACE = {k: Face(p) for k, p in FONTS.items()}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, cls, w="r", anchor="start", extra=""):
    fam = "S" if w == "r" else "SB"
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" class="{cls}"{a}{extra}>{esc(s)}</text>'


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


def shape(name, cx, cy, r, rot=0.0):
    f = SHAPES[name]
    pts = []
    for i in range(N):
        t = 2 * math.pi * i / N
        rr = r * f(t)
        a = t + math.radians(rot) - math.pi / 2
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(N):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % N], pts[(i + 2) % N]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return "".join(d) + "Z"


def morph(names, cx, cy, r, hold=2.2, move=.9, offset=0.0):
    seq = names + names[:1]
    vals, times, splines = [], [], []
    total = len(names) * (hold + move)
    t = 0.0
    for i, n in enumerate(names):
        p = shape(n, cx, cy, r)
        vals += [p, p]
        times += [t / total, (t + hold) / total]
        t += hold + move
        splines += ["0 0 1 1", ".3 0 0 1"]
    vals.append(shape(seq[-1], cx, cy, r))
    times.append(1.0)
    begin = f' begin="{-offset * total:.2f}s"' if offset else ""
    return (f'<animate attributeName="d" dur="{total:.2f}s" repeatCount="indefinite" calcMode="spline"{begin} '
            f'values="{";".join(vals)}" keyTimes="{";".join(f"{x:.4f}" for x in times)}" keySplines="{";".join(splines)}"/>')


def spin(cx, cy, dur, rev=False):
    a, b = (360, 0) if rev else (0, 360)
    return (f'<animateTransform attributeName="transform" type="rotate" from="{a} {cx} {cy}" to="{b} {cx} {cy}" '
            f'dur="{dur}s" repeatCount="indefinite"/>')


def doc(w, h, pal, body, defs="", css=""):
    light, dark = pal
    var = lambda p: "".join(f"--{k}:{v};" for k, v in p.items())
    cls = "".join(f".f-{k}{{fill:var(--{k})}}.s-{k}{{stroke:var(--{k})}}" for k in light)
    style = (f"@font-face{{font-family:S;src:url(data:font/ttf;base64,{FACE['r'].b64})}}"
             f"@font-face{{font-family:SB;src:url(data:font/ttf;base64,{FACE['b'].b64})}}"
             f"svg{{{var(light)}}}@media (prefers-color-scheme:dark){{svg{{{var(dark)}}}}}{cls}"
             ".in{animation:in .8s cubic-bezier(.05,.7,.1,1) both}"
             "@keyframes in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
             f"{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"<style>{style}</style><defs>{defs}</defs>{body}</svg>\n")


def star(x, y, s, cls):
    pts = []
    for i in range(10):
        r = s if i % 2 == 0 else s * .45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{x + r * math.cos(a):.1f},{y + r * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" class="{cls}" stroke-linejoin="round" stroke-width="1.6" style="stroke:var(--{cls[2:]})"/>'


# assets

def header(pal, avatar):
    W, H = 836, 236
    cx, cy, r = 124, 118, 82
    name, tag = PROFILE["name"], PROFILE["tagline"]
    tx = 250
    lines = FACE["r"].balance(tag, 19, W - tx - 48)
    ty = 92 if len(lines) > 1 else 104
    body = [f'<rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="36" class="f-s0"/>',
            f'<g class="in"><path class="f-pc" d="{shape("cookie12", cx, cy, r + 14)}">{spin(cx, cy, 40)}</path>'
            f'<g clip-path="url(#av)"><rect x="{cx - r - 2}" y="{cy - r - 2}" width="{2 * r + 4}" height="{2 * r + 4}" class="f-pc"/>'
            f'<image href="data:image/jpeg;base64,{avatar}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" preserveAspectRatio="xMidYMid slice"/></g></g>',
            f'<g class="in" style="animation-delay:.12s">' + text(tx, ty, name, 54, "f-on", "b", extra=' letter-spacing="-1"')]
    for i, ln in enumerate(lines):
        body.append(text(tx, ty + 40 + i * 27, ln, 19, "f-onv"))
    body.append("</g>")
    wy = ty + 40 + (len(lines) - 1) * 27 + 38
    x0, x1 = tx, W - 48
    split = x0 + (x1 - x0) * .58
    lam, amp = 26, 3.6
    wave = f"M{x0 - lam} {wy}" + "".join(
        f"Q{x0 - lam + (i + .25) * lam:.1f} {wy - amp * 2} {x0 - lam + (i + .5) * lam:.1f} {wy}T{x0 - lam + (i + 1) * lam:.1f} {wy}"
        for i in range(int((split - x0) / lam) + 3))
    body.append(
        f'<g class="in" style="animation-delay:.24s">'
        f'<line x1="{split + 10}" y1="{wy}" x2="{x1}" y2="{wy}" class="s-sc" stroke-width="5" stroke-linecap="round"/>'
        f'<circle cx="{x1}" cy="{wy}" r="2.5" class="f-p"/>'
        f'<g clip-path="url(#wv)"><path d="{wave}" fill="none" class="s-p" stroke-width="5" stroke-linecap="round">'
        f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{lam} 0" dur="1.1s" repeatCount="indefinite"/></path></g></g>')
    defs = (f'<clipPath id="av"><path d="{shape("cookie9", cx, cy, r)}">{morph(["cookie9", "clover", "sunny", "flower", "square"], cx, cy, r, 2.6, 1.0)}'
            f'{spin(cx, cy, 30, True)}</path></clipPath>'
            f'<clipPath id="wv"><rect x="{x0 - 4}" y="{wy - 12}" width="0" height="24">'
            f'<animate attributeName="width" from="0" to="{split - x0 + 8}" dur="1.4s" begin=".3s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 0 0 1"/></rect></clipPath>')
    return doc(W, H, pal, "".join(body), defs)


ICONS = {
    "email": '<rect x="-9" y="-6.5" width="18" height="13" rx="2.5" fill="none" stroke-width="1.8" class="s-{c}"/><path d="M-8 -4.5 0 1.5 8 -4.5" fill="none" stroke-width="1.8" stroke-linejoin="round" class="s-{c}"/>',
    "web": '<circle r="8.5" fill="none" stroke-width="1.8" class="s-{c}"/><ellipse rx="3.8" ry="8.5" fill="none" stroke-width="1.6" class="s-{c}"/><path d="M-8.5 0H8.5" stroke-width="1.6" class="s-{c}"/>',
    "x": '<path d="M-7 -7 7 7M7 -7 -7 7" stroke-width="2.2" stroke-linecap="round" class="s-{c}"/>',
}


def button_width(label):
    return round(FACE["b"].width(label, 16) + 84)


def button(pal, kind, label, filled, i):
    size, w, h = 16, button_width(label), 60
    bg, fg = ("p", "op") if filled else ("sc", "osc")
    body = (f'<g class="in" style="animation-delay:{.36 + i * .08:.2f}s">'
            f'<rect x="4" y="6" width="{w - 8}" height="{h - 12}" rx="{(h - 12) / 2}" class="f-{bg}"/>'
            f'<g transform="translate({4 + 24 + 9} {h / 2})">{ICONS[kind].format(c=fg)}</g>'
            + text(4 + 24 + 18 + 10, h / 2 + 5.6, label, size, f"f-{fg}", "b") + "</g>")
    return doc(w, h, pal, body)


def chip(x, y, label, cls_bg, cls_fg, lead=None):
    tw = FACE["r"].width(label, 14)
    lw = 18 if lead else 0
    w = tw + 24 + lw
    out = f'<rect x="{x}" y="{y}" width="{w:.1f}" height="32" rx="10" class="{cls_bg}"/>'
    if lead == "star":
        out += star(x + 18, y + 16, 6.2, cls_fg)
    elif lead:
        out += f'<circle cx="{x + 17}" cy="{y + 16}" r="5" fill="{lead}" class="{cls_fg.replace("f-", "s-")}" stroke-opacity=".3"/>'
    return out + text(x + 12 + lw, y + 21, label, 14, cls_fg), w


def featured(pal, repo):
    W, H = 836, 216
    title, desc = FEATURED[1], FEATURED[2]
    body = [f'<clipPath id="card"><rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="36"/></clipPath>',
            f'<g class="in"><rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="36" class="f-pc"/>'
            f'<g clip-path="url(#card)">']
    bx, by = 714, 108
    body.append(f'<path d="{shape("cookie12", bx, by, 98)}" class="f-p">{spin(bx, by, 50)}</path>')
    body.append(f'<path d="{shape("flower", 612, 172, 20)}" class="f-tc">{morph(["flower", "clover", "gem", "sunny"], 612, 172, 20, 2.4, 1.0, .3)}{spin(612, 172, 16, True)}</path>')
    pins = "".join(
        f'<rect x="{bx - 34 + k * 22 - 3}" y="{by - 52}" width="6" height="14" rx="3" class="f-op"/>'
        f'<rect x="{bx - 34 + k * 22 - 3}" y="{by + 38}" width="6" height="14" rx="3" class="f-op"/>'
        f'<rect x="{bx - 52}" y="{by - 34 + k * 22 - 3}" width="14" height="6" rx="3" class="f-op"/>'
        f'<rect x="{bx + 38}" y="{by - 34 + k * 22 - 3}" width="14" height="6" rx="3" class="f-op"/>' for k in range(4))
    body.append(f'<g>{pins}<rect x="{bx - 40}" y="{by - 40}" width="80" height="80" rx="16" class="f-op"/>'
                + text(bx, by + 10, "S3", 28, "f-p", "b", "middle") + "</g>")
    body.append("</g>")
    body.append(text(40, 72, title, 32, "f-opc", "b", extra=' letter-spacing="-.4"'))
    for i, ln in enumerate(FACE["r"].balance(desc, 17, 500)):
        body.append(text(40, 106 + i * 24, ln, 17, "f-opc", extra=' opacity=".82"'))
    x = 40
    c, w = chip(x, 154, str(repo.get("stars", 0)), "f-op", "f-opc", "star")
    body.append(c)
    x += w + 8
    if repo.get("language"):
        c, w = chip(x, 154, repo["language"], "f-op", "f-opc", LANG.get(repo["language"], "#888"))
        body.append(c)
    body.append("</g>")
    return doc(W, H, pal, "".join(body))


ROLES = [("pc", "opc"), ("sc", "osc"), ("tc", "otc")]
SETS = [["cookie9", "clover", "sunny"], ["gem", "flower", "square"], ["burst", "cookie12", "clover"],
        ["square", "cookie9", "flower"], ["flower", "sunny", "gem"], ["clover", "burst", "cookie9"]]


def card(pal, i, name, desc, repo):
    W, H = 418, 172
    bg, fg = ROLES[i % 3]
    cx, cy, r = 50, 52, 25
    body = [f'<g class="in" style="animation-delay:{.1 + i * .07:.2f}s">',
            f'<rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="28" class="f-s1"/>',
            f'<path d="{shape(SETS[i][0], cx, cy, r)}" class="f-{bg}">{morph(SETS[i], cx, cy, r, 2.4, .9, i / 6)}{spin(cx, cy, 24 + i * 3, i % 2 == 1)}</path>',
            text(cx, cy + 7, name[0].upper(), 20, f"f-{fg}", "b", "middle"),
            text(90, 49, name, 20, "f-on", "b", extra=' letter-spacing="-.2"')]
    x = 90
    meta = []
    if repo.get("language"):
        meta.append(f'<circle cx="{x + 5}" cy="{66}" r="5" fill="{LANG.get(repo["language"], "#888")}" class="s-onv" stroke-opacity=".3"/>' + text(x + 15, 71, repo["language"], 14, "f-onv"))
        x += 15 + FACE["r"].width(repo["language"], 14) + 16
    meta.append(star(x + 6, 66, 6.2, "f-onv") + text(x + 17, 71, str(repo.get("stars", 0)), 14, "f-onv"))
    body += meta
    for j, ln in enumerate(FACE["r"].balance(desc, 15, W - 52)[:2]):
        body.append(text(26, 110 + j * 22, ln, 15, "f-onv"))
    body.append("</g>")
    return doc(W, H, pal, "".join(body))


def load_avatar(url):
    if url.startswith("http"):
        req = urllib.request.Request(url, headers={"User-Agent": "profile-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
    else:
        with open(url, "rb") as f:
            raw = f.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    small = img.resize((200, 200), Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, "JPEG", quality=86, optimize=True)
    return img, base64.b64encode(buf.getvalue()).decode()


def main(data_path, out):
    with open(data_path) as f:
        data = json.load(f)
    os.makedirs(out, exist_ok=True)
    img, av = load_avatar(os.environ.get("AVATAR") or data["avatar"])
    pal = scheme(seed_hue(img))
    repos = data["repos"]
    files = {"header.svg": header(pal, av), "featured.svg": featured(pal, repos.get(FEATURED[0], {}))}
    for i, (kind, label, _) in enumerate(PROFILE["links"]):
        files[f"link-{kind}.svg"] = button(pal, kind, label, i == 0, i)
    for i, (name, desc) in enumerate(CARDS):
        files[f"card-{name.lower()}.svg"] = card(pal, i, name, desc, repos.get(name, {}))
    for n, s in files.items():
        with open(os.path.join(out, n), "w") as f:
            f.write(s)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data.json", sys.argv[2] if len(sys.argv) > 2 else "dist")

"""Draws the ship at the top of the profile. One container per contribution today.

  python3 banner/draw.py                     reads the contribution graph (needs GITHUB_TOKEN)
  python3 banner/draw.py --demo 5 0 27 876   today, yesterday, last 7 days, last year

With banner/logo.svg or banner/logo.png present, the logo stands in for the employer's name.
Font: Hanken Grotesk, SIL Open Font License (OFL.txt).
"""
import argparse, base64, datetime as dt, hashlib, json, math, os, random, re, struct, urllib.request, zlib
from pathlib import Path

NAME, ROLE, EMPLOYER = "Akshay Voora", "AI intern at", "Matson"
FIELDS = "AI agents, backend and distributed systems"
# the strip along the bottom: label, colour of its tag, main line, small line
STRIP = (
    ("NOW", "#86BDB2", "Building AI agents at Matson", "on the automation team"),
    ("STUDYING", "#D996A8", "CS at Arizona State ’27", "4.0 GPA · AWS Cloud Practitioner"),
    ("STACK", "#9D8FDB", "TypeScript · Python · Rust", "AWS · Kafka · Postgres · Kubernetes · MCP"),
)
USER = "AkshayVoora"
PHOENIX = dt.timezone(dt.timedelta(hours=-7))  # no daylight saving in Arizona
EVENING = 18  # until then, a day with nothing yet shows yesterday's cargo
FULL = 16  # containers that fit on deck

HERE = Path(__file__).parent
WIDTHS = json.loads((HERE / "widths.json").read_text())


def counts():
    """Contributions today, yesterday, in the last 7 days and in the last year."""
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-ship"})
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    today = dt.datetime.now(PHOENIX).date()
    print("calendar ends:", sorted(days.items())[-4:])
    ago = lambda n: days.get((today - dt.timedelta(days=n)).isoformat(), 0)
    return ago(0), ago(1), sum(ago(n) for n in range(7)), sum(days.values())


def load(today, yesterday, hour):
    """How many containers, which face, and what the ship says."""
    if today == 0 and yesterday and hour < EVENING:
        return min(yesterday, FULL), "calm", f"{yesterday} yesterday. loading."
    if today == 0: return 1, "sad", "0 today. so empty."
    if today == 1: return 1, "sad", "just 1 today."
    if today < 6: return today, "calm", f"{today} today. loading."
    if today < FULL: return today, "happy", f"{today} today. heavy load!"
    return FULL, "happy", f"{today} today. full ship!"


def width(t, size, w):
    return sum(WIDTHS[str(w)][x] for x in t) * size - .01 * size * len(t)


def logo():
    """The logo as a data URI and its width divided by its height, or None."""
    png, svg = HERE / "logo.png", HERE / "logo.svg"
    if svg.exists():
        raw = svg.read_bytes(); head = raw.decode()
        box = re.search(r'viewBox="([^"]+)"', head)
        if box: w, h = map(float, re.split(r"[ ,]+", box[1].strip())[2:])
        else: w, h = (float(re.search(rf'<svg[^>]*\s{k}="([\d.]+)', head)[1]) for k in ("width", "height"))
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode(), w / h
    if png.exists():
        raw = png.read_bytes(); w, h = struct.unpack(">II", raw[16:24])
        return "data:image/png;base64," + base64.b64encode(raw).decode(), w / h
    return None


def grain(n=160):
    r = random.Random(3); rows = b""
    for _ in range(n):
        rows += b"\0"
        for _ in range(n):
            v = r.gauss(0, 1); rows += bytes([255 if v > 0 else 0, min(255, int(abs(v) * 15))])
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    p = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 4, 0, 0, 0)) + ch(b"IDAT", zlib.compress(rows, 9)) + ch(b"IEND", b"")
    return base64.b64encode(p).decode()

def cut(pts, r=6, seed=0, amp=.9):
    """Polygon with rounded corners, then a slightly wobbly scissor edge."""
    out, n = [], len(pts)
    for i in range(n):
        p0, p, p2 = pts[i-1], pts[i], pts[(i+1) % n]
        rr = p[2] if len(p) > 2 else r
        def tow(q):
            d = math.hypot(q[0]-p[0], q[1]-p[1]); k = min(rr, d/2)/d
            return p[0]+(q[0]-p[0])*k, p[1]+(q[1]-p[1])*k
        a, b = tow(p0), tow(p2)
        for t in range(9):
            t /= 8
            out.append(tuple((1-t)**2*a[j]+2*t*(1-t)*p[j]+t*t*b[j] for j in (0, 1)))
    dense = []
    for i, a in enumerate(out):
        b = out[(i+1) % len(out)]; d = math.hypot(b[0]-a[0], b[1]-a[1]); k = max(1, round(d/5))
        dense += [(a[0]+(b[0]-a[0])*j/k, a[1]+(b[1]-a[1])*j/k) for j in range(k)]
    rnd = random.Random(seed)
    q = [(x+rnd.uniform(-amp, amp)*.6, y+rnd.uniform(-amp, amp)*.6) for x, y in dense]
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z"

def box(x, y, w, h, r=4, seed=0, amp=.9):
    return cut([(x, y), (x+w, y), (x+w, y+h), (x, y+h)], r, seed, amp)

TEAL, PINK, LAV, BUTTER, CREAM, INK = "#86BDB2", "#D996A8", "#9D8FDB", "#E3C27E", "#EDE8DC", "#14161A"

# deck slots (column, tier) in loading order
SLOTS = [(c, t) for t in range(4) for c in ((1, 2, 0, 3) if t == 0 else (2, 1, 3, 0))]

def face(mood):
    eye = lambda x: f'<ellipse cx="{x}" cy="-13" rx="6.4" ry="{5.6 if mood != "sad" else 4.8}" fill="{INK}"/>'
    s = f'<g class="look"><g class="blink">{eye(-90)}{eye(-46)}</g>'
    line = f'fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"'
    if mood == "sad":
        s += f'<path d="M-99 -21L-87 -25M-37 -21L-49 -25M-76 3Q-68 -6 -60 3" {line}/>'
        s += f'<path class="tear" d="M-44 -4q-4.5 6 0 8.500q4.500 -2.500 0 -8.500z" fill="#DDF0FF"/>'
    elif mood == "calm": s += f'<path d="M-75 -4Q-68 2 -61 -4" {line}/>'
    else: s += f'<path d="M-79 -6Q-68 -3 -57 -6Q-59 7 -68 7Q-77 7 -79 -6Z" fill="{INK}"/><path d="M-73 4Q-68 0 -63 4Q-68 8 -73 4Z" fill="{PINK}"/>'
    return s + "</g>"

def ship(n, mood):
    s = []
    P = lambda d, fill, extra="": s.append(f'<path d="{d}" fill="{fill}" {extra}/>')
    # smoke, funnel, bridge
    for i in range(3):
        s.append(f'<circle class="puff" style="animation-delay:{-i*1.5}s" cx="110" cy="-128" r="{8}" fill="{CREAM}"/>')
    P(box(97, -120, 25, 32, 4, 1), PINK); P(box(97, -111, 25, 7, 1, 2, .5), CREAM)
    P(box(80, -92, 50, 62, 7, 3), CREAM); P(box(73, -96, 64, 11, 5, 4), LAV)
    for i in range(3): P(box(86+i*14.5, -77, 9.5, 10, 2.5, 5+i, .4), "#2B3A4A")
    P(box(86, -58, 38, 4, 2, 9, .4), "#cfc8b8")
    # cargo
    paint = (TEAL, PINK, BUTTER, LAV, CREAM)
    for i, (c, t) in enumerate(SLOTS[:n]):
        x, y = -92+c*41.5, -53-t*20
        s.append(f'<g class="box" style="animation-delay:{1.5+i*.09:.2f}s">')
        P(box(x, y, 39.5, 18.5, 2.5, 20+c*4+t, .7), paint[(c*2+t) % 5])
        s.append('<path d="' + "".join(f"M{x+7+j*6.4:.1f} {y+4}v10.5" for j in range(5)) + f'" stroke="{INK}" stroke-opacity=".2" stroke-width="1.6" stroke-linecap="round"/></g>')
    # hull
    hull = [(-150, -56, 7), (-104, -36, 26), (138, -36, 7), (126, 46, 24), (-96, 46, 44)]
    d = cut(hull, 6, 90)
    s.append(f'<path d="{d}" fill="{TEAL}"/><path d="{d}" fill="url(#hull)"/>')
    s.append(f'<g clip-path="url(#hc)"><path d="{box(-170, 10, 330, 50, 2, 77)}" fill="{PINK}"/></g>')
    # face
    s.append(face(mood))
    for i in range(3): s.append(f'<circle cx="{40+i*26}" cy="-13" r="5.5" fill="#2F5F63"/><circle cx="{39+i*26}" cy="-14" r="3.2" fill="#F2D9A0"/>')
    return "".join(s), d

def wave(w, y, amp, period, bottom, fill, cls, phase=0):
    pts = []
    x = -period
    while x <= w+period:
        a = 2*math.pi*x/period
        pts.append(f"{x:.0f} {y+amp*math.sin(a+phase)+amp*.3*math.sin(3*a+phase*2):.1f}"); x += 6
    return f'<path class="{cls}" d="M{"L".join(pts)}L{w+period} {bottom}L{-period} {bottom}Z" fill="{fill}"/>'

def strip(top, phone):
    out = [f'<path d="M{28 if phone else 46} {top+2}H{372 if phone else 784}" stroke="{CREAM}" stroke-opacity=".22" stroke-width="1.5" stroke-dasharray="2 7" stroke-linecap="round"/>']
    for i, (label, colour, main, small) in enumerate(STRIP):
        x, y = (28, top + 16 + i * 74) if phone else ((46, 336, 558)[i], top + 16)
        out.append(f'<path d="{box(x, y, width(label, 11, 700) + len(label) * .9 + 16, 18, 4, 60 + i, .7)}" fill="{colour}"/>'
                   f'<text x="{x+8}" y="{y+13}" font-size="11" font-weight="700" fill="{INK}" style="letter-spacing:.07em">{label}</text>'
                   f'<text x="{x}" y="{y+39}" font-size="15" font-weight="700" fill="{CREAM}">{main}</text>'
                   f'<text x="{x}" y="{y+57}" font-size="12.5" fill="#A9B4BC">{small}</text>')
    return "".join(out)


def card(phone, today, yesterday, week, year, hour):
    n, mood, BUBBLE = load(today, yesterday, hour)
    TOTALS = f"{week:,} containers this week · {year:,} in the last year"
    W, H = (400, 462) if phone else (830, 260)
    scene, H = H - (20 if phone else 0), H - (20 if phone else 0) + (240 if phone else 94)
    sx, sy, sc = (200, 362, .94) if phone else (630, 192, .97)
    tx = 28 if phone else 46
    ny, ns = (74, 44) if phone else (106, 50)
    rs, fs = (18, 14.5) if phone else (18, 15.5)
    ry = ny + (42 if phone else 40); fy = ry + 32
    mark = logo(); mh = 19; mw = mh * mark[1] if mark else 0
    cw = mw or width(EMPLOYER, rs, 700); cx = tx + width(ROLE, rs, 400) + 14
    bs = 14.5; bw = width(BUBBLE, bs, 700) + 32
    bx, by = (sx-150, sy-170) if phone else (sx-168, sy-158)
    sh, hd = ship(n, mood)
    alt = f"{NAME}. {ROLE} {EMPLOYER}. {FIELDS}. Now: {STRIP[0][2]}, {STRIP[0][3]}. Studying: {STRIP[1][2]}, {STRIP[1][3]}. Stack: {STRIP[2][2]} · {STRIP[2][3]}. A small cargo ship with a {mood} face carries {n} container{'s' if n > 1 else ''} and says: {BUBBLE} {TOTALS}."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{alt}"><style>
@font-face{{font-family:HG;font-weight:400 700;src:url(data:font/woff2;base64,{F}) format('woff2')}}
text{{font-family:HG,ui-sans-serif,system-ui,sans-serif;letter-spacing:-.01em}}
.sail{{animation:sail 1.9s both cubic-bezier(.2,.7,.25,1)}}@keyframes sail{{from{{transform:translateX(420px)}}}}
.bob{{animation:bob 3.4s infinite alternate ease-in-out}}@keyframes bob{{from{{transform:translateY(-3px) rotate(-1.3deg)}}to{{transform:translateY(3px) rotate(1.1deg)}}}}
.box{{animation:drop .5s both cubic-bezier(.3,1.35,.5,1)}}@keyframes drop{{from{{transform:translateY(-46px);opacity:0}}}}
.puff{{transform-box:fill-box;transform-origin:center;animation:puff 4.5s infinite linear}}@keyframes puff{{0%{{transform:scale(.35);opacity:0}}15%{{opacity:.5}}100%{{transform:translate(34px,-40px) scale(1.7);opacity:0}}}}
.blink{{transform-box:fill-box;transform-origin:center;animation:blink 7s infinite}}@keyframes blink{{0%,41%,45%,88%,92%,96%,100%{{transform:scaleY(1)}}43%,90%,94%{{transform:scaleY(.08)}}}}
.tear{{animation:tear 3.2s 3s infinite both ease-in}}@keyframes tear{{0%{{transform:translateY(-3px);opacity:0}}20%{{opacity:1}}70%{{transform:translateY(9px);opacity:1}}85%,100%{{transform:translateY(13px);opacity:0}}}}
.look{{animation:look 11s infinite ease-in-out}}@keyframes look{{0%,20%,52%,70%,94%,100%{{transform:none}}25%,47%{{transform:translate(-5px,-2px)}}75%,89%{{transform:translate(4px,1.5px)}}}}
.say{{transform-box:fill-box;transform-origin:80% 100%;animation:say .5s 2.8s both cubic-bezier(.3,1.6,.5,1)}}@keyframes say{{from{{transform:scale(.5);opacity:0}}}}
.w1{{animation:w1 13s infinite linear}}.w2{{animation:w2 9s infinite linear}}.w3{{animation:w3 6.5s infinite linear}}
@keyframes w1{{to{{transform:translateX(150px)}}}}@keyframes w2{{to{{transform:translateX(120px)}}}}@keyframes w3{{to{{transform:translateX(100px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.puff{{opacity:0}}}}
</style><defs><clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath><clipPath id="hc"><path d="{hd}"/></clipPath>
<linearGradient id="hull" x1="0" y1="0" x2="1" y2=".5"><stop stop-color="#F6EFD6" stop-opacity=".5"/><stop offset=".3" stop-color="#F6EFD6" stop-opacity="0"/><stop offset="1" stop-color="#2F6F74" stop-opacity=".6"/></linearGradient>
<radialGradient id="g1"><stop stop-color="#3E6F70" stop-opacity=".62"/><stop offset="1" stop-color="#3E6F70" stop-opacity="0"/></radialGradient>
<radialGradient id="g2"><stop stop-color="#5D4480" stop-opacity=".55"/><stop offset="1" stop-color="#5D4480" stop-opacity="0"/></radialGradient>
<radialGradient id="g3"><stop stop-color="#34497F" stop-opacity=".6"/><stop offset="1" stop-color="#34497F" stop-opacity="0"/></radialGradient>
<pattern id="grain" width="80" height="80" patternUnits="userSpaceOnUse"><image width="80" height="80" href="data:image/png;base64,{G}"/></pattern></defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="#131314"/>
<ellipse cx="{W*.97}" cy="{H*.05}" rx="230" ry="170" fill="url(#g2)"/><ellipse cx="{sx+30}" cy="{sy-60}" rx="260" ry="170" fill="url(#g1)"/><ellipse cx="{sx-190}" cy="{H}" rx="250" ry="130" fill="url(#g3)"/>
{wave(W, sy+13, 3.6, 150, H, "#1F3A4B", "w1")}
<g class="sail"><g transform="translate({sx} {sy}) scale({sc})"><g class="bob">{sh}</g></g></g>
{wave(W, sy+27, 3.6, 120, H, "#1B3040", "w2", 1.4)}{wave(W, sy+41, 3, 100, H, "#15222F", "w3", 2.6)}
<g class="say"><path d="{box(bx, by, bw, 31, 15, 41, 1)}" fill="{TEAL}"/><path d="M{bx+bw-46} {by+28}l15 0l-1 13z" fill="{TEAL}"/><text x="{bx+bw/2}" y="{by+20.7}" text-anchor="middle" font-size="{bs}" font-weight="700" fill="{INK}">{BUBBLE}</text></g>
<text x="{tx-2}" y="{ny}" font-size="{ns}" font-weight="700" fill="{CREAM}" style="letter-spacing:-.025em">{NAME}</text>
<text x="{tx}" y="{ry}" font-size="{rs}" fill="{CREAM}">{ROLE}</text>
<path d="{box(cx-3, ry-19, cw+22, 27, 6, 8, .9)}" fill="{'#FBFAF6' if mark else '#24386B'}"/>{f'<image x="{cx+8}" y="{ry-15}" width="{mw:.1f}" height="{mh}" href="{mark[0]}"/>' if mark else f'<text x="{cx+8}" y="{ry}" font-size="{rs}" font-weight="700" fill="#EAF0FF">{EMPLOYER}</text>'}
<text x="{tx}" y="{fy}" font-size="{fs}" fill="#A09D97">{FIELDS}</text>
<text x="{sx if phone else sx+4}" y="{scene-14}" text-anchor="middle" font-size="13" fill="#C9D3D8">{TOTALS}</text>
{strip(scene, phone)}
<rect width="{W}" height="{H}" fill="url(#grain)"/></g></svg>'''


def publish(cards, out):
    """Saves each picture under a name that changes with its content, so no cache can
    show yesterday's ship, and points the README beside the folder at the new names."""
    readme = out.parent / "README.md"
    text = readme.read_text() if readme.exists() else None
    for name, svg in cards.items():
        file = f"{name}.{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg"
        same = re.compile(rf"{name}(\.[0-9a-f]{{8}})?\.svg")
        for old in out.iterdir():
            if same.fullmatch(old.name):
                old.unlink()
        (out / file).write_text(svg)
        if text is not None:
            text = re.sub(rf"(?<={out.name}/){same.pattern}", file, text)
    if text is not None:
        readme.write_text(text)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--demo", type=int, nargs=4)
    a.add_argument("--hour", type=int, default=dt.datetime.now(PHOENIX).hour)
    a.add_argument("--out", type=Path, default=HERE.parent / "assets")
    a = a.parse_args()
    F, G = base64.b64encode((HERE / "font.woff2").read_bytes()).decode(), grain()
    found = a.demo or counts()
    print("today, yesterday, week, year:", *found)
    publish({name: card(phone, *found, a.hour) for name, phone in (("ship", False), ("ship-phone", True))}, a.out)

#!/usr/bin/env python3
"""
Gera os cards SVG do README (quadrados de contribuição, com o visual do Paçoca).

Uso:
  python scripts/generate.py            # busca dados reais (precisa GITHUB_TOKEN ou GH_PAT)
  python scripts/generate.py --mock     # dados de exemplo, para testar localmente

O texto vira caminho (scripts/glyphs.json, JetBrains Mono): o GitHub não carrega fontes em imagens.
Edite os textos em scripts/profile.json. Saída: assets/squares/*.svg (dark + light).
"""
import datetime as dt
import hashlib
import io
import json
import math
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "squares")
CFG = json.load(open(os.path.join(ROOT, "scripts", "profile.json"), encoding="utf-8"))
ICONS = json.load(open(os.path.join(ROOT, "scripts", "icons.json"), encoding="utf-8"))

W = 840
PAD = 28
GLYPHS = json.load(open(os.path.join(ROOT, "scripts", "glyphs.json"), encoding="utf-8"))
ADVANCE = 0.6  # largura de cada caractere da JetBrains Mono, em relação ao corpo

# Cores do design system do Paçoca. Interface neutra: hierarquia por luminância, cor só para dado.
CARAMEL = "#DA8A3E"  # só no "_" e no retrato
COAT = ["#A86E3D", "#DA7E33", "#F8A656", "#F8D6AA"]  # pelagem do Paçoca, do escuro ao claro
PLATE = "#141414"  # o retrato fica sempre sobre fundo escuro
CATEGORIES = ["#5C91BA", "#E9CB87", "#79B091", "#B87766", "#C8B8FF", "#ACA052"]

THEMES = {
    "dark": {
        "bg": "#141414", "border": "#3A3A3D", "text": "#E6E6E6", "muted": "#A0A0A5",
        "accent": "#E6E6E6", "empty": "#262628", "tile": "#1E1E1E",
        "ramp": ["#3A3A3D", "#727277", "#A0A0A5", "#E6E6E6"], "langs": CATEGORIES,
    },
    "light": {
        "bg": "#F4F4F5", "border": "#CFCFD2", "text": "#141414", "muted": "#3A3A3D",
        "accent": "#141414", "empty": "#E6E6E6", "tile": "#F4F4F5",
        "ramp": ["#CFCFD2", "#A0A0A5", "#727277", "#141414"], "langs": CATEGORIES,
    },
}

MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# ---------------------------------------------------------------- pixel font 5x7
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["10010", "10010", "10010", "11111", "00010", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


# ---------------------------------------------------------------- svg helpers
def glyph_run(defs, x, y, s, size, weight=400, step=None):
    """texto como <use> de contornos; defs guarda cada caractere usado uma única vez"""
    font = "700" if weight >= 600 else "400"
    k = size / 1000
    adv = (step / k) if step else 600
    uses = []
    for i, ch in enumerate(s):
        if ch in (" ", NBSP):
            continue
        ch = ch if ch in GLYPHS[font] else "?"
        key = f"g{font[0]}{ord(ch)}"
        defs[key] = GLYPHS[font][ch]
        uses.append(f'<use href="#{key}" x="{i * adv:.0f}"/>')
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(uses)}</g>'


def glyph_defs(defs):
    return "<defs>" + "".join(f'<path id="{k}" d="{d}"/>' for k, d in sorted(defs.items())) + "</defs>"


class Svg:
    def __init__(self, theme, h):
        self.t = THEMES[theme]
        self.h = h
        self.parts = []
        self.delays = {}
        self.defs = {}

    def d(self, seconds):
        """classe de atraso de animação (agrupada em passos de 40ms)"""
        k = max(0, int(round(seconds / 0.04)))
        self.delays[k] = True
        return f"d{k}"

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, delay=None, rx=1.5, extra=""):
        cls = f' class="c {self.d(delay)}"' if delay is not None else ""
        self.add(f'<rect{cls} x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{extra}/>')

    def text(self, x, y, s, size=14, fill=None, weight=400, anchor="start", delay=None, opacity=None):
        cls = f' class="c {self.d(delay)}"' if delay is not None else ""
        op = f' fill-opacity="{opacity}"' if opacity else ""
        x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * len(s) * size * ADVANCE
        self.add(f'<g{cls} fill="{fill or self.t["text"]}"{op}>{glyph_run(self.defs, x, y, s, size, weight)}</g>')

    def header(self, name, cmd, delay=0.0):
        t = self.t
        end = PAD + len(name) * 17 * ADVANCE
        self.text(PAD, 41, name, size=17, weight=700, delay=delay)
        self.text(end, 41, "_", size=17, weight=700, fill=CARAMEL, delay=delay)
        self.text(end + 24, 41, cmd, size=12, fill=t["muted"], delay=delay + 0.08)

    def render(self):
        t = self.t
        # entra uma vez e fica: nada some da tela depois
        keyframes = "@keyframes b{from{opacity:0}to{opacity:1}}"
        delays = "".join(f".d{k}{{animation-delay:{k*0.04:.2f}s}}" for k in sorted(self.delays))
        css = (
            ".c{animation:b .24s cubic-bezier(.22,1,.36,1) backwards}"
            f"{keyframes}{delays}"
            ".g{opacity:0;animation:g 3.2s steps(1) infinite}"
            "@keyframes g{0%{opacity:0}4%{opacity:1}7%{opacity:0}9%{opacity:.8}12%{opacity:0}100%{opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.c{animation:none}.g{display:none}}"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}" role="img">'
            f"<style>{css}</style>{glyph_defs(self.defs)}"
            f'<rect x="0.5" y="0.5" width="{W-1}" height="{self.h-1}" rx="24" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            + "".join(self.parts)
            + "</svg>"
        )


def save(name, theme, svg):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
        f.write(svg.render())


def fmt(n):
    return f"{n:,}".replace(",", ".")


def short_hash(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:7]


def clip(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


def wrap(s, n, lines=2):
    words, out, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= n:
            cur = f"{cur} {w}".strip()
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = clip(out[-1] + " …", n)
    return out


# ---------------------------------------------------------------- data
QUERY = """
query($login:String!){
  user(login:$login){
    name login avatarUrl(size:200) followers{totalCount}
    repositories(ownerAffiliations:OWNER, isFork:false, first:100, privacy:PUBLIC){
      totalCount
      nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } }
    }
    pinnedItems(first:6, types:REPOSITORY){
      nodes{ ... on Repository{ name description url stargazerCount primaryLanguage{ name } } }
    }
    contributionsCollection{
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      restrictedContributionsCount
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
    }
  }
}"""


def fetch(login):
    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Defina GITHUB_TOKEN ou GH_PAT (ou use --mock).")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data:
        sys.exit(json.dumps(data["errors"], indent=2))
    u = data["data"]["user"]
    cc = u["contributionsCollection"]
    langs = {}
    stars = 0
    for r in u["repositories"]["nodes"]:
        stars += r["stargazerCount"]
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    pinned = [
        {
            "name": p["name"], "description": p.get("description") or "", "url": p["url"],
            "stars": p["stargazerCount"], "language": (p.get("primaryLanguage") or {}).get("name", ""),
        }
        for p in u["pinnedItems"]["nodes"]
    ]
    avatar = None
    local = os.path.join(ROOT, "assets", "avatar.png")
    try:
        if os.path.exists(local):  # foto própria tem prioridade sobre o avatar do GitHub
            avatar = open(local, "rb").read()
        else:
            avatar = urllib.request.urlopen(u["avatarUrl"], timeout=30).read()
    except Exception as e:  # noqa
        print("avatar indisponível:", e)
    return {
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": stars,
        "repos": u["repositories"]["totalCount"],
        "total": cc["contributionCalendar"]["totalContributions"],
        "langs": langs,
        "days": [(d["date"], d["contributionCount"]) for d in days],
        "pinned": pinned,
        "avatar": avatar,
    }


def mock():
    import random
    random.seed(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    days = []
    d = start
    while d <= today:
        busy = d.weekday() < 5
        c = 0 if random.random() < (0.25 if busy else 0.7) else random.choice([1, 2, 3, 4, 6, 9, 12])
        days.append((d.isoformat(), c))
        d += dt.timedelta(days=1)
    return {
        "commits": 612, "prs": 38, "issues": 14, "stars": 9, "repos": 17,
        "total": sum(c for _, c in days),
        "langs": {"PHP": 52000, "JavaScript": 31000, "TypeScript": 18000, "Go": 9000, "Vue": 7000, "CSS": 5000, "HTML": 3000},
        "days": days, "pinned": [], "avatar": None,
    }


def streaks(days):
    today = dt.date.today().isoformat()
    cur = longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    # atual: conta de hoje para trás (hoje zerado não quebra)
    for i, (d, c) in enumerate(reversed(days)):
        if c > 0:
            cur += 1
        elif i == 0 and d == today:
            continue
        else:
            break
    return cur, longest


# ---------------------------------------------------------------- avatar → pixels
def avatar_cells(raw, n=32):
    """retorna matriz n×n com níveis 0..4 (0 = vazio)"""
    if not raw:
        return None
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    im = Image.open(io.BytesIO(raw)).convert("L")
    im = ImageOps.fit(im, (n, n))
    im = ImageOps.autocontrast(im, cutoff=2)
    px = im.load()
    out = []
    for y in range(n):
        row = []
        for x in range(n):
            v = px[x, y] / 255
            row.append(0 if v < 0.12 else 1 + min(3, int(v * 4)))
        out.append(row)
    return out


def monogram_cells(text="RF", n=32):
    grid = [[0] * n for _ in range(n)]
    scale = 2
    width = len(text) * 6 * scale - scale
    ox = (n - width) // 2
    oy = (n - 7 * scale) // 2
    for i, ch in enumerate(text):
        for r, line in enumerate(FONT[ch]):
            for c, bit in enumerate(line):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            grid[oy + r * scale + dy][ox + (i * 6 + c) * scale + dx] = 4 - ((r + c) % 2)
    for y in range(n):
        for x in range(n):
            if grid[y][x] == 0 and (x + y) % 7 == 0:
                grid[y][x] = 1
    return grid



# ---------------------------------------------------------------- avatar → ASCII (efeito Paçoca)
RAMP = " .:-=+*#%@"
NBSP = "\u00a0"
GLITCH = "01<>/\\|{}[]$#%&"


def luminance_grid(raw, cols, rows, aspect=1.0):
    """matriz rows×cols com luminância 0..1 (0 = fundo)"""
    if raw:
        try:
            from PIL import Image, ImageOps, ImageFilter
            rgb = Image.open(io.BytesIO(raw)).convert("RGB")
            rgb = ImageOps.fit(rgb, (int(400 * aspect), 400), centering=(0.5, 0.35))
            small = rgb.resize((cols, rows), Image.LANCZOS)
            # cor de fundo = mediana da borda
            W_, H_ = small.size
            edge = [small.getpixel((x, 0)) for x in range(W_)] + [small.getpixel((0, y)) for y in range(H_)] \
                + [small.getpixel((W_ - 1, y)) for y in range(H_)]
            bg = [sorted(c[i] for c in edge)[len(edge) // 2] for i in range(3)]
            bg_l = sum(bg) / 3
            g = small.convert("L").filter(ImageFilter.UnsharpMask(1, 80))
            vals = {}
            for y in range(rows):
                for x in range(cols):
                    r_, g_, b_ = small.getpixel((x, y))
                    dist = ((r_ - bg[0]) ** 2 + (g_ - bg[1]) ** 2 + (b_ - bg[2]) ** 2) ** 0.5
                    if dist < 38:
                        continue
                    v = g.getpixel((x, y)) / 255
                    vals[(x, y)] = v
            if not vals:
                raise ValueError("sem contraste")
            lo, hi = min(vals.values()), max(vals.values())
            out = [[0.0] * cols for _ in range(rows)]
            for (x, y), v in vals.items():
                n = (v - lo) / ((hi - lo) or 1)
                out[y][x] = 0.18 + 0.82 * n  # tudo que é "pessoa" aparece, mesmo nas sombras
            return out
        except Exception as e:  # noqa
            print("avatar ilegível:", e)
    m = monogram_cells("RF", 32)
    return [[m[int(y * 32 / rows)][int(x * 32 / cols)] / 4 for x in range(cols)] for y in range(rows)]


def draw_ascii_portrait(s, raw, x0, y0, w, h, cols=62):
    ch_w = w / cols
    line_h = ch_w * 1.75
    rows = int(h / line_h)
    fsz = ch_w * 1.62
    lum = luminance_grid(raw, cols, rows, aspect=w / (rows * line_h))
    import random
    rnd = random.Random(42)
    glitch_rows = set(rnd.sample(range(rows), max(2, rows // 9)))
    for y in range(rows):
        lines = [[" "] * cols for _ in COAT]
        for x in range(cols):
            v = lum[y][x]
            if v >= 0.1:
                lines[min(3, int(v * 4))][x] = RAMP[min(len(RAMP) - 1, 1 + int(v * (len(RAMP) - 1)))]
        yy = y0 + (y + 1) * line_h
        body = "".join(
            f'<g fill="{color}">{glyph_run(s.defs, x0, yy, "".join(line), fsz, 700, step=ch_w)}</g>'
            for color, line in zip(COAT, lines) if "".join(line).strip()
        )
        if body:
            s.add(f'<g class="c {s.d(y * 0.045)}">{body}</g>')
        if y in glitch_rows:
            # linha "embaralhada" que pisca por cima, como o hover do Paçoca
            g = "".join(rnd.choice(GLITCH) if lum[y][x] >= 0.1 and rnd.random() < 0.55 else " " for x in range(cols))
            dl = 1.4 + rnd.random() * 2.5
            s.add(f'<g class="g" style="animation-delay:{dl:.2f}s" fill="{CARAMEL}">{glyph_run(s.defs, x0, yy, g, fsz, 700, step=ch_w)}</g>')


# ---------------------------------------------------------------- cards
def card_header(theme, data):
    s = Svg(theme, 260)
    t = s.t
    s.rect(12, 12, 236, 236, PLATE, rx=16, extra=f' stroke="{THEMES["dark"]["border"]}"' if theme == "dark" else "")
    draw_ascii_portrait(s, data.get("avatar"), 24, 28, 212, 204)

    # nome escrito como a marca: minúsculo, com o "_" em caramelo
    name = CFG["display_name"].lower()
    nx, size = 280, 76
    s.text(nx - 4, 104, name, size=size, weight=700, delay=0.3)
    s.text(nx - 4 + len(name) * size * ADVANCE, 104, "_", size=size, weight=700, fill=CARAMEL, delay=0.5)

    s.text(nx, 150, clip(CFG["tagline"], 62), size=14, weight=600, delay=0.6)
    s.rect(nx, 168, 9, 9, t["accent"], delay=0.7, rx=1)
    s.text(nx + 17, 177, CFG["location"], size=12, fill=t["muted"], delay=0.7)
    s.text(nx, 216, f"$ whoami", size=12, fill=t["accent"], delay=0.8)
    s.text(nx + 72, 216, f"{CFG['login']}  ·  {fmt(data['total'])} contribuições no último ano", size=12, fill=t["muted"], delay=0.85)
    return s


def card_about(theme, data):
    items = CFG["about"]
    s = Svg(theme, 76 + len(items) * 34 + 6)
    t = s.t
    s.header("about", "git log --graph --oneline")
    gx = PAD + 12
    y0 = 82
    s.rect(gx + 4, y0 - 4, 2, (len(items) - 1) * 34 + 2, t["ramp"][1], delay=0.2, rx=0)
    for i, it in enumerate(items):
        y = y0 + i * 34
        dl = 0.3 + i * 0.18
        if i == 0:
            s.rect(gx - 1, y - 9, 12, 12, t["bg"], delay=dl, rx=2, extra=f' stroke="{t["accent"]}" stroke-width="2"')
        else:
            s.rect(gx, y - 8, 10, 10, t["accent"], delay=dl, rx=1.5)
        h = short_hash(it["msg"])
        s.text(gx + 26, y, h, size=13, fill=t["muted"], delay=dl)
        mx = gx + 26 + 70
        if i == 0:
            s.text(mx, y, "(HEAD → main)", size=13, fill=t["accent"], weight=700, delay=dl)
            mx += 110
        s.text(mx, y, clip(it["msg"], int((W - PAD - 66 - mx) / 7.8)), size=13, delay=dl + 0.04)
        s.text(W - PAD, y, it.get("date", ""), size=12, fill=t["muted"], anchor="end", delay=dl + 0.06)
    return s


def card_now(theme, data):
    """rotina (quadrado cheio) e objetivos (quadrado vazado), lado a lado"""
    cols = CFG["now"]
    gap, row = 14, 50
    s = Svg(theme, 130 + max(len(c["items"]) for c in cols) * row)
    t = s.t
    s.header("now", "cat rotina.md objetivos.md")
    cw = (W - 2 * PAD - gap) / len(cols)
    for ci, col in enumerate(cols):
        x = PAD + ci * (cw + gap)
        s.rect(x, 62, cw, s.h - 62 - PAD, t["tile"], delay=0.2 + ci * 0.15, rx=12, extra=f' stroke="{t["border"]}"')
        s.text(x + 16, 88, col["title"], size=12, fill=t["muted"], delay=0.25 + ci * 0.15)
        for i, it in enumerate(col["items"]):
            y = 116 + i * row
            dl = 0.35 + ci * 0.15 + i * 0.09
            if col.get("goal"):
                s.rect(x + 17, y - 9, 8, 8, "none", delay=dl, rx=1.5, extra=f' stroke="{t["accent"]}" stroke-width="2"')
            else:
                s.rect(x + 16, y - 10, 10, 10, t["accent"], delay=dl, rx=1.5)
            s.text(x + 36, y, it["label"], size=14, weight=700, delay=dl)
            s.text(x + 36, y + 19, clip(it["text"], int((cw - 52) / 7.2)), size=12, fill=t["muted"], delay=dl + 0.05)
    return s


def card_stack(theme, data):
    items = CFG["stack"]
    per_row = 7
    rows = math.ceil(len(items) / per_row)
    s = Svg(theme, 74 + rows * 104)
    t = s.t
    s.header("stack", f"ls ~/stack | wc -l  →  {len(items)}")
    colw = (W - 2 * PAD) / per_row
    for i, it in enumerate(items):
        r, c = divmod(i, per_row)
        cx = PAD + colw * c + colw / 2
        y = 66 + r * 104
        dl = 0.25 + i * 0.09
        s.rect(cx - 30, y, 60, 60, t["tile"], delay=dl, rx=12, extra=f' stroke="{t["border"]}"')
        ic = ICONS.get(it["icon"])
        if ic:
            color = ic["hex"]
            if theme == "light" and color.upper() in ("#F7DF1E", "#FCC624"):
                color = "#C9A800"
            if theme == "dark" and color.upper() in ("#181717", "#000000", "#003B57"):
                color = t["text"]
            s.add(
                f'<g class="c {s.d(dl)}" transform="translate({cx-15:.1f},{y+15}) scale(1.25)">'
                f'<path d="{ic["path"]}" fill="{color}"/></g>'
            )
        s.text(cx, y + 82, it["label"], size=12, fill=t["muted"], anchor="middle", delay=dl)
    return s


def card_stats(theme, data):
    s = Svg(theme, 330)
    t = s.t
    s.header("stats", "gh api user --jq '.últimos_12_meses'")
    # barras de quadrados
    metrics = [("commits", data["commits"]), ("PRs", data["prs"]), ("issues", data["issues"]),
               ("stars", data["stars"]), ("repos", data["repos"])]
    mx = max(v for _, v in metrics) or 1
    cell, gap, maxc = 13, 3, 12
    base_y = 270
    for i, (label, v) in enumerate(metrics):
        x0 = PAD + 6 + i * 78
        h = 0 if v == 0 else max(1, round(math.log1p(v) / math.log1p(mx) * maxc))
        for r in range(h):
            shade = t["ramp"][min(3, int(r / maxc * 4))] if r < h - 1 else t["accent"]
            for cc in range(3):
                s.rect(x0 + cc * (cell + gap), base_y - (r + 1) * (cell + gap), cell, cell, shade, delay=0.3 + i * 0.12 + r * 0.05, rx=1.5)
        top = base_y - h * (cell + gap) - 10
        s.text(x0 + 1.5 * cell + gap, top, fmt(v), size=15, weight=700, anchor="middle", delay=0.3 + i * 0.12 + h * 0.05)
        s.text(x0 + 1.5 * cell + gap, base_y + 22, label, size=12, fill=t["muted"], anchor="middle", delay=0.3 + i * 0.12)

    # waffle de linguagens
    langs = sorted(data["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    top = langs[:5]
    other = total - sum(v for _, v in top)
    parts = [(k, v) for k, v in top] + ([("outros", other)] if other > 0 else [])
    counts = [round(v / total * 100) for _, v in parts]
    diff = 100 - sum(counts)
    if counts:
        counts[0] += diff
    wx, wy, wc, wg = 452, 74, 17, 3
    s.text(wx, 66, "linguagens", size=12, fill=t["muted"], delay=0.2)
    idx = []
    for pi, c in enumerate(counts):
        idx += [pi] * max(0, c)
    idx = (idx + [len(parts) - 1] * 100)[:100]
    for k in range(100):
        col, row = divmod(k, 10)
        color = t["langs"][min(idx[k], len(t["langs"]) - 1)] if parts else t["empty"]
        s.rect(wx + col * (wc + wg), wy + 8 + row * (wc + wg), wc, wc, color, delay=0.4 + k * 0.012, rx=1.5)
    lx = wx + 10 * (wc + wg) + 18
    for pi, (name, v) in enumerate(parts):
        y = wy + 22 + pi * 30
        dl = 0.6 + pi * 0.1
        s.rect(lx, y - 10, 11, 11, t["langs"][min(pi, len(t["langs"]) - 1)], delay=dl, rx=1.5)
        s.text(lx + 19, y, clip(name, 11), size=12, delay=dl)
        s.text(W - PAD, y, f"{v/total*100:.1f}%", size=12, fill=t["muted"], anchor="end", delay=dl)
    return s


def card_streak(theme, data):
    s = Svg(theme, 268)
    t = s.t
    days = data["days"]
    cur, longest = streaks(days)
    s.header("streak", "git log --since='1 year ago' | heatmap")
    # semanas
    weeks = []
    for i in range(0, len(days), 7):
        weeks.append(days[i : i + 7])
    weeks = weeks[-53:]
    cell, gap = 10.5, 2.6
    step = cell + gap
    gx = W - PAD - len(weeks) * step + gap
    gy = 82
    mxv = max([c for _, c in days] + [1])
    q = sorted(c for _, c in days if c > 0)

    def level(c):
        if c == 0:
            return 0
        if not q:
            return 1
        for li, p in enumerate((0.25, 0.5, 0.75)):
            if c <= q[int(p * (len(q) - 1))]:
                return li + 1
        return 4

    last_month = None
    for wi, wk in enumerate(weeks):
        for di, (d, c) in enumerate(wk):
            lv = level(c)
            fill = t["ramp"][lv - 1] if lv else t["empty"]
            s.rect(gx + wi * step, gy + di * step, cell, cell, fill, delay=0.2 + wi * 0.03 + di * 0.01, rx=1.5)
        m = int(wk[0][0][5:7])
        if m != last_month and wi < len(weeks) - 2:
            s.text(gx + wi * step, gy - 8, MONTHS[m - 1], size=10, fill=t["muted"], delay=0.2 + wi * 0.03)
            last_month = m
    for di, lab in ((1, "seg"), (3, "qua"), (5, "sex")):
        s.text(gx - 8, gy + di * step + 9, lab, size=10, fill=t["muted"], anchor="end", delay=0.2)

    sy = 210
    blocks = [("contribuições", fmt(data["total"]), "último ano"),
              ("streak atual", f"{cur} dias", "seguidos"),
              ("maior streak", f"{longest} dias", "no último ano")]
    bw = (W - 2 * PAD) / 3
    for i, (lab, val, sub) in enumerate(blocks):
        x = PAD + i * bw
        dl = 1.9 + i * 0.12
        s.rect(x, sy - 22, 4, 40, t["accent"] if i == 1 else t["ramp"][1], delay=dl, rx=0)
        s.text(x + 16, sy - 4, val, size=20, weight=700, fill=t["accent"] if i == 1 else t["text"], delay=dl)
        s.text(x + 16, sy + 16, f"{lab} · {sub}", size=11, fill=t["muted"], delay=dl)
    return s


def card_projects(theme, data):
    # destaques de profile.json primeiro; depois, os fixados no GitHub que ainda não estão na lista
    pinned = {p["name"]: p for p in data.get("pinned") or []}
    items = [{**p, "stars": pinned[p["name"]]["stars"]} if p["name"] in pinned else p for p in CFG["projects"]]
    items = (items + [p for name, p in pinned.items() if name not in {i["name"] for i in items}])[:6]
    cols = 2
    rows = max(1, math.ceil(len(items) / cols))
    ch, cg = 112, 14
    s = Svg(theme, 72 + rows * (ch + cg) + 4)
    t = s.t
    s.header("projects", "ls ~/projetos")
    cw = (W - 2 * PAD - cg) / cols
    for i, p in enumerate(items):
        r, c = divmod(i, cols)
        x = PAD + c * (cw + cg)
        y = 62 + r * (ch + cg)
        dl = 0.3 + i * 0.15
        s.rect(x, y, cw, ch, t["tile"], delay=dl, rx=12, extra=f' stroke="{t["border"]}"')
        s.rect(x + 16, y + 18, 10, 10, t["accent"], delay=dl, rx=1.5)
        s.text(x + 34, y + 28, clip(p["name"], 34), size=14, weight=700, fill=t["accent"], delay=dl)
        for li, line in enumerate(wrap(p.get("description") or "sem descrição", int((cw - 32) / 7.6))):
            s.text(x + 16, y + 52 + li * 18, line, size=12, fill=t["muted"], delay=dl + 0.05)
        fy = y + ch - 16
        if p.get("language"):
            s.rect(x + 16, fy - 9, 9, 9, t["ramp"][2], delay=dl + 0.1, rx=1.5)
            s.text(x + 31, fy, p["language"], size=11, fill=t["muted"], delay=dl + 0.1)
        s.text(x + cw - 16, fy, p.get("note") or f"★ {p.get('stars', 0)}", size=11, fill=t["muted"], anchor="end", delay=dl + 0.1)
    if not items:
        s.text(PAD, 96, "nenhum repositório fixado ainda", size=13, fill=t["muted"])
    return s


def card_social(theme, item):
    w, h = 270, 58
    t = THEMES[theme]
    defs = {}
    ic = ICONS.get(item["icon"])
    if ic:
        icon = f'<g transform="translate(18,17) scale(1)"><path d="{ic["path"]}" fill="{t["accent"]}"/></g>'
    else:  # linkedin: "in" desenhado
        icon = (f'<rect x="18" y="17" width="24" height="24" rx="4" fill="{t["accent"]}"/>'
                f'<g fill="{t["bg"]}">{glyph_run(defs, 21.6, 35, "in", 14, 700)}</g>')
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" fill="{t["bg"]}" stroke="{t["border"]}"/>'
        f"{icon}"
        f'<g fill="{t["text"]}">{glyph_run(defs, 56, 35, item["label"], 14, 700)}</g>'
        f'<g fill="{t["muted"]}">{glyph_run(defs, w - 18 - 14 * ADVANCE, 35, "→", 14)}</g>'
        f"{glyph_defs(defs)}"
        "</svg>"
    )
    with open(os.path.join(OUT, f"social-{item['id']}-{theme}.svg"), "w", encoding="utf-8") as f:
        f.write(svg)


def card_footer(theme, data):
    s = Svg(theme, 150)
    t = s.t
    n = max(1, data["total"])
    s.text(PAD, 42, "$", size=14, fill=t["accent"], weight=700, delay=0.1)
    s.text(PAD + 18, 42, "git push origin main", size=14, weight=700, delay=0.15)
    s.text(PAD, 68, f"Enumerating objects: {fmt(n)}, done.", size=12, fill=t["muted"], delay=0.4)
    cells = 56
    cw = (W - 2 * PAD + 3) / cells
    for i in range(cells):
        s.rect(PAD + i * cw, 84, cw - 3, 14, t["accent"] if i % 9 else t["ramp"][2], delay=0.6 + i * 0.035, rx=1.5)
    s.text(PAD, 124, f"Writing objects: 100% ({fmt(n)}/{fmt(n)}), done.", size=12, fill=t["muted"], delay=0.6 + cells * 0.035)
    upd = dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y")
    s.text(W - PAD, 124, f"atualizado em {upd}", size=11, fill=t["muted"], anchor="end", delay=0.6 + cells * 0.035)
    return s


def main():
    data = mock() if "--mock" in sys.argv else fetch(CFG["login"])
    for theme in THEMES:
        save("header", theme, card_header(theme, data))
        save("about", theme, card_about(theme, data))
        save("now", theme, card_now(theme, data))
        save("stack", theme, card_stack(theme, data))
        save("stats", theme, card_stats(theme, data))
        save("streak", theme, card_streak(theme, data))
        save("projects", theme, card_projects(theme, data))
        save("footer", theme, card_footer(theme, data))
        for it in CFG["socials"]:
            card_social(theme, it)
    print("ok →", OUT)


if __name__ == "__main__":
    main()

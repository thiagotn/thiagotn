#!/usr/bin/env python3
"""Gera terminal.svg com os posts mais recentes do blog (RSS de thiagotn.com).

Uso: python scripts/render.py [--feed URL_OU_ARQUIVO] [--out terminal.svg]
Só usa a biblioteca padrão.
"""
import argparse
import email.utils
import pathlib
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

FEED = "https://thiagotn.com/index.xml"
POSTS = 3

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Layout (px). Fonte monoespaçada 14px ≈ 8.4px por caractere.
W = 860
PAD = 28
BAR = 40
LINE = 24
CHAR = 8.4
DATE_COLS = 13  # "19 dez 2026" + espaço

C_BG, C_BAR, C_BORDER = "#0d1117", "#161b22", "#30363d"
C_TEXT, C_MUTED, C_PROMPT, C_LINK = "#e6edf3", "#8b949e", "#7ee787", "#79c0ff"
FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def load_feed(src: str) -> bytes:
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": "thiagotn-profile-readme"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    return pathlib.Path(src).read_bytes()


def posts(raw: bytes, n: int):
    root = ET.fromstring(raw)
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        date = item.findtext("pubDate")
        if not title or not date:
            continue
        d = email.utils.parsedate_to_datetime(date)
        out.append((d, title))
    out.sort(key=lambda p: p[0], reverse=True)
    return [(f"{d.day:02d} {MESES[d.month - 1]} {d.year}", t) for d, t in out[:n]]


def render(items) -> str:
    rows = []  # (y, [ (x, texto, cor) ])
    y = BAR + PAD + 16

    def add(parts):
        nonlocal y
        rows.append((y, parts))
        y += LINE

    def gap():
        nonlocal y
        y += LINE // 2

    # Cada linha é um <text> com trechos (tspan) seguidos, para o espaçamento
    # acompanhar a fonte que o navegador escolher. x só onde há coluna fixa.
    add([(PAD, "$ ", C_PROMPT), (None, "whoami", C_TEXT)])
    add([(PAD, "thiago nogueira · ", C_TEXT), (None, "thiagotn.com", C_LINK)])
    gap()
    add([(PAD, "$ ", C_PROMPT), (None, "tail -3 ~/blog/posts  ", C_TEXT),
         (None, "# atualizado por GitHub Action", C_MUTED)])

    title_x = PAD + DATE_COLS * CHAR
    cols = int((W - PAD - title_x) / CHAR)
    for date, title in items:
        lines = textwrap.wrap(title, cols) or [""]
        add([(PAD, date, C_MUTED), (title_x, lines[0], C_LINK)])
        for extra in lines[1:]:
            add([(title_x, extra, C_LINK)])
    gap()
    add([(PAD, "$ ", C_PROMPT), (None, "open apps.thiagotn.com ", C_TEXT), ("cursor", "█", C_TEXT)])

    h = y - LINE + PAD + 6
    text = []
    for ty, parts in rows:
        spans = []
        for x, s, color in parts:
            if x == "cursor":
                spans.append(f'<tspan class="cur" fill="{color}">{escape(s)}</tspan>')
            elif x is None:
                spans.append(f'<tspan fill="{color}">{escape(s)}</tspan>')
            else:
                spans.append(f'<tspan x="{x:.1f}" fill="{color}">{escape(s)}</tspan>')
        text.append(f'<text y="{ty}">{"".join(spans)}</text>')

    alt = "Terminal: whoami thiago nogueira, thiagotn.com; últimos posts do blog: " + "; ".join(t for _, t in items)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-label="{escape(alt, {'"': '&quot;'})}">
<style>
text {{ font-family: {FONT}; font-size: 14px; white-space: pre; }}
.cur {{ animation: blink 1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .cur {{ animation: none; }} }}
</style>
<rect width="{W}" height="{h}" rx="10" fill="{C_BG}"/>
<path d="M10 0H{W - 10}a10 10 0 0 1 10 10V{BAR}H0V10A10 10 0 0 1 10 0Z" fill="{C_BAR}"/>
<line x1="0" y1="{BAR}" x2="{W}" y2="{BAR}" stroke="{C_BORDER}"/>
<circle cx="22" cy="20" r="6" fill="#484f58"/><circle cx="42" cy="20" r="6" fill="#484f58"/><circle cx="62" cy="20" r="6" fill="#484f58"/>
<text x="84" y="24" fill="{C_MUTED}" style="font-size:12px">thiago@homelab: ~</text>
{chr(10).join(text)}
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", default=FEED)
    ap.add_argument("--out", default="terminal.svg")
    a = ap.parse_args()
    items = posts(load_feed(a.feed), POSTS)
    pathlib.Path(a.out).write_text(render(items), encoding="utf-8")
    print(f"{a.out}: {len(items)} posts")


if __name__ == "__main__":
    main()

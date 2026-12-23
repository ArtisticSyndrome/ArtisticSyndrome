"""Rebuild the top of the profile:  python tools/banner.py  then  python tools/page.py

Banner, intro, projects and toolbox are ONE image, so they share one clock and cannot drift apart.
Four layouts (desktop/phone x dark/light), each with a still copy for reduced motion. Edit the data below."""
import re, shutil, textwrap
from pathlib import Path
from xml.dom.minidom import parseString
from xml.sax.saxutils import escape
from banner_colours import SCENES
from timing import CYCLE, DUR, HOLD, SEG, gradient

ASSETS = Path(__file__).resolve().parent.parent / "assets"
OUT = ASSETS / "page"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"
THEMES = {
    "dark":  dict(title="#ecebee", body="#c9c7ce", muted="#85838c", rule="#30363d", chip="#1c2128", dots="#ffffff"),
    "light": dict(title="#1f1e22", body="#3d3b43", muted="#6e6c75", rule="#d0d7de", chip="#eff1f3", dots="#000000"),
}

HEADLINE = "Software developer."
INTRO = (
    "I build web and mobile apps and the cloud bits under them. "
    "I write skills and instructions for AI agents, then argue with them about following them. "
    "I experiment with weird shit nobody asked for, mostly to find out whether it works. "
    "Major OCD, so things have to be perfect. When they are not, expect one cranky developer."
)
CERT = "AWS Certified Solutions Architect"
PROJECTS = [  # name, status, description, tech
    ("rover", "public ↗", ["A 3D rover on unknown terrain, no map, no GPS.", "Plans with A*, replans when the camera disagrees."], "Three.js"),
    ("sagecrawl", "private", ["Exam revision as a dungeon crawl. A local model", "writes the quest; every response is schema-checked."], "JavaScript · Node · Ollama"),
    ("lofiwallet", "in progress", ["Transactions, bill splits and lending, kept on", "your device. A wallet app, and lofi vibes."], "React Native · Expo · TypeScript"),
    ("pokedex", "private", ["1,025 species, made as a helper for anyone", "playing a Pokémon game. Fan project, not sold."], "Flutter · Riverpod"),
]
TOOLS = {
    "languages": ["Dart · TypeScript · JavaScript · Kotlin", "Python · Rust · C++ · SQL"],
    "apps": ["Flutter · Riverpod · React Native · Expo", "Native Android (Kotlin)"],
    "web": ["Next.js · React · Node · Tailwind · shadcn/ui", "Drizzle · Prisma · Zod · Vitest · Playwright"],
    "ai": ["Claude Code · Codex · OpenCode", "MCP servers · local LLMs"],
    "cloud": ["AWS · GCP", "Vercel · GitHub Actions"],
    "data": ["PostgreSQL · Supabase · Firebase"],
}
CARD = "M4 0H403V4H407V143H403V147H4V143H0V4H4Z"          # square, pixel-notched corners

def t(x, y, s, size, fill, font=SANS, extra="", inner=""):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" {extra}>{inner}{escape(s)}</text>'

def fade(colours):
    """Cross-fade a fill through the three scenes (for the small bits, where a sweep would not show)."""
    times, values = [], []
    for n, col in enumerate(colours):
        times += [n * SEG, n * SEG + HOLD]
        values += [col, col]
    times.append(CYCLE)
    values.append(colours[0])
    return (f'<animate attributeName="fill" values="{";".join(values)}" '
            f'keyTimes="{";".join(f"{x / CYCLE:.5f}" for x in times)}" {DUR}/>')

def page(theme, width, banner):
    c = THEMES[theme]
    wide = width > 500
    tints = [s[0] for s in SCENES[theme]]
    surfs = [s[1] for s in SCENES[theme]]
    out, y = [], 0

    height = round(width * 196 / 1140)
    # A <g>, never a nested <svg>: Chrome gives a nested <svg> its own animation clock, which drifts.
    inner = banner[banner.index(">") + 1:banner.rindex("</svg>")]
    out.append(f'<g transform="scale({width / 1140:.6f})" shape-rendering="crispEdges">{inner}</g>')
    y = height

    def heading(label):
        nonlocal y
        y += 34
        size = 22 if wide else 20
        chip = round(len(label) * size * .6) + 14
        out.append(f'<rect x="0" y="{y}" width="{chip}" height="34" rx="6" fill="{c["chip"]}"/>'
                   + t(7, y + 24, label, size, c["title"], MONO, 'font-weight="700"')
                   + f'<rect x="0" y="{y + 46}" width="{width}" height="1" fill="{c["rule"]}"/>')
        y += 64

    heading("$ whoami")
    out.append(t(0, y + 16, HEADLINE, 20, c["title"], extra='font-weight="600"'))
    y += 46
    for line in textwrap.wrap(INTRO, 108 if wide else 50):
        out.append(t(0, y + 12, line, 16, c["body"]))
        y += 25
    y += 8
    out.append(f'<rect x=".5" y="{y}" width="{round(len(CERT) * 7.2) + 18}" height="24" rx="6" fill="{c["chip"]}" stroke="{c["rule"]}"/>'
               + t(10, y + 16, CERT, 12, c["title"], MONO))
    y += 24

    heading("$ ls projects/")
    for i, (name, status, lines, tech) in enumerate(PROJECTS):
        x, dy = (419 * (i % 2), 162 * (i // 2)) if wide else (0, 159 * i)
        link = "↗" in status
        out.append(f'<g transform="translate({x} {y + dy})"><path fill="url(#surf)" d="{CARD}"/>'
                   + t(20, 34, name, 19, c["title"], extra='font-weight="600"')
                   + t(388, 33, status, 12, "url(#tint)" if link else c["muted"], MONO, 'text-anchor="end"')
                   + "".join(t(20, 64 + k * 21, line, 14.5, c["body"]) for k, line in enumerate(lines))
                   + f'<path stroke="{c["dots"]}" stroke-opacity=".12" stroke-width="2" stroke-dasharray="4 4" d="M20 106H388"/>'
                   + t(20, 129, tech, 12.5, "url(#tint)", MONO) + "</g>")
    y += 162 * 2 - 15 if wide else 159 * len(PROJECTS) - 12

    heading("$ cat toolbox")
    for i, (name, lines) in enumerate(TOOLS.items()):
        x, dy = (419 * (i % 2), 96 * (i // 2)) if wide else (0, 90 * i)
        out.append(f'<g transform="translate({x} {y + dy})">'
                   f'<rect x="0" y="4" width="4" height="70" fill="{surfs[0]}">{fade(surfs)}</rect>'
                   + t(16, 19, "~/" + name, 13, tints[0], MONO, inner=fade(tints))
                   + "".join(t(16, 44 + k * 22, line, 14.5, c["title"]) for k, line in enumerate(lines)) + "</g>")
    y += 96 * 3 - 14 if wide else 90 * len(TOOLS) - 14

    defs = "".join(gradient(gid, 407, 147, col[1:] + col[:1], col) for gid, col in (("tint", tints), ("surf", surfs)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y + 8}" viewBox="0 0 {width} {y + 8}">'
            f"<defs>{defs}</defs>{''.join(out)}</svg>")

def still(svg):
    """Drop every animation: what is left is the first scene, frozen."""
    return re.sub(r"<animate(Transform)?\b[^>]*/>", "", svg)

banner = (ASSETS / "banner.svg").read_text(encoding="utf-8")
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)
for theme in THEMES:
    for size, width in (("desktop", 826), ("phone", 407)):
        svg = page(theme, width, banner)
        for name, data in ((f"{size}-{theme}", svg), (f"{size}-{theme}-still", still(svg))):
            parseString(data)
            (OUT / f"{name}.svg").write_text(data, encoding="utf-8")
print("page:", ", ".join(f"{f.name} {f.stat().st_size // 1024}KB" for f in sorted(OUT.glob("*-dark.svg"))))

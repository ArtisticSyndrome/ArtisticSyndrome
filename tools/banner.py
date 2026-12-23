"""Rebuild the profile banner:  python tools/banner.py   (needs Pillow)
Scenes are assets/scenes/*.png, all 1140x196 on a 2px grid, finished art, shown in filename order.
Writes assets/banner.svg, which page.py embeds (git-ignored: it is only a build step)."""
import base64, io, math, random
from pathlib import Path
from xml.dom.minidom import parseString
from PIL import Image, ImageChops, ImageFilter, ImageOps
from timing import CYCLE, DUR, SEG, gradient, steps

from banner_colours import SAMURAI                        # change it there

ASSETS = Path(__file__).resolve().parent.parent / "assets"
W, H = 1140, 196
CENTRE = 612                                               # text axis, clear of the desk lamp
NAME, SUB = "VEDANT WAGH", "SDE · AI · CLOUD"

SAMURAI_STYLES = {  # colorize ramp (None = as drawn, black and white), text, falling leaves
    "kurosawa": (None, (18, 16, 18), (176, 30, 40)),
    "forest":   (("#06130d", "#3d6a4c", "#d9e8cc"), (8, 24, 16), (184, 54, 46)),
    "ginkgo":   (("#1d0f05", "#a8621a", "#f8e3a8"), (36, 18, 6), (246, 178, 36)),
}

GLYPHS = {  # 5x7, one number per row
 "A": (14,17,17,31,17,17,17), "C": (14,17,16,16,16,17,14), "D": (30,17,17,17,17,17,30), "E": (31,16,16,30,16,16,31),
 "F": (31,16,16,30,16,16,16), "G": (14,17,16,23,17,17,15), "H": (17,17,17,31,17,17,17), "I": (14,4,4,4,4,4,14),
 "L": (16,16,16,16,16,16,31), "N": (17,25,21,19,17,17,17), "O": (14,17,17,17,17,17,14), "R": (30,17,17,30,20,18,17),
 "S": (15,16,16,14,1,1,30), "T": (31,4,4,4,4,4,4), "U": (17,17,17,17,17,17,14), "V": (17,17,17,17,17,10,4),
 "W": (17,17,17,21,21,21,10), " ": (0,)*7, "·": (0,0,0,4,0,0,0), ">": (8,4,2,1,2,4,8), "_": (0,0,0,0,0,0,31),
}

# ---------- other colour moods for the samurai scene ----------
def hue_mask(h, lo, hi):
    deg = lambda d: round(d * 255 / 360)
    return h.point(lambda x: 255 if deg(lo) <= x <= deg(hi) else 0)

def samurai(art, style):
    ramp, _, leaf = SAMURAI_STYLES[style]
    if not ramp:
        return art
    out = ImageOps.colorize(art.convert("L"), ramp[0], ramp[2], mid=ramp[1])
    h, s, v = art.convert("HSV").split()                  # blossoms, sun and torii keep a colour
    red = ImageChops.multiply(ImageChops.lighter(hue_mask(h, 320, 360), hue_mask(h, 0, 10)),
                              s.point(lambda x: 255 if x > 100 else 0))
    accent = ImageOps.colorize(v, (20, 4, 6) if style != "ginkgo" else (60, 30, 0),
                               tuple(min(255, round(c * 1.2)) for c in leaf))
    return Image.composite(accent, out, red)

def lum(p):
    return .3 * p[0] + .6 * p[1] + .1 * p[2]

sprites = {}

def png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def lift_clouds(im):
    """Cut the three sky clouds out of the graded scene and rebuild the plain sky and sun behind them."""
    disc = lambda x, y, r: (x - 946) ** 2 + (y - 55) ** 2 < r ** 2
    src = im.copy()
    plain = lambda x, y: src.getpixel((946, 24) if disc(x, y, 48) else (770, y))   # sun, else clear sky in that row
    mask, hole = Image.new("L", im.size), Image.new("L", im.size)
    for x0, y0, x1, y1 in ((785, 25, 935, 60), (940, 62, 1070, 90), (1010, 30, 1138, 62)):
        for x in range(x0, x1):
            for y in range(y0, y1):
                r, g, b = src.getpixel((x, y))
                rim = disc(x, y, 52) and not disc(x, y, 43)     # the sun's soft edge is not cloud
                sky = src.getpixel((770, y))
                if lum((r, g, b)) > lum(sky if rim else plain(x, y)) + 10 and r < g + 40:
                    mask.putpixel((x, y), 255)
                    hole.putpixel((x, y), 255)
                elif r > g + 40 and not disc(x, y, 49):                            # red fringe left by the grade
                    hole.putpixel((x, y), 255)
    for y in range(20, 95):                      # clouds are long and flat: drop stray flecks by the sun
        run = []
        for x in range(770, W):
            if mask.getpixel((x, y)):
                run.append(x)
                continue
            if len(run) < 7 and any(disc(k, y, 52) for k in run):
                for k in run:
                    mask.putpixel((k, y), 0)
            run = []
    sprite = Image.new("RGBA", im.size)
    sprite.paste(src, (0, 0), mask)
    hole = hole.filter(ImageFilter.MaxFilter(5))
    for x, y in ((x, y) for x in range(770, W) for y in range(20, 95) if hole.getpixel((x, y))):
        im.putpixel((x, y), plain(x, y))
    sprites["clouds"] = sprite

def steam(im):
    """Lift the still steam off the coffee cup; it goes back as a few swaying frames."""
    original = im.convert("L")
    mask = Image.new("L", im.size)
    for x in range(434, 462):
        for y in range(112, 150):
            if original.getpixel((x, y)) > original.getpixel((434, y)) + 14:
                mask.putpixel((x, y), 255)
    wisp = Image.new("RGBA", im.size)
    wisp.paste(im, (0, 0), mask)
    hole = mask.filter(ImageFilter.MaxFilter(5))
    for y in range(110, 146):                    # plain wall again, blended from both sides; stops above the mug
        a, b = im.getpixel((430, y)), im.getpixel((466, y))
        for x in range(431, 466):
            if hole.getpixel((x, y)):
                im.putpixel((x, y), tuple(round(p + (q - p) * (x - 430) / 36) for p, q in zip(a, b)))
    crop = wisp.crop((428, 104, 470, 150))
    frames = []
    for f in range(6):
        frame = Image.new("RGBA", crop.size)
        for y in range(0, crop.height, 2):
            sway = round(math.sin(y / 7 + f * math.tau / 6) * (1 - y / crop.height) * 4)
            frame.paste(crop.crop((0, y, crop.width, y + 2)), (sway, y))
        frames.append(frame)
    sprites["steam"] = frames

def prepare(name, im):
    """Lift out the parts that move on their own."""
    if name == "2-samurai":
        im = samurai(im, SAMURAI)
        lift_clouds(im)
    elif name == "3-cozy":
        steam(im)
    return im

# ---------- SVG layers: scenery, small movements, then the text on top ----------
def box(x, y, w, h, colour, inner=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{colour}">{inner}</rect>'

def rgb(c):
    return "#%02x%02x%02x" % c

def text(s, y, cell, colour, x=None):
    x = CENTRE - (len(s) * 6 - 1) * cell // 2 if x is None else x
    d = "".join(f"M{x + (i * 6 + c) * cell} {y + r * cell}h{cell}v{cell}h-{cell}z"
                for i, ch in enumerate(s) for r, bits in enumerate(GLYPHS[ch])
                for c in range(5) if bits >> (4 - c) & 1)
    return f'<path fill="{colour}" d="{d}"/>'

def loop(attr, values, seconds, begin=0, extra=""):
    return f'<animate attributeName="{attr}" values="{values}" dur="{seconds:.2f}s" begin="-{begin:.2f}s" repeatCount="indefinite" {extra}/>'

def effects(name):
    r = random.Random(4)
    out = ""
    if name == "1-cyberpunk":                              # stars
        for i in range(14):
            out += box(r.randrange(330, 900), r.randrange(6, 44), 2, 2, "#b9b0e8",
                       loop("opacity", "0;1;1;1", 2.4, i * .6, 'calcMode="discrete"'))
    elif name == "2-samurai":                              # falling leaves
        leaf = rgb(SAMURAI_STYLES[SAMURAI][2])
        # clouds: still until this scene has fully arrived, drift, snap back while it is off screen
        drift = (f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;-16 0;0 0;0 0" '
                 f'keyTimes="0;0.33333;0.66666;0.66667;1" {DUR}/>')
        out += f'<g><image width="{W}" height="{H}" href="{png(sprites["clouds"])}"/>{drift}</g>'
        for _ in range(14):
            x, v = r.randrange(60, 420), r.choice((1, 2))
            move = (f'<animateTransform attributeName="transform" type="translate" from="0 -8" to="98 {H}" '
                    f'dur="{9.8 / v:.2f}s" begin="-{r.uniform(0, 9.8):.2f}s" repeatCount="indefinite"/>')
            out += f"<g>{box(x, 0, 6, 4, leaf)}{move}</g>"
    else:                                                  # steam, then rain in the two window panes
        for f, frame in enumerate(sprites["steam"]):
            on = ";".join("1" if k == f else "0" for k in range(6))
            out += (f'<image x="428" y="104" width="{frame.width}" height="{frame.height}" href="{png(frame)}" opacity="{int(not f)}">'
                    + loop("opacity", on, 1.8, 0, 'calcMode="discrete"') + "</image>")
        for x0, x1 in ((868, 998), (1022, 1122)):
            for _ in range(22):
                out += box(r.randrange(x0, x1), 0, 2, 8, "#7a84ba", loop("y", "6;126", 1.1, r.uniform(0, 1.1)))
    return out

def layer(name, art):
    colour = rgb(SAMURAI_STYLES[SAMURAI][1]) if name == "2-samurai" else "#ece0d8"
    cursor = f'<g>{text("_", 148, 3, colour, x=615)}{loop("opacity", "1;0", 1.2, 0, chr(99) + "alcMode=" + chr(34) + "discrete" + chr(34))}</g>'
    return (f'<g id="s{{n}}"><image width="{W}" height="{H}" href="{png(art)}"/>'
            + effects(name) + text(NAME, 46, 6, colour) + text(SUB, 108, 3, colour)
            + text(">", 148, 3, colour, x=594) + cursor + "</g>")

scenes = [(p.stem, prepare(p.stem, Image.open(p).convert("RGB")))
          for p in sorted((ASSETS / "scenes").glob("*.png"))]
assert len(scenes) == 3 and all(art.size == (W, H) for _, art in scenes), "need three 1140x196 scenes"

def shown(n, ahead):
    """A scene, visible only during the segment where it is the old one (ahead=0) or the new one (1)."""
    values = [int((seg + ahead) % 3 == n) for seg in range(3)]
    return f'<use href="#s{n}" opacity="{values[0]}">{steps("opacity", values)}</use>'

defs = "".join(layer(name, art).replace("{n}", str(n)) for n, (name, art) in enumerate(scenes))
mask = (gradient("sweep", W, H, ["#fff"] * 3, ["#000"] * 3)
        + f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">{box(0, 0, W, H, "url(#sweep)")}</mask>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges">'
       f'<defs>{defs}{mask}</defs>' + "".join(shown(n, 0) for n in range(3))
       + '<g mask="url(#m)">' + "".join(shown(n, 1) for n in range(3)) + "</g></svg>")
parseString(svg)
(ASSETS / "banner.svg").write_text(svg, encoding="utf-8")

print(f"banner.svg: {len(svg) // 1024} KB")

"""Rebuild the profile banner:  python tools/banner.py   (needs Pillow)
Scenes are assets/scenes/*.png, all 1140x196, shown in filename order.
Writes assets/banner.svg, which page.py embeds (git-ignored: it is only a build step)."""
import base64, io, math, random
from pathlib import Path
from xml.dom.minidom import parseString
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from timing import CYCLE, DUR, SEG, gradient, steps

from banner_colours import SAMURAI                        # change it there

ASSETS = Path(__file__).resolve().parent.parent / "assets"
W, H = 1140, 196
CENTRE = 612                                               # text axis, clear of the desk lamp
NAME, SUB = "VEDANT WAGH", "SDE · AI · CLOUD"

SAMURAI_STYLES = {  # colorize ramp (None = black and white), text, falling leaves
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

# ---------- colour mood per scene (the drawing itself is unchanged) ----------
def hue_mask(h, lo, hi):
    deg = lambda d: round(d * 255 / 360)
    return h.point(lambda x: 255 if deg(lo) <= x <= deg(hi) else 0)

def recolour(art, lo, hi, to, sat, val=1.0):
    h, s, v = art.convert("HSV").split()
    mask = hue_mask(h, lo, hi)
    h2 = Image.composite(Image.new("L", art.size, round(to * 255 / 360)), h, mask)
    s2 = Image.composite(s.point(lambda x: min(255, round(x * sat))), s, mask)
    v2 = Image.composite(v.point(lambda x: min(255, round(x * val))), v, mask)
    return Image.merge("HSV", (h2, s2, v2)).convert("RGB")

def samurai(art, style):
    ramp, _, leaf = SAMURAI_STYLES[style]
    grey = ImageEnhance.Contrast(art.convert("L")).enhance(1.15)
    out = ImageOps.colorize(grey, ramp[0], ramp[2], mid=ramp[1]) if ramp else grey.convert("RGB")
    h, s, v = art.convert("HSV").split()                  # blossoms, sun and torii keep a colour
    red = ImageChops.multiply(ImageChops.lighter(hue_mask(h, 320, 360), hue_mask(h, 0, 10)),
                              s.point(lambda x: 255 if x > 100 else 0))
    red.paste(0, (90, 70, 256, 196))                      # not the skin of the person sitting there
    accent = ImageOps.colorize(v, (20, 4, 6) if style != "ginkgo" else (60, 30, 0),
                               tuple(min(255, round(c * 1.2)) for c in leaf))
    return Image.composite(accent, out, red)

def grade(name, art):
    if name == "1-cyberpunk":                              # electric blue night, pink neon
        return recolour(art, 215, 310, 231, 1.22)
    if name == "2-samurai":
        return samurai(art, SAMURAI)
    out = recolour(art, 205, 352, 14, 1.04, 1.07)          # lo-fi: terracotta lamp light
    out.paste(art.crop((850, 0, 1134, 140)), (850, 0))     # rainy window stays blue
    return out

# ---------- the cat: one grey-and-white cat, cut from the original art ----------
GREY, WHITE = (122, 118, 134), (236, 230, 226)

def lum(p):
    return .3 * p[0] + .6 * p[1] + .1 * p[2]

def blob(art, box, test):
    """Largest connected patch of pixels in box that pass test, holes filled."""
    x0, y0, x1, y1 = box
    todo = {(x, y) for x in range(x0, x1) for y in range(y0, y1) if test(lum(art.getpixel((x, y))))}
    best = set()
    while todo:
        patch, stack = set(), [todo.pop()]
        while stack:
            x, y = stack.pop()
            patch.add((x, y))
            for n in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if n in todo:
                    todo.remove(n)
                    stack.append(n)
        best = max(best, patch, key=len)
    mask = Image.new("L", (x1 - x0 + 2, y1 - y0 + 2))
    for x, y in best:
        mask.putpixel((x - x0 + 1, y - y0 + 1), 255)
    ImageDraw.floodfill(mask, (0, 0), 128)
    return {(x + x0 - 1, y + y0 - 1) for x in range(mask.width) for y in range(mask.height) if mask.getpixel((x, y)) != 128}

def sleeper():
    """The cozy scene's sleeping cat, repainted: grey back, white face and front."""
    art = Image.open(ASSETS / "scenes" / "3-cozy.png").convert("RGB")
    body = blob(art, (478, 146, 584, 185), lambda v: v > 92)
    edge = {(x + i, y + j) for x, y in body for i in range(-2, 3) for j in range(-2, 3)}
    cut = Image.new("RGBA", art.size)
    for x, y in edge:
        r, g, b = art.getpixel((x, y))
        v = lum((r, g, b))
        if (x, y) in body and v > 92:
            back = (x >= 520 and y < 177) or (x < 520 and y < 162)
            base, ref = (GREY, 165) if back else (WHITE, 172)
            k = max(.74, min(1.06, v / ref))
            r, g, b = (min(255, round(c * k)) for c in base)
        else:
            r, g, b = (30, 22, 34)
        cut.putpixel((x, y), (r, g, b, 255))
    return cut.crop(cut.getbbox())

def rooftop_cat(original, im):
    """The reference's sitting cat, seen from behind, given a coat."""
    body = blob(original, (247, 120, 292, 181), lambda v: v < 34)
    top, bottom = min(y for _, y in body), max(y for _, y in body)
    rows = {}
    for x, y in body:
        lo, hi = rows.get(y, (x, x))
        rows[y] = (min(lo, x), max(hi, x))
    for x, y in body:
        lo, hi = rows[y]
        t = (x - lo) / max(1, hi - lo)
        k = .78 + .34 * t                                   # lit from the city side
        colour = tuple(min(255, round(c * k)) for c in GREY)
        cheek = top + 12 <= y <= top + 21 and (x - lo < 4 or hi - x < 4)
        paws = y > bottom - 6 and .18 < t < .82
        if cheek or paws:
            colour = tuple(round(c * (.86 + .14 * t)) for c in WHITE)
        im.putpixel((x, y), colour)
    d = ImageDraw.Draw(im)
    mid = sum(rows[bottom - 3]) // 2
    d.line([(mid, bottom - 14), (mid, bottom - 1)], fill=(86, 80, 100), width=2)       # between the hind legs
    d.line([(rows[bottom - 2][1] - 2, bottom - 1), (rows[bottom - 2][1] + 12, bottom - 1)], fill=GREY, width=4)
    d.rectangle([rows[bottom - 2][1] + 12, bottom - 3, rows[bottom - 2][1] + 17, bottom], fill=WHITE)

def sitting():
    """The rooftop's sitting cat, painted the same way and cut out to sit somewhere else."""
    roof = Image.open(ASSETS / "scenes" / "1-cyberpunk.png").convert("RGB")
    painted = roof.copy()
    rooftop_cat(roof, painted)
    changed = ImageChops.difference(roof, painted).convert("L").point(lambda v: 255 if v else 0)
    changed = changed.crop((246, 116, 314, 182))
    outline = changed.filter(ImageFilter.MaxFilter(5))
    cut = Image.new("RGBA", changed.size)
    cut.paste((26, 20, 24, 255), (0, 0), outline)
    cut.paste(painted.crop((246, 116, 314, 182)), (0, 0), changed)
    return cut.crop(cut.getbbox())

def ronin_cat():
    """The sitting cat for Kurosawa: ink-and-white coat, red collar, straw ronin hat."""
    cat = sitting()
    for x in range(cat.width):
        for y in range(cat.height):
            r, g, b, a = cat.getpixel((x, y))
            v = lum((r, g, b))
            if a:
                c = (234, 232, 230) if v > 175 else (14, 12, 14) if v < 40 else (round(v * .42),) * 3
                cat.putpixel((x, y), c + (255,))
    out = Image.new("RGBA", (cat.width + 12, cat.height + 6))
    out.paste(cat, (6, 6))
    row = [x for x in range(cat.width) if cat.getpixel((x, 9))[3]]       # middle of the head
    mid = 6 + (min(row) + max(row)) // 2
    d = ImageDraw.Draw(out)
    d.rectangle([mid - 8, 27, mid + 7, 28], fill=(176, 30, 40))           # collar
    ink, straw, shade, red = (14, 12, 14), (190, 186, 178), (128, 124, 118), (176, 30, 40)
    for i, half in enumerate((3, 6, 9, 12, 16)):                          # cone, in 2px steps
        y = 2 + i * 2
        d.rectangle([mid - half - 1, y - 1, mid + half, y + 2], fill=ink)
    for i, half in enumerate((3, 6, 9, 12, 16)):
        y = 2 + i * 2
        d.rectangle([mid - half, y, mid + half - 1, y + 1], fill=red if i == 2 else straw)
        d.rectangle([mid + half // 3, y, mid + half - 1, y + 1], fill=(130, 22, 32) if i == 2 else shade)
    return out

def same_man(im):
    """Give the samurai the head from the rooftop, so it reads as the same person in every scene."""
    roof = Image.open(ASSETS / "scenes" / "1-cyberpunk.png").convert("RGB")
    old = Image.open(ASSETS / "scenes" / "2-samurai.png").convert("RGB")
    head = blob(old, (150, 62, 202, 97), lambda v: v < 155)              # topknot off, sky back in
    gone = {(x + i, y + j) for x, y in head for i in range(-2, 3) for j in range(-2, 3) if y + j < 97}
    for x, y in gone:
        side = x
        while (side, y) in gone:
            side -= 1
        im.putpixel((x, y), im.getpixel((side - 2, y)))
    mask = Image.new("L", roof.size)
    for x in range(138, 200):
        for y in range(58, 101):
            r, g, b = roof.getpixel((x, y))
            if lum((r, g, b)) < 27 or (r > 85 and r > b and x > 170 and y > 82):   # hair, or face
                mask.putpixel((x, y), 255)
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    box_ = mask.getbbox()
    grey = ImageEnhance.Contrast(roof.crop(box_).convert("L")).enhance(1.15).convert("RGB")
    size = (round(grey.width * .9), round(grey.height * .9))
    at = (190 - round((184 - box_[0]) * .9), 96 - round((93 - box_[1]) * .9))   # face on face
    im.paste(grey.resize(size, Image.NEAREST), at, mask.crop(box_).resize(size, Image.NEAREST))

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
                if lum((r, g, b)) > (lum(sky) - 8 if rim else lum(plain(x, y)) + 10) and r < g + 40:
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
    original = Image.open(ASSETS / "scenes" / "3-cozy.png").convert("L")
    wall = im.filter(ImageFilter.MedianFilter(13))
    mask = Image.new("L", im.size)
    for x in range(434, 462):
        for y in range(112, 150):
            if original.getpixel((x, y)) > original.getpixel((434, y)) + 14:
                mask.putpixel((x, y), 255)
    wisp = Image.new("RGBA", im.size)
    wisp.paste(im, (0, 0), mask)
    im.paste(wall, (0, 0), mask.filter(ImageFilter.MaxFilter(3)))
    crop = wisp.crop((428, 104, 470, 150))
    frames = []
    for f in range(6):
        frame = Image.new("RGBA", crop.size)
        for y in range(0, crop.height, 2):
            sway = round(math.sin(y / 7 + f * math.tau / 6) * (1 - y / crop.height) * 4)
            frame.paste(crop.crop((0, y, crop.width, y + 2)), (sway, y))
        frames.append(frame)
    sprites["steam"] = frames

def place_cat(name, im):
    if name == "1-cyberpunk":
        rooftop_cat(Image.open(ASSETS / "scenes" / "1-cyberpunk.png").convert("RGB"), im)
        return im
    if name == "2-samurai":
        same_man(im)
        lift_clouds(im)
    else:
        steam(im)
    cat = ronin_cat() if name == "2-samurai" else sleeper()
    x, floor = (258, 190) if name == "2-samurai" else (None, None)
    if name == "3-cozy":                                     # same spot it always slept
        box = Image.open(ASSETS / "scenes" / "3-cozy.png").convert("RGB")
        body = blob(box, (478, 146, 584, 185), lambda v: v > 92)
        x, floor = min(px for px, _ in body) - 2, max(py for _, py in body) + 3
    else:                                                    # lies beside me, with a soft shadow
        shade = Image.new("L", im.size)
        ImageDraw.Draw(shade).ellipse([x - 2, floor - 7, x + cat.width + 4, floor + 4], fill=110)
        im.paste((48, 30, 52), (0, 0), shade.filter(ImageFilter.GaussianBlur(2)))
    im.paste(cat, (x, floor - cat.height), cat)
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
    buf = io.BytesIO()
    art.quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, "PNG", optimize=True)
    colour = rgb(SAMURAI_STYLES[SAMURAI][1]) if name == "2-samurai" else "#ece0d8"
    cursor = f'<g>{text("_", 148, 3, colour, x=615)}{loop("opacity", "1;0", 1.2, 0, chr(99) + "alcMode=" + chr(34) + "discrete" + chr(34))}</g>'
    return (f'<g id="s{{n}}"><image width="{W}" height="{H}" href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'
            + effects(name) + text(NAME, 46, 6, colour) + text(SUB, 108, 3, colour)
            + text(">", 148, 3, colour, x=594) + cursor + "</g>")

scenes = [(p.stem, place_cat(p.stem, grade(p.stem, Image.open(p).convert("RGB"))))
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

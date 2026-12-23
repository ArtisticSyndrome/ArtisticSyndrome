"""One clock for the banner and the cards, so they sweep at the same moment."""
HOLD, FADE, SOFT = 6600, 840, .35          # ms on a scene, ms of wipe, softness of its edge
SEG = HOLD + FADE
CYCLE = 3 * SEG
DUR = f'dur="{CYCLE}ms" repeatCount="indefinite"'

def _offsets():
    at, lead, tail = [], [], []
    for n in range(3):
        start = n * SEG + HOLD
        at += [n * SEG, start, start + FADE * SOFT / (1 + SOFT), start + FADE / (1 + SOFT), (n + 1) * SEG]
        lead += [0, 0, 0, 1 - SOFT, 1]
        tail += [0, 0, SOFT, 1, 1]
    join = lambda v: ";".join(f"{x:g}" for x in v)
    times = ";".join(f"{t / CYCLE:.5f}" for t in at)
    return tuple(f'<animate attributeName="offset" values="{join(v)}" keyTimes="{times}" {DUR}/>' for v in (lead, tail))

LEAD, TAIL = _offsets()

def steps(attr, values):
    """Switch attr to the next of three values at the start of each segment."""
    return (f'<animate attributeName="{attr}" values="{";".join(map(str, values))}" '
            f'keyTimes="0;0.33333;0.66667" calcMode="discrete" {DUR}/>')

def gradient(gid, w, h, new, old):
    """Top right to bottom left. new and old are the colour of each segment (lists of three)."""
    out = (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="1" y1="0" x2="0" y2="1" '
           f'gradientTransform="scale({w} {h})">')
    for offset, anim, cols in ((0, "", new), (0, LEAD, new), (0, TAIL, old), (1, "", old)):
        change = steps("stop-color", cols) if len(set(cols)) > 1 else ""
        out += f'<stop offset="{offset}" stop-color="{cols[0]}">{change}{anim}</stop>'
    return out + "</linearGradient>"

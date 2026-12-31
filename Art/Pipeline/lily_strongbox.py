"""The walking strongbox, second round of the machine that may visit her (Design/walker.md), after the user's review of the crabs:
less crab, metal plates in her orange red, with her teal, emerald, dark claws and tan as accents. Original design: the chest IS
the body; it looks out from under its own lid, and the lid is how it shows what it feels.
Usage: python -I lily_strongbox.py <out_dir>   -> strongbox_sheet.png. Nothing here goes into the game yet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lily_pixels import MAT
from lily_round import form, smooth
from lily_walker import CX, GR, H, W, blank, c, flip, grow, paint, put

LINE = "3a1216"
MAT.update({"sb_red": ("ee6a4d", "d9432e", "a82f29", LINE), "sb_far": ("b2332a", "8c2826", "661e20", "2a1014"),
            "sb_teal": ("59b8b0", "2c8a8a", "1f6168", "113d44"), "sb_tan": ("f6d8bb", "dfb591", "b07a52", LINE),
            "sb_dark": ("6a5a60", "42343c", "2a1f26", "160e12"), "sb_gold": ("f6cf72", "e0a93b", "a8742a", "4a2c14"),
            "sb_in": ("23454a", "14282e", "0d1a20", "0a1216"), "sb_gem": ("c8f6d8", "4fc48a", "1f8a5c", "0f4034")})
GLINT = (255, 190, 160, 255)
YY, XX = np.mgrid[0:H, 0:W]


def leg(cv, hip, knee, ankle, foot, far=False, k=1.0):
    """Digitigrade like hers: a round plated thigh, a dark joint, a shin plate, three dark claws."""
    plate = "sb_far" if far else "sb_red"
    for f in (list, flip):
        for dx in (-3.6, 3.2, -0.2):
            form(cv, f([(foot[0] + dx * 0.6, foot[1] - 1.6, 1.7 * k), (foot[0] + dx, foot[1], 0.9)]), "sb_dark")
        form(cv, f([(*ankle, 1.9 * k), (foot[0], foot[1] - 3, 2.3 * k)]), "sb_dark")
        form(cv, f([(*knee, 3 * k), ((knee[0] + ankle[0]) / 2, (knee[1] + ankle[1]) / 2, 3.1 * k), (*ankle, 2.3 * k)]), plate)
        form(cv, f([(*hip, 4 * k), ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 - 1, 6.4 * k), (*knee, 4.4 * k)]), plate)
        x, y, _ = f([(*knee, 1)])[0]
        form(cv, [(x, y + 0.5, 1.9 * k)], "sb_teal" if not far else "sb_dark")


def tail(cv, pts):
    """One tapering plated tail, tan underneath, an emerald at its end."""
    x, y, _ = pts[-1]
    form(cv, [(x, y, 1.6), (x + 1, y - 4, 2.4), (x + 0.5, y - 8, 0.5)], "sb_gem")
    form(cv, pts, "sb_red")
    s = smooth(pts)
    for i in range(6, len(s) - 3, 7):                             # the plates' edges
        (x, y, r), (nx, ny, _) = s[i], s[i + 1]
        n = max(0.1, np.hypot(nx - x, ny - y))
        for t in np.linspace(-r, r, 12):
            put(cv, x - (ny - y) / n * t, y + (nx - x) / n * t, c("sb_red", 2))


def rivet(cv, x, y, mat="sb_dark"):
    put(cv, x, y, c(mat, 1)); put(cv, x - 1, y - 1, GLINT)


def eyes(cv, y, h, look="open"):
    for side in (-1, 1):
        ex = CX + side * 11
        eye = (np.abs(XX - ex) / 4.2) ** 2 + (np.abs(YY - y) / h) ** 2 <= 1
        cv.px[eye] = c("sb_gem", 1)
        cv.px[eye & (YY > y + h * 0.35)] = c("sb_gem", 2)
        if look == "open":
            cv.px[(np.abs(XX - ex) <= 1) & (np.abs(YY - y) <= h * 0.55)] = c("sb_in", 2)      # a slit pupil, wide in the dark
            for dx, dy in ((-2, -1), (-2, -2), (-1, -2)):
                if eye[int(y + dy), int(ex + dx)]:
                    put(cv, ex + dx, y + dy, (255, 255, 255, 255))


def box(cv, top, bottom):
    """The lower half: a red tub that narrows downward, a tan front plate, an emerald for a lock."""
    half = 29 - (YY - top) * 0.22
    tub = (np.abs(XX - CX) <= half) & (YY >= top) & (YY <= bottom) & ~((np.abs(XX - CX) > half - 3) & (YY > bottom - 2))
    paint(cv, tub, np.where(XX < CX - 17, 0, np.where((XX > CX + 19) | (YY > bottom - 4), 2, 1)), "sb_red")
    rim = tub & (YY <= top + 3)
    for i, t in ((0, 0), (1, 1), (2, 1), (3, 2)):
        cv.px[rim & (YY == top + i)] = c("sb_teal", t)
    front = (np.abs(XX - CX) <= 13 - np.clip(YY - top - 12, 0, 9) * 0.9) & (YY >= top + 6) & (YY <= bottom - 1)
    paint(cv, front, np.where(YY < top + 9, 0, np.where(XX > CX + 6, 2, 1)), "sb_tan")
    for y in (top + 12, top + 17):                                # belly plates, as on her
        cv.px[front & (YY == y)] = c("sb_tan", 2)
    form(cv, [(CX, top + 3, 3.4)], "sb_gold")
    form(cv, [(CX, top + 3, 1.7)], "sb_gem", outline=False)
    for s in (-1, 1):
        for dx, dy in ((0, 0), (3, 2), (0, 4)):                   # her freckles
            put(cv, CX + s * (18 + dx), top + 8 + dy, c("sb_tan", 0))


def lid(cv, low):
    """The upper half: three curved plates, teal straps between them, two small fangs on its rim."""
    m = (np.abs((XX - CX) / 32) ** 2.7 + np.abs((YY - low) / 21) ** 2.3 <= 1) & (YY <= low)
    m &= np.roll(m, 1, 1) | np.roll(m, -1, 1)
    up = low - YY
    paint(cv, m, np.where(up > 14.5 + (CX - XX) * 0.05, 0, np.where((up < 6) | (XX > CX + 25), 2, 1)), "sb_red")
    inner = m & ~grow(~m)
    for s in (-1, 1):                                             # straps bend with the lid
        x = CX + s * (15 - np.clip(up - 10, 0, 12) * 0.16)
        strap = m & (np.abs(XX - x) <= 2)
        cv.px[m & (np.abs(XX - x) <= 3)] = c("sb_red", 3)
        cv.px[strap] = c("sb_teal", 1)
        cv.px[strap & (XX < x - 1)] = c("sb_teal", 0)
        cv.px[strap & (up < 6)] = c("sb_teal", 2)
    for x0, x1, y in ((CX - 9, CX + 1, 16), (CX + 4, CX + 5, 16), (CX - 25, CX - 21, 12), (CX + 20, CX + 22, 13)):     # glints on metal
        cv.px[inner & (XX >= x0) & (XX <= x1) & (up == y)] = GLINT
    cv.px[inner & (np.abs(XX - CX) <= 10) & (up == 9)] = c("sb_red", 2)              # an overlapping plate edge
    for i, t in ((3, 0), (2, 1), (1, 1), (0, 2)):
        cv.px[m & (up == i)] = c("sb_red", t)
    cv.px[inner & (up == 4)] = c("sb_red", 3)
    for x in (CX - 27, CX - 9, CX + 9, CX + 27):
        rivet(cv, x, low - 7)
    for s in (-1, 1):
        for i in range(4):
            w = 1 if i < 2 else 0
            for dx in range(-w, w + 1):
                put(cv, CX + s * 22 + dx, low + 1 + i, c("sb_tan", 0 if dx <= 0 else 1))


def horns(cv, y):
    """Hers: thick at the root, swept outward and back."""
    for f in (list, flip):
        form(cv, f([(44, y, 4), (36, y - 7, 3.2), (27, y - 10, 2.1), (20, y - 9, 0.5)]), "sb_far")
        form(cv, f([(45, y + 1, 4)]), "sb_gold")


def strongbox(mood="curious"):
    gap, sink = {"curious": (12, 0), "excited": (24, 0), "shy": (5, 9)}[mood]
    cv, top = blank(), 53 + sink
    bottom, low = top + 23, top - gap
    if mood == "shy":
        tail(cv, [(92, 70, 4), (103, 66, 3.6), (112, 68, 2.8), (118, 64, 1.9)])
        leg(cv, (42, 74), (27, 74), (21, 81), (17, GR - 2), far=True, k=0.9)
    else:
        lift = -4 if mood == "excited" else 0
        tail(cv, [(90, 66, 4.6), (101, 66, 4.2), (109, 58 + lift, 3.4), (111, 48 + lift, 2.5), (107, 41 + lift, 1.8)])
        leg(cv, (42, 64), (24, 60), (18, 73), (13, GR - 4), far=True, k=0.95)
    inside = (np.abs(XX - CX) <= 28) & (YY >= low - 1) & (YY <= top)
    paint(cv, inside, np.where(YY < low + 3, 2, 1), "sb_in")
    if mood == "excited":                                         # what it has been saving
        eyes(cv, low + 8, 5)
        for x, y, r in ((44, 0, 2.6), (87, 0, 2.4), (52, 0, 2.8), (61, 1, 2.6), (70, 0, 2.8), (79, 1, 2.6)):
            form(cv, [(x, top - 2 + y, r)], "sb_gold")
        for x, h, lean in ((48, 8, -2), (66, 9, 0), (84, 8, 2)):
            form(cv, [(x, top - 3, 2.2), (x + lean * 0.5, top - h * 0.7, 1.8), (x + lean, top - h - 1, 0.5)], "sb_gem")
    elif mood == "curious":
        eyes(cv, low + 6, 4.4)
    box(cv, top, bottom)
    lid(cv, low)
    horns(cv, low - 12)
    if mood == "shy":
        for side in (-1, 1):                                      # two glimmers in the crack
            cv.px[(np.abs(XX - CX - side * 11) <= 3) & (YY >= low + 2) & (YY <= low + 3)] = c("sb_gem", 1)
        leg(cv, (44, 82), (33, 81), (30, 85), (27, GR - 1), k=0.8)
    else:
        leg(cv, (44, 72), (31, 69), (29, 80), (26, GR - 1))
    return cv


SHOWN = (("Curious", "curious"), ("Excited: shows its hoard", "excited"), ("Shy: shuts itself", "shy"))


def sheet(out):
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    pad, z = 24, 4
    size = (3 * W * z + 4 * pad, 60 + H * z + 90 + 290)
    im = Image.new("RGBA", size, (236, 232, 224, 255))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    base = size[1] - 24
    d.text((pad, 60 + H * z + 22), "Game size, beside her", fill=(60, 44, 40), font=font)
    d.line((pad, base, size[0] - pad, base), fill=(180, 170, 158), width=2)
    for i, (name, mood) in enumerate(SHOWN):
        p = Image.fromarray(strongbox(mood).px, "RGBA")
        x = pad + i * (W * z + pad)
        d.text((x, 18), name, fill=(60, 44, 40), font=font)
        d.line((x, 60 + (GR + 2) * z, x + W * z, 60 + (GR + 2) * z), fill=(180, 170, 158), width=2)
        im.alpha_composite(p.resize((W * z, H * z), 0), (x, 60))
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (x - 20, base - 122 * 2))
        im.alpha_composite(p.resize((W * 2, H * 2), 0), (x + 180, base - (GR + 2) * 2))
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "strongbox_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])

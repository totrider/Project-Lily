"""Lily's claw line: a hand-held reel that shoots a claw on a cord, side view, pointing left (she faces left; the game mirrors it).
Three design variants for review. Each is drawn as parts: the body of the device (grip + reel, no head), the head closed (in
flight) and the head open (biting). The cord is a line the game draws.
Usage: python -I lily_hook.py <out_dir>   -> sheet.png (the design sheet) and the parts of every variant
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_pixels import MAT, rgb

MAT = dict(MAT)
MAT["bronze"] = ("f3c779", "c98f3c", "94602a", "4a2c12")
MAT["bone"] = ("fff6e4", "ecd9b8", "c2a37f", "6b5038")
MAT["cord"] = ("f6cf72", "e0a93b", "b8802a", "6e4a14")

DW, DH = 40, 19        # the canvas of one device drawing
CY = 9                 # the aim line's row
NECK_X = 12            # the head's parts end here, the body's begin
GRIP = (35, CY)        # where her hand holds it


class Art:
    """A small pixel canvas: every pixel has a material and a tone (0 highlight, 1 base, 2 shade, 3 line)."""

    def __init__(self, w=DW, h=DH):
        self.w, self.h = w, h
        self.mat = np.full((h, w), "", dtype=object)
        self.tone = np.zeros((h, w), dtype=int)

    def mask(self, kind, pts, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        if kind == "poly":
            d.polygon(pts, fill=255, outline=255)
        elif kind == "line":
            d.line(pts, fill=255, width=width)
        elif kind == "ellipse":
            d.ellipse(pts, fill=255, outline=255)
        elif kind == "rect":
            d.rectangle(pts, fill=255)
        return np.asarray(im) > 0

    def fill(self, m, mat, flat=None):
        """Paints a mask: lit from above (top rows highlight, bottom rows shade) unless a flat tone is given."""
        ys, xs = np.nonzero(m)
        if len(ys) == 0:
            return
        for x in np.unique(xs):
            col = ys[xs == x]
            y0, y1 = col.min(), col.max()
            n = y1 - y0 + 1
            for y in col:
                if flat is not None:
                    t = flat
                elif n >= 4 and y - y0 < max(1, round(n * 0.22)):
                    t = 0
                elif n >= 3 and y1 - y < max(1, round(n * 0.3)):
                    t = 2
                else:
                    t = 1
                self.mat[y, x] = mat
                self.tone[y, x] = t

    def put(self, x, y, mat, tone):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.mat[y, x] = mat
            self.tone[y, x] = tone

    def render(self, outline=True):
        px = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        for y in range(self.h):
            for x in range(self.w):
                if self.mat[y, x]:
                    px[y, x] = (*rgb(MAT[self.mat[y, x]][self.tone[y, x]]), 255)
        if not outline:
            return px
        out = px.copy()
        for y in range(self.h):
            for x in range(self.w):
                if self.mat[y, x]:
                    continue
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):      # below first: the line takes the colour of what sits on it
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < self.w and 0 <= yy < self.h and self.mat[yy, xx]:
                        out[y, x] = (*rgb(MAT[self.mat[yy, xx]][3]), 255)
                        break
        return out


# ---- variant A: "Talon" - three bronze talons, teal reel drum with a crystal, leather stirrup --------------------------------

def body_a(a):
    a.fill(a.mask("line", [(27, CY - 3), (34, CY - 6)]), "bronze", 1)            # the stirrup's two arms
    a.fill(a.mask("line", [(27, CY + 3), (34, CY + 6)]), "bronze", 2)
    a.fill(a.mask("rect", [34, CY - 6, 35, CY + 6]), "leather")                   # the bar she holds, leather wrapped
    for y in range(CY - 4, CY + 5, 2):
        a.put(34, y, "leather", 2), a.put(35, y, "leather", 0)
    a.fill(a.mask("rect", [34, CY - 7, 35, CY - 6]), "bronze", 0)
    a.fill(a.mask("rect", [34, CY + 6, 35, CY + 7]), "bronze", 2)
    drum = a.mask("rect", [15, CY - 5, 26, CY + 5]) & ~a.mask("rect", [15, CY - 5, 15, CY - 5]) & ~a.mask("rect", [26, CY - 5, 26, CY - 5]) \
        & ~a.mask("rect", [15, CY + 5, 15, CY + 5]) & ~a.mask("rect", [26, CY + 5, 26, CY + 5])
    a.fill(drum, "teal")
    for x in (17, 24):                                                            # brass bands
        a.fill(a.mask("rect", [x, CY - 5, x, CY + 5]), "bronze")
    for x in (19, 22):                                                            # plank lines
        for y in range(CY - 2, CY + 4):
            a.put(x, y, "teal", 2)
    a.fill(a.mask("rect", [20, CY - 1, 21, CY + 1]), "gem", 1)                    # the crystal set in the drum
    a.put(20, CY - 1, "gem", 0), a.put(21, CY + 1, "gem", 2)
    a.fill(a.mask("rect", [NECK_X, CY - 2, 14, CY + 2]), "bronze")                # the muzzle
    a.put(NECK_X, CY - 2, "", 0), a.put(NECK_X, CY + 2, "", 0)


def head_a(a, opened):
    if not opened:
        a.fill(a.mask("poly", [(1, CY), (11, CY - 4), (11, CY + 4)]), "bronze")
        for x in range(4, 11):                                                    # the seams between the three talons
            a.put(x, CY - 1 - (x - 4) // 4, "bronze", 3)
            a.put(x, CY + 1 + (x - 4) // 4, "bronze", 3)
        a.put(1, CY, "bronze", 0), a.put(2, CY, "bronze", 0)
        return
    a.fill(a.mask("poly", [(11, CY - 1), (4, CY), (11, CY + 1)]), "bronze", 1)    # middle talon, straight
    a.fill(a.mask("poly", [(11, CY - 2), (9, CY - 6), (5, CY - 8), (2, CY - 6), (5, CY - 6), (8, CY - 4), (10, CY - 2)]), "bronze", 0)
    a.fill(a.mask("poly", [(11, CY + 2), (9, CY + 6), (5, CY + 8), (2, CY + 6), (5, CY + 6), (8, CY + 4), (10, CY + 2)]), "bronze", 2)
    a.fill(a.mask("rect", [10, CY - 2, 11, CY + 2]), "bronze", 1)


# ---- variant B: "Fang" - a bone fang, an open spool of cord between two discs, ring grip --------------------------------------

def body_b(a):
    ring = a.mask("ellipse", [27, CY - 6, 37, CY + 6]) & ~a.mask("ellipse", [29, CY - 4, 34, CY + 4])
    a.fill(ring, "leather")
    for y in range(CY - 3, CY + 4, 2):
        a.put(36, y, "leather", 0)
    a.fill(a.mask("rect", [17, CY - 4, 24, CY + 4]), "cord")                      # the cord wound on the spool
    for x in range(17, 25):
        for y in range(CY - 4, CY + 5):
            if (x + y) % 3 == 0:
                a.put(x, y, "cord", 2)
    for x0 in (15, 25):                                                           # the two discs
        a.fill(a.mask("rect", [x0, CY - 7, x0 + 1, CY + 7]), "teal")
        a.put(x0, CY - 7, "", 0), a.put(x0 + 1, CY + 7, "", 0)
    a.fill(a.mask("rect", [NECK_X, CY - 2, 14, CY + 2]), "bronze")
    a.put(20, CY, "gem", 0), a.put(21, CY, "gem", 1)                              # a crystal bead on the axle


def head_b(a, opened):
    if not opened:
        a.fill(a.mask("poly", [(1, CY + 3), (4, CY - 1), (8, CY - 4), (11, CY - 4), (11, CY + 4), (6, CY + 3)]), "bone")
        a.fill(a.mask("rect", [10, CY - 5, 11, CY + 5]), "bronze")
        return
    a.fill(a.mask("poly", [(11, CY - 2), (8, CY - 6), (4, CY - 7), (1, CY - 3), (5, CY - 4), (8, CY - 2)]), "bone", 0)
    a.fill(a.mask("poly", [(11, CY + 2), (8, CY + 6), (4, CY + 7), (1, CY + 3), (5, CY + 4), (8, CY + 2)]), "bone", 2)
    a.fill(a.mask("rect", [10, CY - 5, 11, CY + 5]), "bronze")


# ---- variant C: "Shard" - a crystal spike in a bronze setting, red scale-hide barrel, horn grip -------------------------------

def body_c(a):
    a.fill(a.mask("line", [(27, CY - 3), (31, CY - 7), (35, CY - 7)]), "horn", 0)
    a.fill(a.mask("line", [(27, CY + 3), (31, CY + 7), (35, CY + 7)]), "horn", 2)
    a.fill(a.mask("rect", [35, CY - 7, 36, CY + 7]), "leather")
    for y in range(CY - 5, CY + 6, 2):
        a.put(35, y, "leather", 2)
    a.fill(a.mask("rect", [15, CY - 4, 26, CY + 4]), "red")
    for x in range(16, 26):                                                       # scales
        for y in range(CY - 3, CY + 4):
            if (x + 2 * y) % 4 == 0:
                a.put(x, y, "red", 2)
            elif (x + 2 * y) % 4 == 1 and y < CY:
                a.put(x, y, "red", 0)
    for x0 in (15, 25):
        a.fill(a.mask("rect", [x0, CY - 5, x0 + 1, CY + 5]), "bronze")
    a.fill(a.mask("rect", [NECK_X, CY - 2, 14, CY + 2]), "bronze")
    a.fill(a.mask("rect", [20, CY - 5, 21, CY - 4]), "gem", 0)                    # a sight bead on top


def head_c(a, opened):
    a.fill(a.mask("poly", [(1, CY), (6, CY - 3), (11, CY - 3), (11, CY + 3), (6, CY + 3)]), "gem")
    for x in range(3, 11):
        a.put(x, CY, "gem", 0)                                                    # the facet's edge
    a.put(1, CY, "white", 0)
    if not opened:
        a.fill(a.mask("line", [(11, CY - 4), (7, CY - 4)]), "bronze", 0)          # the barbs lie flat along the shard
        a.fill(a.mask("line", [(11, CY + 4), (7, CY + 4)]), "bronze", 2)
    else:
        a.fill(a.mask("line", [(9, CY - 4), (12, CY - 8)]), "bronze", 0)          # the barbs spring out backwards
        a.fill(a.mask("line", [(9, CY + 4), (12, CY + 8)]), "bronze", 2)
    a.fill(a.mask("rect", [10, CY - 4, 11, CY + 4]), "bronze")


VARIANTS = {
    "A  Talon": (body_a, head_a),
    "B  Fang": (body_b, head_b),
    "C  Shard": (body_c, head_c),
}


def device(name, head="closed"):
    """RGBA array of one variant: head 'closed', 'open', or None (the body alone, after the shot)."""
    body, hd = VARIANTS[name]
    a = Art()
    body(a)
    if head:
        hd(a, head == "open")
    return a.render()


def head_only(name, opened):
    a = Art()
    VARIANTS[name][1](a, opened)
    px = a.render()
    return px[:, :HEAD_W]


CHOSEN = "C  Shard"     # the user's pick (2026-12-04)
HEAD_W = NECK_X + 3     # width of the head pictures (the open barbs reach a little behind the neck)


def write_parts(out_dir):
    """Writes the chosen variant's parts for the game (hookpart_<name>_00.png, all pointing left) and returns the numbers its rig
    needs, in the parts' own pixels: where her hand grips, where the cord leaves the muzzle, the head's tip and its cord end."""
    Image.fromarray(device(CHOSEN), "RGBA").save(os.path.join(out_dir, "hookpart_ready_00.png"))
    Image.fromarray(device(CHOSEN, None), "RGBA").save(os.path.join(out_dir, "hookpart_body_00.png"))
    Image.fromarray(head_only(CHOSEN, False), "RGBA").save(os.path.join(out_dir, "hookpart_head_00.png"))
    Image.fromarray(head_only(CHOSEN, True), "RGBA").save(os.path.join(out_dir, "hookpart_headopen_00.png"))
    return {"grip": [GRIP[0] + 0.5, CY + 0.5], "muzzle": [NECK_X + 0.5, CY + 0.5], "tip": [1.0, CY + 0.5], "head_back": [11.5, CY + 0.5]}


def cord(length):
    """A stretch of braided cord, horizontal, 1 px thick with a dark edge."""
    px = np.zeros((3, length, 4), dtype=np.uint8)
    for x in range(length):
        px[1, x] = (*rgb(MAT["cord"][0 if x % 3 == 0 else 1]), 255)
        px[2, x] = (*rgb(MAT["cord"][3]), 255)
    return px


# ---- the sheet ----------------------------------------------------------------------------------------------------------------

def over(dst, src, x, y):
    """Lays src over dst (both RGBA arrays) with its top-left at x, y; opaque pixels win."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    part = src[y0 - y:y1 - y, x0 - x:x1 - x]
    m = part[..., 3] > 0
    dst[y0:y1, x0:x1][m] = part[m]


def in_hand(name):
    """She holds the device out in front of her (the bow's still body and arm drawing)."""
    import lily_bow as lb
    import lily_side as ls
    from lily_pixels import Canvas
    body = lb.body_frame(False)
    sh = lb.shoulder()
    pad = 34                                                   # room in front of her for the device
    out = np.zeros((body.shape[0], body.shape[1] + pad, 4), dtype=np.uint8)
    far = Canvas()
    jf = ls.arm_joints((sh[0] + 0.5, sh[1] + 0.5), 62, 38)
    far.paint(ls.arm_mask(jf)[0], "red_far")
    over(out, far.px, pad, 0)
    over(out, body, pad, 0)
    near = Canvas()
    jn = ls.arm_joints(sh, 90, 0)
    mask, claws = ls.arm_mask(jn)
    near.paint(mask, "red")
    hand = jn[2]
    dev = device(name)
    over(out, dev, pad + int(round(hand[0] - 3)) - GRIP[0], int(round(hand[1])) - GRIP[1])
    over(out, near.px, pad, 0)
    ys, xs = np.nonzero(out[..., 3])
    return out[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]


def big(px, k):
    return np.repeat(np.repeat(px, k, axis=0), k, axis=1)


def sheet(path):
    K, KL = 8, 4
    bg = rgb("3b4354")
    rows = []
    for name in VARIANTS:
        closed = big(device(name), K)
        fired = np.zeros((DH, 78, 4), dtype=np.uint8)
        over(fired, device(name, None), 78 - DW, 0)
        over(fired, cord(78 - DW + NECK_X - 12), 12, CY - 1)
        over(fired, head_only(name, True), 0, 0)
        fired = big(fired, K)
        try:
            held = big(in_hand(name), KL)
        except Exception as e:                                  # the sheet is still useful without her
            print("in-hand view skipped:", e)
            held = np.zeros((8, 8, 4), dtype=np.uint8)
        rows.append((name, closed, fired, held))
    gap, label = 40, 26
    row_h = [max(c.shape[0], f.shape[0], h.shape[0]) + label + gap for _, c, f, h in rows]
    width = gap * 4 + max(c.shape[1] for _, c, _, _ in rows) + max(f.shape[1] for _, _, f, _ in rows) + max(h.shape[1] for _, _, _, h in rows)
    img = np.zeros((sum(row_h) + gap, width, 4), dtype=np.uint8)
    img[...] = (*bg, 255)
    pil_labels = []
    y = gap
    xc = gap
    xf = xc + max(c.shape[1] for _, c, _, _ in rows) + gap
    xh = xf + max(f.shape[1] for _, _, f, _ in rows) + gap
    for (name, c, f, h), rh in zip(rows, row_h):
        mid = y + label + (rh - label - gap) // 2
        over(img, c, xc, mid - c.shape[0] // 2)
        over(img, f, xf, mid - f.shape[0] // 2)
        over(img, h, xh, mid - h.shape[0] // 2)
        pil_labels += [(xc, y, name + "   ready"), (xf, y, "fired: claw open, cord out"), (xh, y, "in her hand")]
        y += rh
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, yy, text in pil_labels:
        d.text((x, yy), text, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in VARIANTS:
        tag = name.split()[0]
        Image.fromarray(device(name), "RGBA").save(os.path.join(out, f"hook_{tag}_ready.png"))
        Image.fromarray(device(name, None), "RGBA").save(os.path.join(out, f"hook_{tag}_body.png"))
        Image.fromarray(head_only(name, False), "RGBA").save(os.path.join(out, f"hook_{tag}_head_closed.png"))
        Image.fromarray(head_only(name, True), "RGBA").save(os.path.join(out, f"hook_{tag}_head_open.png"))
    sheet(os.path.join(out, "sheet.png"))
    print("wrote", os.path.join(out, "sheet.png"))

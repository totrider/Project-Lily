"""The seven skill capes, one per skill (assets/data/skills.json), items cape_<skill> (lily_items), hers at level 99 in the
skill. This has their painters for every view and the review sheet, front and back. One shared build (the cloth behind her, a short mantle and clasp in front, a large emblem on the back, a gold border
that marks mastery); each skill has its own colours, hem and emblem.
Usage: python -I lily_capes.py <out_dir>  -> sheet_e_capes.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, line, mirror, poly

W, H, SH = lb.W, lb.H, lb.BODY_SHIFT
col, put = lo.col, lo.put

MAT.update({   # (highlight, base, shade, line)
    "c_gold": ("fff0b0", "e8ba4e", "ab7c24", "553708"),
    "c_earth": ("b98552", "8d5c33", "643d20", "2f1a0a"),
    "c_cream": ("fffdf4", "f1ead8", "cdc0a4", "776a50"),
    "c_red": ("e0584c", "b4302c", "7e1c20", "3a070a"),
    "c_sunset": ("f7a150", "db7126", "a44c14", "4c1f04"),
    "c_navy": ("5874b4", "384f8c", "243362", "0c1230"),
    "c_teal": ("52c2bc", "24908e", "156466", "042b2e"),
    "c_copper": ("f0ab7a", "c4713f", "8d4a24", "421c08"),
    "c_wine": ("9c2c3a", "701826", "4c0c18", "210207"),
    "c_steel": ("eef2f8", "aeb8c8", "737d92", "2e3446"),
    "c_sea": ("5ea4e4", "2f74c0", "1c508a", "08213f"),
    "c_moss": ("96b456", "6a8a30", "47621c", "1f2c08"),
    "c_patch": ("b59a70", "8e744e", "665032", "2e2212"),
})

# Emblems, pixel by pixel. A/a = the emblem's light and shade, B/b = its second colour, k = its dark line.
EMBLEMS = {
    "digging": ("....kkkkk....", "..kkAAAAAkk..", ".kAAaaBaaAAk.", ".kak..Bb..kak", "..k...Bb...k.", "......Bb.....", "......Bb.....",
                "......Bb.....", "......Bb.....", "......Bb.....", "......kk....."),
    "cooking": (".....kkkk....", "...kkAAAAk...", "..kAAAAAAAk..", "..kAAAAAAAk..", "..kaAAAAAak..", "...kaaAAak...",
                "....kkaaBk...", "......kkBBk..", "........kBB.B", ".........BBBB", "..........BB."),
    "adventuring": ("......A......", "......A......", ".....AAa.....", "..B..AAa..B..", "...B.AAa.B...", "AAAAAABaaaaaa",
                    "...B.Aaa.B...", "..B..Aaa..B..", ".....Aaa.....", "......a......", "......a......"),
    "crafting": ("......k......", "....kkAkk....", "..kkAAAAAkk..", "kkAAAABAAAAkk", "kaakAAAAAkbbk", "kaaaakAkbbbbk",
                 "kaaBaakbbbbbk", "kaaaaakbbbbbk", "..kkaakbbkk..", "....kkkkk....", "......k......"),
    "combat": ("A...........A", "AA.........AA", ".AA.......AA.", "..AA.....AA..", "...AA...AA...", "....AA.AA....", ".....AAA.....",
               "..B..AAA..B..", "...BAa.aAB...", "..bBB...BBb..", ".bb.......bb."),
    "fishing": (".............", ".....kkk.....", "...kkAAAk..kk", "..kAAAAAAkkAk", ".kAkAAAAAAAak", "kAAAAAAAAAaak",
                ".kaaaaaaaaaak", "..kaaaaaakkak", "...kkaaak..kk", ".....kkk.....", "BB..BB..BB..B"),
    "scavenging": ("..........kk.", "......kkkkAk.", "....kkAAAAAk.", "...kAAAAaAk..", "..kAAAAaAAk..", "..kAAAaAAAk..",
                   "..kAAaAAAk...", "..kAaAAkk....", "...aaAkk.....", "..B..........", ".B..........."),
}
# the small mark on her clasp
MARKS = {
    "digging": (".AAA.", "A.B.A", "..B..", "..B..", "..B.."),
    "cooking": ("AAA..", "AAAA.", ".AAA.", "...B.", "...BB"),
    "adventuring": ("..A..", ".BAB.", "AAAAA", ".BAB.", "..A.."),
    "crafting": ("..A..", "AAAAA", "AaAbA", "aaAbb", "..A.."),
    "combat": ("A...A", ".A.A.", "..A..", ".BAB.", "B...B"),
    "fishing": (".....", ".AA.A", "AAAAA", ".AA.A", "....."),
    "scavenging": ("...AA", ".AAAA", "AAAA.", "AAa..", "B...."),
}

#            id, title, cloth, lining, emblem light/shade material, second material, hem
CAPES = [
    ("digging", "Digging", "c_earth", "c_earth", "c_steel", "c_patch", "strata"),
    ("cooking", "Cooking", "c_cream", "c_red", "c_copper", "c_cream", "scallop"),
    ("adventuring", "Adventuring", "c_sunset", "c_navy", "c_cream", "c_gold", "swallow"),
    ("crafting", "Crafting", "c_teal", "c_copper", "c_copper", "c_gold", "blocks"),
    ("combat", "Combat", "c_wine", "c_navy", "c_steel", "c_gold", "points"),
    ("fishing", "Fishing", "c_sea", "c_navy", "c_cream", "c_steel", "waves"),
    ("scavenging", "Scavenging", "c_moss", "c_patch", "c_cream", "c_patch", "ragged"),
]


def hem(kind, x0, x1, y):
    """The lower edge from right to left, as points; y is its lowest row."""
    xs = np.linspace(x1, x0, 13)
    if kind == "scallop":
        return [(x, y - 3 + 3 * abs(np.sin((x - x0) / (x1 - x0) * 6 * np.pi)) ** 0.6) for x in np.linspace(x1, x0, 49)]
    if kind == "waves":
        return [(x, y - 2 + 2 * np.sin((x - x0) / (x1 - x0) * 6 * np.pi)) for x in np.linspace(x1, x0, 49)]
    if kind == "swallow":
        return [(x1, y), (x1 - 4, y - 1), (35.5, y - 14), (x0 + 4, y - 1), (x0, y)]
    if kind == "points":
        return [(x, y if i % 2 == 0 else y - 8) for i, x in enumerate(xs)]
    if kind == "ragged":
        return [(x, y - (0, 5, 1, 7, 2, 4, 0, 6, 1, 5, 2, 7, 0)[i]) for i, x in enumerate(xs)]
    if kind == "blocks":
        pts, step = [], (x1 - x0) / 9.0
        for i in range(9):
            low = y if i % 2 == 0 else y - 4
            pts += [(x1 - i * step, low), (x1 - (i + 1) * step, low)]
        return pts
    return [(x1, y), (x0, y)]


def border(cv, m, mat, width=2):
    """A band along the cloth's lower edge, following its shape."""
    low = m & ~lo.moved(m, (0, -width))
    cv.px[low] = col(mat, 1)
    cv.px[m & ~lo.moved(m, (0, -1))] = col(mat, 2)


def stamp(cv, pattern, cx, top, mat, mat2):
    tones = {"A": (mat, 0), "a": (mat, 2), "B": (mat2, 1), "b": (mat2, 2), "k": (mat, 3)}
    w = len(pattern[0])
    for j, row in enumerate(pattern):
        for i, ch in enumerate(row):
            if ch != ".":
                put(cv, [(cx - w // 2 + i, top + j)], *tones[ch])


def extras(cv, c, m, y):
    """What only one cape has on its cloth, near the hem."""
    ident = c[0]
    if ident == "digging":                                       # layers of earth
        for dy, mat in ((12, "c_patch"), (8, "c_gold")):
            cv.px[line([(8, y - dy), (20, y - dy - 1), (34, y - dy + 1), (50, y - dy - 1), (63, y - dy)]) & m] = col(mat, 2)
    elif ident == "scavenging":                                  # sewn-on patches
        for px_, py, mat in ((16, y - 20, "c_patch"), (51, y - 32, "c_earth"), (48, y - 13, "c_sunset")):
            patch = poly((px_, py), (px_ + 7, py + 1), (px_ + 6, py + 8), (px_ - 1, py + 7)) & m
            cv.paint(patch, mat, outline=False, rim=1)
            put(cv, [(px_ + 1, py + 1), (px_ + 5, py + 2), (px_, py + 6), (px_ + 4, py + 7)], "c_cream", 1)


def front_cape(cv, c):
    ident, _, cloth, lining = c[:4]
    pts = [(22, 59), (49, 59), (55, 65), (58, 76), (61, 110)] + hem(c[6], 10, 61, 118) + [(10, 110), (13, 76), (16, 65)]
    m = poly(*pts)
    cv.paint(m, lining)                                          # from the front her cape shows its inside
    border(cv, m, "c_gold")
    for side in (lambda a: a, mirror):                           # the outside turned over along each edge
        edge = side(poly((22, 60), (16, 66), (13, 76), (10, 110), (10, 113), (13, 112), (16.5, 78), (19, 68), (24, 62))) & m
        cv.paint(edge, cloth, outline=False, rim=1)


def front_mantle(cv, c):
    ident, _, cloth, lining, mat, mat2 = c[:6]
    for side in (lambda a: a, mirror):
        half = side(poly((23, 60), (30, 56), (34, 59.5), (33, 65), (25, 69), (18, 72), (16, 70), (17, 65)))      # out over her shoulders
        cv.paint(half, cloth, rim=1)
        cv.px[side(line([(16.5, 69.5), (18, 70.5), (25, 67.5), (32.5, 64)]))] = col("c_gold", 1)
    cv.paint(ell(31, 58.5, 40, 67.5), "c_gold", rim=1)
    cv.paint(ell(32.5, 60, 38.5, 66), cloth, outline=False, shade=False)
    stamp(cv, MARKS[ident], 35, 61, mat, mat2)


def back_cape(cv, c):
    ident, _, cloth, lining, mat, mat2 = c[:6]
    pts = [(23, 46), (48, 46), (53, 62), (57, 90)] + hem(c[6], 13, 58, 101) + [(14, 90), (18, 62)]
    m = poly(*pts)
    cv.paint(m, cloth)
    for a, b in (((27, 52), (19, 98)), ((44, 52), (52, 98))):
        cv.px[line([a, b]) & m] = col(cloth, 2)
    border(cv, m, "c_gold", 3)
    extras(cv, c, m, 101)
    cv.paint(poly((23, 45), (48, 45), (50, 49), (35.5, 52), (21, 49)), "c_gold", rim=1)      # the collar band
    cv.paint(ell(26, 54, 46, 74), "c_gold", rim=1)
    cv.paint(ell(27.5, 55.5, 44.5, 72.5), lining, outline=False, shade=False)
    stamp(cv, EMBLEMS[ident], 36, 59, "c_gold" if ident == "crafting" else mat, mat2)


# ---------------------------------------------------------------------------------- the side walk and the turn poses
def side(c):
    """In profile: hanging down her back and out along her tail, gold along its lower edge, the short mantle at her shoulder."""
    cloth_, mat = c[2], c[4]
    hang = lo.side_cloak(cloth_, 112, jag=c[6] in ("points", "ragged"))

    def go(cv, info):
        t = Canvas()
        hang(t, info)
        m = t.px[..., 3] > 0
        dx, dy = info.sd
        low = m & ~lo.moved(m, (0, -2)) & ~lo.grow(lo.grow(info.masks["near_arm"]))     # not along her arm's cut-out
        low[:max(0, 84 + dy)] = False
        t.px[low] = col("c_gold", 1)
        cv.blit(t)
        t = Canvas()
        t.paint(poly((36.5, 58.5), (45, 57.5), (49, 62), (48.5, 68.5), (41, 70), (35, 66.5)), cloth_)
        t.px[line([(36, 66), (41, 69), (48, 68)])] = col("c_gold", 1)
        t.paint(ell(34.5, 59, 39, 63.5), "c_gold", rim=1)
        put(t, [(36, 61), (37, 61)], mat, 1)
        t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
        cv.blit(t)
    return go


# ---------------------------------------------------------------------------------- bent over, seen from behind
def bent(c):
    """Over her hips and tail, as the other cloaks lie, with the gold edge and her skill's emblem."""
    ident, _, cloth_, lining, mat, mat2 = c[:6]

    def go(cv, info):
        rim, s = info["rim"], info.get("sway", 0.0)
        cx = 36
        m = poly((cx - 14, rim - 9), (cx + 14, rim - 9), (cx + 18, rim + 15), (cx + 9 + 2 * s, rim + 13), (cx + 5 * s, rim + 18),
                 (cx - 9 + 2 * s, rim + 13), (cx - 18, rim + 15))
        cv.paint(m, cloth_)
        border(cv, m, "c_gold", 2)
        x = cx + int(round(2 * s))
        cv.paint(ell(x - 8, rim - 6, x + 8, rim + 10), "c_gold", rim=1)
        cv.paint(ell(x - 7, rim - 5, x + 7, rim + 9), lining, outline=False, shade=False)
        stamp(cv, EMBLEMS[ident], x, rim - 3, "c_gold" if ident == "crafting" else mat, mat2)
    return go


ITEM_IDS = {c[0]: "cape_" + c[0] for c in CAPES}
BACK_OVER_TAIL = {ITEM_IDS[c[0]]: (lambda cv, info, c=c: back_cape(cv, c)) for c in CAPES}
BENT_OVER_TAIL = {ITEM_IDS[c[0]]: bent(c) for c in CAPES}


def front(c):
    body = lb.draw_body("L3", "P1", "A1b", "T2", "C3", -2.0, False)
    cv = Canvas()
    if c:
        front_cape(cv, c)
    cv.blit(body)
    if c:
        front_mantle(cv, c)
    cv.blit(lb.draw_head(lb.HEAD_SCALE, "E1", "I4"))
    return cv.image()


def back(c):
    import lily_dive as ld                      # (only for the sheet: lily_dive_wear imports this module)
    import lily_dive_wear as dw
    keep = dw.over_tail
    if c:
        dw.over_tail = lambda cv, info: back_cape(cv, c)        # over her tail, as the rain and witch cloaks lie
    try:
        return ld.body_back().image()
    finally:
        dw.over_tail = keep


def sheet(out_dir):
    S, GAME = 4, 2
    cells = [None] + CAPES
    cw, ch = W * S * 2 + W * GAME + 30, H * S + 36
    img = Image.new("RGBA", (2 * cw + 20, 4 * ch + 20), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    font = lo.font(22)
    for i, c in enumerate(cells):
        x, y = 10 + (i % 2) * cw, 10 + (i // 2) * ch
        f, b = front(c).convert("RGBA"), back(c).convert("RGBA")
        for k, im in enumerate((f, b)):
            img.alpha_composite(im.resize((im.width * S, im.height * S), Image.NEAREST), (x + k * W * S, y))
        img.alpha_composite(f.resize((f.width * GAME, f.height * GAME), Image.NEAREST), (x + 2 * W * S, y + H * (S - GAME)))
        d.text((x + 8, y + H * S + 4), c[1] + " cape" if c else "her own (to compare)", fill=(255, 226, 150, 255), font=font)
    path = os.path.join(out_dir, "sheet_e_capes.png")
    img.save(path)
    return path, img.size


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    print(*sheet(sys.argv[1]))

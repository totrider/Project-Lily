"""Review sheet of her wings (a wish reward, not in the game yet): four designs, each behind her own frames from the front
(raised and lowered), from the side, mid turn and sitting, plus the game's size.
Usage: python -I lily_wings.py <out_dir>   -> wings.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
N = 64                      # a wing's canvas
CELL = (168, 156)           # one pose on the sheet
ROOT = (6, 40)              # where it grows from, in that canvas; a wing is drawn pointing right (away from her)


def c(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def outline(im, colour):
    a = im.load()
    w, h = im.size
    edge = [(x, y) for y in range(h) for x in range(w) if a[x, y][3] == 0 and any(
        0 <= x + dx < w and 0 <= y + dy < h and a[x + dx, y + dy][3] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for p in edge:
        a[p] = colour
    return im


def P(pts):
    return [(ROOT[0] + x, ROOT[1] + y) for x, y in pts]


def dragon(d):
    """Kobold drake wings: red arm bones, three fingers, scalloped membrane, a bone claw at the wrist."""
    skin, skin_s, bone, bone_l, claw = c("8e1c22"), c("6a1018"), c("d8432e"), c("f4764a"), c("fff0cc")
    d.polygon(P([(0, 0), (12, -20), (22, -30), (44, -24), (37, -17), (40, -5), (30, -7), (29, 7), (18, 0), (11, 12), (6, 4), (0, 6)]), fill=skin)
    d.polygon(P([(22, -28), (37, -17), (30, -7), (18, 0), (11, 12), (18, -8)]), fill=skin_s)
    d.line(P([(0, 2), (12, -19), (22, -29)]), fill=bone, width=4, joint="curve")
    for end in ((44, -24), (40, -5), (29, 7)):
        d.line(P([(22, -29), end]), fill=bone, width=2)
    d.line(P([(1, 0), (12, -20), (21, -29)]), fill=bone_l, width=1)
    d.polygon(P([(20, -30), (22, -37), (26, -34), (24, -29)]), fill=claw)


def angel(d):
    """Soft feather wings, to go with the halo: three rows of rounded feathers."""
    white, mid, shade = c("ffffff"), c("e2e6f6"), c("b4bcdc")

    def feather(x0, y0, x1, y1, w, col):
        d.line(P([(x0, y0), (x1, y1)]), fill=col, width=w)
        d.ellipse(P([(x1 - w / 2, y1 - w / 2), (x1 + w / 2, y1 + w / 2)]), fill=col)

    for x0, y0, x1, y1 in ((22, -18, 44, -30), (23, -15, 43, -19), (21, -12, 39, -8), (17, -9, 32, 1), (12, -6, 23, 8), (6, -3, 13, 12)):
        feather(x0, y0, x1, y1, 6, shade)
        feather(x0, y0 - 1, x1 - 2, y1 - 2, 4, mid)
    for x0, y0, x1, y1 in ((18, -21, 33, -20), (15, -16, 27, -10), (10, -11, 19, -2), (5, -5, 11, 4)):
        feather(x0, y0, x1, y1, 6, mid)
        feather(x0, y0 - 1, x1 - 2, y1 - 2, 3, white)
    d.line(P([(1, 1), (9, -15), (21, -23), (36, -30), (46, -32)]), fill=white, width=6, joint="curve")
    d.line(P([(5, -5), (10, -15), (21, -22), (36, -29)]), fill=mid, width=1)


def golden(d):
    """The wish's own: gold bone and gem, long flame-coloured feather blades."""
    gold, lit, shade, red, orange = c("eeb022"), c("fff09a"), c("a86c08"), c("d8381c"), c("ff8a2c")
    for tip, w0, w1 in (((45, -34), (16, -25), (24, -21)), ((47, -19), (17, -20), (22, -13)), ((41, -5), (13, -16), (17, -8)), ((31, 6), (9, -10), (12, -3)), ((19, 13), (4, -4), (7, 2))):
        d.polygon(P([w0, tip, w1]), fill=orange)
        mx, my = (w0[0] + w1[0]) / 2, (w0[1] + w1[1]) / 2
        d.polygon(P([w0, (mx + (tip[0] - mx) * 0.6, my + (tip[1] - my) * 0.6), w1]), fill=gold)
        d.line(P([(mx, my), tip]), fill=red, width=1)
    d.line(P([(0, 2), (8, -14), (19, -26), (30, -31)]), fill=gold, width=5, joint="curve")
    d.line(P([(1, 0), (8, -15), (19, -27), (29, -32)]), fill=lit, width=1)
    d.line(P([(2, 3), (10, -12), (20, -23)]), fill=shade, width=1)
    d.ellipse(P([(6, -17), (12, -11)]), fill=c("38d8c0"))
    d.point(P([(8, -15), (9, -15)]), fill=c("ffffff"))


def crystal(d):
    """Crystal fairy wings, like her claw line's points: two see-through shards a side."""
    edge, pane, pale, glint = c("5ce0f0"), c("58c4e8", 150), c("c8fbff", 170), c("ffffff")
    for shape, facet in (([(0, -2), (14, -26), (38, -38), (32, -18), (12, -4)], [(2, -3), (36, -36), (14, -23)]),
                         ([(1, 1), (22, -6), (34, 6), (22, 14), (8, 9)], [(3, 2), (32, 6), (20, -3)])):
        d.polygon(P(shape), fill=pane)
        d.polygon(P(facet), fill=pale)
        d.line(P(shape + shape[:1]), fill=edge, width=1)
        d.line(P([shape[0], shape[2]]), fill=edge, width=1)
    for x, y in ((24, -28), (30, -33), (22, 4), (40, -20), (30, 16)):
        d.line(P([(x - 1, y), (x + 1, y)]), fill=glint)
        d.line(P([(x, y - 1), (x, y + 1)]), fill=glint)


DESIGNS = [("A  Drake wings", dragon, "2a060a"), ("B  Angel wings", angel, "6c74a0"),
           ("C  Golden wish wings", golden, "4a2404"), ("D  Crystal wings", crystal, "1c5c7c")]


def wing(draw, line, lift=0, squeeze=1.0):
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    im = outline(im, c(line))
    if squeeze != 1.0:                                    # seen at an angle
        narrow = im.resize((int(N * squeeze), N), Image.NEAREST)
        im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        im.paste(narrow, (int(ROOT[0] * (1 - squeeze)), 0))
    return im.rotate(lift, Image.NEAREST, center=ROOT) if lift else im


def pose(frame, wings):
    """Her frame with the wings behind it. Each wing: picture, the shoulder point in the frame, mirrored, tone (1 = as drawn)."""
    f = Image.open(os.path.join(SPRITES, frame + ".png")).convert("RGBA")
    out = Image.new("RGBA", CELL, (0, 0, 0, 0))
    ox, oy = (CELL[0] - f.width) // 2, CELL[1] - f.height
    for im, (x, y), mirrored, tone in wings:
        if tone != 1.0:
            r, g, b, a = im.split()
            im = Image.merge("RGBA", [ch.point(lambda v: int(v * tone)) for ch in (r, g, b)] + [a])
        root = ROOT
        if mirrored:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            root = (N - 1 - ROOT[0], ROOT[1])
        out.alpha_composite(im, (ox + x - root[0], oy + y - root[1]))
    out.alpha_composite(f, (ox, oy))
    return out


def row(draw, line):
    up, down, side = wing(draw, line), wing(draw, line, -28), wing(draw, line, 0, 0.85)
    near, far = wing(draw, line, -6, 0.9), wing(draw, line, -6, 0.6)
    return [
        ("front", pose("idle_00", [(up, (60, 66), False, 1.0), (up, (51, 66), True, 1.0)])),
        ("front, lowered", pose("idle_00", [(down, (60, 66), False, 1.0), (down, (51, 66), True, 1.0)])),
        ("walking", pose("walk_side_00", [(wing(draw, line, -6, 0.6), (65, 66), False, 0.72), (side, (62, 68), False, 1.0)])),
        ("turning", pose("turn_l_03", [(far, (52, 66), True, 0.72), (near, (61, 66), False, 1.0)])),
        ("sitting", pose("sitA_00", [(down, (60, 90), False, 1.0), (down, (51, 90), True, 1.0)])),
    ]


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    s, cw, ch = 3, 168, 156
    sheet = Image.new("RGBA", (cw * s * 5 + cw * 2, (ch * s + 36) * len(DESIGNS)), (58, 66, 88, 255))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font = ImageFont.load_default()
    for j, (name, draw, line) in enumerate(DESIGNS):
        y = j * (ch * s + 36)
        d.text((12, y + 6), name, fill=(255, 240, 200, 255), font=font)
        cells = row(draw, line)
        for i, (label, im) in enumerate(cells):
            sheet.alpha_composite(im.resize((cw * s, ch * s), Image.NEAREST), (i * cw * s, y + 36))
            d.text((i * cw * s + 12, y + 40), label, fill=(200, 206, 224, 255), font=font)
        sheet.alpha_composite(cells[0][1].resize((cw * 2, ch * 2), Image.NEAREST), (5 * cw * s, y + 36 + ch * s - ch * 2))
    sheet.save(os.path.join(out, "wings.png"))

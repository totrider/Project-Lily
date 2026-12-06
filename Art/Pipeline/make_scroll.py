"""Pixel art for the contract: parchment scroll, quill, wax seal, ink blot and claw print; and the note for talking with her.
Usage: python make_scroll.py <out_dir>   -> scroll.png quill.png seal.png blot.png claw.png note.png note.json (drawn at art
resolution; the game scales them up with nearest-neighbour). Deterministic: the same files every run.
note.json says where on the note the conversation and the writing line go (art pixels); the game reads it.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 224, 280                   # the scroll in art pixels (the game draws it 3x)
ROD = 14                          # height of each roll
EDGE_X0, EDGE_X1 = 12, 211        # sheet's left and right edge between the rolls
OUT = (84, 56, 34)                # outline
INK = (36, 30, 52)
PAPER = [(246, 232, 190), (236, 215, 167), (222, 196, 144), (204, 172, 120), (180, 144, 94)]   # light -> dark
WOOD = [(150, 100, 56), (118, 76, 42), (86, 54, 30)]


def noise(rng, h, w, cells):
    """Smooth value noise in 0..1: a few octaves of random grids stretched to h x w."""
    out = np.zeros((h, w))
    amp, total = 1.0, 0.0
    for c in cells:
        g = rng.random((max(2, h // c + 2), max(2, w // c + 2)))
        out += amp * np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.0
        total += amp
        amp *= 0.55
    return out / total


def scroll(rng):
    img = np.zeros((H, W, 4), np.uint8)
    # ---- the sheet between the rolls ----
    top, bot = ROD - 4, H - ROD + 4
    ys = np.arange(H)
    jl = (np.round(1.6 * np.sin(ys / 9.0) + rng.integers(-1, 2, H) * 0.6)).astype(int)   # torn, uneven left/right edges
    jr = (np.round(1.6 * np.sin(ys / 7.0 + 2) + rng.integers(-1, 2, H) * 0.6)).astype(int)
    mask = np.zeros((H, W), bool)
    for y in range(top, bot):
        mask[y, EDGE_X0 + jl[y]:EDGE_X1 + jr[y]] = True
    n = noise(rng, H, W, (48, 20, 8))
    yy, xx = np.mgrid[0:H, 0:W]
    inner = np.minimum.reduce([xx - (EDGE_X0 + jl[yy]), (EDGE_X1 + jr[yy]) - xx, yy - top, bot - yy]).astype(float)
    v = 0.30 + 0.42 * n                                  # 0 = light, 1 = dark
    v += 0.50 * np.clip(1 - inner / 16.0, 0, 1) ** 1.6   # burnt, darker edges
    v += 0.10 * (rng.random((H, W)) > 0.985)             # a few speckles
    # a couple of old stains
    for cx, cy, r in ((150, 90, 16), (60, 200, 12), (170, 215, 9)):
        d = np.hypot(xx - cx, yy - cy)
        v += 0.18 * np.clip(1 - d / r, 0, 1) * (np.abs(d - r * 0.6) < 2.2)
    idx = np.clip((v * len(PAPER)).astype(int), 0, len(PAPER) - 1)
    for y in range(H):
        for x in range(W):
            if mask[y, x]:
                img[y, x] = (*PAPER[idx[y, x]], 255)
    # outline round the sheet
    edge = mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
    for y, x in zip(*np.nonzero(edge)):
        img[y, x] = (*OUT, 255)
    # ---- the two rolls: a rolled-up cylinder of paper with a wooden rod through it ----
    def roll(y0, flip):
        for y in range(y0, y0 + ROD):
            t = (y - y0) / (ROD - 1)
            t = 1 - t if flip else t
            shade = 0 if 0.30 < t < 0.55 else 1 if 0.15 < t < 0.75 else 2 if t < 0.9 else 3
            for x in range(6, W - 6):
                s = shade + (1 if (x - 6) % 37 > 33 else 0)            # a seam line every so often
                img[y, x] = (*PAPER[min(s, 4)], 255)
            for x in range(0, 7):                                           # wooden end caps with a knob
                img[y, x] = (*WOOD[min(2, int(t * 3))], 255)
                img[y, W - 1 - x] = (*WOOD[min(2, int(t * 3))], 255)
        img[y0, 6:W - 6] = (*OUT, 255)
        img[y0 + ROD - 1, 6:W - 6] = (*OUT, 255)
        for x in (0, W - 1):
            img[y0 + 1:y0 + ROD - 1, x] = (*OUT, 255)
        img[y0, 0:7] = img[y0 + ROD - 1, 0:7] = (*OUT, 255)
        img[y0, W - 7:W] = img[y0 + ROD - 1, W - 7:W] = (*OUT, 255)
        for x in (6, W - 7):
            img[y0:y0 + ROD, x] = (*OUT, 255)
    roll(0, False)
    roll(H - ROD, True)
    return Image.fromarray(img, "RGBA")


def quill():
    """A feather quill, 20 x 42, tip at the bottom left (1, 40)."""
    im = Image.new("RGBA", (20, 42), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    vane = [(2, 36), (3, 30), (4, 22), (7, 13), (11, 6), (17, 1), (19, 4), (18, 11), (15, 19), (11, 27), (6, 34)]
    d.polygon(vane, fill=(238, 232, 220), outline=(110, 100, 96))
    d.polygon([(4, 30), (6, 22), (10, 14), (14, 8), (17, 5), (17, 10), (13, 18), (9, 26), (5, 33)], fill=(205, 198, 188))   # shaded half
    for i in range(5):                                                     # a few notches along the vane's outer edge
        d.point((19 - i * 2, 6 + i * 4), fill=(110, 100, 96))
    d.line([(1, 40), (17, 3)], fill=(86, 70, 52))                          # the shaft
    d.line([(2, 39), (18, 4)], fill=(150, 126, 90))
    d.polygon([(0, 41), (2, 38), (3, 40)], fill=INK)                       # the nib, dipped in ink
    d.point((1, 40), fill=(20, 18, 30))
    return im


def seal():
    """Red wax seal, 24 x 24, with a small gem pressed in."""
    im = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    px = im.load()
    rng = np.random.default_rng(7)
    for y in range(24):
        for x in range(24):
            ang = np.arctan2(y - 11.5, x - 11.5)
            r = np.hypot(x - 11.5, y - 11.5)
            edge = 10.4 + 0.9 * np.sin(ang * 5 + 1) + 0.5 * np.sin(ang * 9)       # a lumpy melted rim
            if r <= edge:
                c = (176, 40, 44)
                if r > edge - 1.6:
                    c = (120, 24, 30)
                elif r > edge - 3.4:
                    c = (198, 58, 56) if y < 11 else (150, 32, 38)
                px[x, y] = (*c, 255)
            elif r <= edge + 1:
                px[x, y] = (*OUT, 255)
    d = ImageDraw.Draw(im)
    d.polygon([(12, 6), (17, 12), (12, 18), (7, 12)], fill=(150, 30, 36), outline=(112, 22, 28))   # the pressed diamond
    d.polygon([(12, 8), (15, 12), (12, 13)], fill=(212, 84, 78))
    d.point((10, 9), fill=(236, 150, 140))
    return im


def blot():
    im = Image.new("RGBA", (12, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([1, 2, 8, 7], fill=INK)
    d.ellipse([6, 0, 10, 4], fill=INK)
    d.point((9, 7), fill=INK)
    d.point((3, 1), fill=INK)
    return im


def claw():
    """A pressed kobold claw print in ink, 16 x 16: three toes with claws and a pad."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 8, 11, 14], fill=INK)
    for x, y in ((2, 5), (7, 3), (12, 5)):
        d.ellipse([x - 1, y, x + 2, y + 4], fill=INK)
        d.point((x if x != 7 else 7, y - 1), fill=INK)
    return im


NW, NH = 200, 150                 # the note in art pixels
NOTE_TEXT = (8, 8, 182, 125)      # x0, y0, x1, y1: where the conversation is written
NOTE_RULE_Y = 128                 # the ruled line between the conversation and the writing line
NOTE_INPUT = (8, 130, 176, 144)   # where the user writes
NOTE_CLOSE = (183, 5, 194, 16)    # the little cross that puts the note away
NOTE_EAR = 14                     # the folded corner, bottom right


SW, SH = 200, 236                 # the settings sheet in art pixels
SHEET_BODY = (16, 14, 186, 222)   # where its contents go
SHEET_CLOSE = (181, 6, 192, 17)


def note(rng, NW=NW, NH=NH, rule=True, stains=((150, 40, 11), (48, 96, 9)), NOTE_CLOSE=NOTE_CLOSE):
    """A loose sheet of the same parchment: torn edges all round, a ruled line above the writing line, a folded corner."""
    img = np.zeros((NH, NW, 4), np.uint8)
    m = 3
    ys, xs = np.arange(NH), np.arange(NW)
    jl = np.round(1.4 * np.sin(ys / 8.0) + rng.integers(-1, 2, NH) * 0.6).astype(int)
    jr = np.round(1.4 * np.sin(ys / 6.5 + 2) + rng.integers(-1, 2, NH) * 0.6).astype(int)
    jt = np.round(1.2 * np.sin(xs / 11.0 + 1) + rng.integers(-1, 2, NW) * 0.5).astype(int)
    jb = np.round(1.2 * np.sin(xs / 9.0 + 4) + rng.integers(-1, 2, NW) * 0.5).astype(int)
    yy, xx = np.mgrid[0:NH, 0:NW]
    left, right, top, bot = m + jl[yy], NW - 1 - m + jr[yy], m + jt[xx], NH - 1 - m + jb[xx]
    mask = (xx >= left) & (xx <= right) & (yy >= top) & (yy <= bot)
    ear = (xx - (NW - 1 - m - NOTE_EAR)) + (yy - (NH - 1 - m - NOTE_EAR)) > NOTE_EAR      # beyond the fold: cut away
    fold = mask & ear
    mask &= ~ear
    n = noise(rng, NH, NW, (40, 16, 7))
    inner = np.minimum.reduce([xx - left, right - xx, yy - top, bot - yy]).astype(float)
    v = 0.26 + 0.40 * n
    v += 0.46 * np.clip(1 - inner / 12.0, 0, 1) ** 1.6
    v += 0.10 * (rng.random((NH, NW)) > 0.985)
    for cx, cy, r in stains:
        d = np.hypot(xx - cx, yy - cy)
        v += 0.16 * np.clip(1 - d / r, 0, 1) * (np.abs(d - r * 0.6) < 2.0)
    idx = np.clip((v * len(PAPER)).astype(int), 0, len(PAPER) - 1)
    for y, x in zip(*np.nonzero(mask)):
        img[y, x] = (*PAPER[idx[y, x]], 255)
    # the folded corner: the sheet's underside, turned up over the cut
    ex, ey = NW - 1 - m - NOTE_EAR, NH - 1 - m - NOTE_EAR
    flap = (xx >= ex) & (yy >= ey) & ((xx - ex) + (yy - ey) <= NOTE_EAR) & mask
    for y, x in zip(*np.nonzero(flap)):
        img[y, x] = (*PAPER[3 if (x - ex) + (y - ey) > NOTE_EAR - 4 else 2], 255)
    for i in range(NOTE_EAR + 1):                                            # the fold's two edges
        for x, y in ((ex + i, ey), (ex, ey + i)):
            if mask[y, x]:
                img[y, x] = (*OUT, 255)
    edge = mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
    for y, x in zip(*np.nonzero(edge)):
        img[y, x] = (*OUT, 255)
    # the ruled line, drawn by hand: a little uneven, with gaps
    for x in range(NOTE_TEXT[0] - 2, NOTE_TEXT[2] + 2) if rule else ():
        if rng.random() > 0.08:
            img[NOTE_RULE_Y + (1 if (x // 23) % 3 == 1 else 0), x] = (*PAPER[4], 255)
    # the cross that puts the note away
    x0, y0, x1, y1 = NOTE_CLOSE
    for i in range(2, x1 - x0 - 2):
        for dx in (0, 1):
            img[y0 + i, x0 + i + dx] = (*OUT, 255)
            img[y0 + i, x1 - 1 - i - dx] = (*OUT, 255)
    return Image.fromarray(img, "RGBA")


def sheet(rng):
    """The settings sheet: the note's parchment, taller, without the writing line."""
    return note(rng, SW, SH, rule=False, stains=((152, 52, 12), (44, 150, 10), (120, 205, 8)), NOTE_CLOSE=SHEET_CLOSE)


def sheet_layout():
    return {"_about": "Where things go on sheet.png, in its own pixels (x0, y0, x1, y1). Written by Art/Pipeline/make_scroll.py.",
            "size": [SW, SH], "body": list(SHEET_BODY), "close": list(SHEET_CLOSE), "margin": 3}


def note_layout():
    return {"_about": "Where things go on note.png, in its own pixels (x0, y0, x1, y1). Written by Art/Pipeline/make_scroll.py.",
            "size": [NW, NH], "text": list(NOTE_TEXT), "input": list(NOTE_INPUT), "close": list(NOTE_CLOSE), "margin": 3}


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    scroll(np.random.default_rng(2026)).save(os.path.join(out, "scroll.png"))
    quill().save(os.path.join(out, "quill.png"))
    seal().save(os.path.join(out, "seal.png"))
    blot().save(os.path.join(out, "blot.png"))
    claw().save(os.path.join(out, "claw.png"))
    note(np.random.default_rng(2027)).save(os.path.join(out, "note.png"))
    with open(os.path.join(out, "note.json"), "w", encoding="utf-8") as f:
        json.dump(note_layout(), f, indent=2)
    sheet(np.random.default_rng(2028)).save(os.path.join(out, "sheet.png"))
    with open(os.path.join(out, "sheet.json"), "w", encoding="utf-8") as f:
        json.dump(sheet_layout(), f, indent=2)
    im = Image.open(os.path.join(out, "sheet.png"))
    back = Image.new("RGBA", (SW * 3 + 40, SH * 3 + 40), (60, 60, 70, 255))
    back.alpha_composite(im.resize((SW * 3, SH * 3), Image.NEAREST), (20, 20))
    back.save(os.path.join(out, "sheet_preview.png"))
    sheet_ = Image.new("RGBA", (W * 3 + 160, H * 3), (60, 60, 70, 255))
    sheet_.alpha_composite(Image.open(os.path.join(out, "scroll.png")).resize((W * 3, H * 3), Image.NEAREST), (0, 0))
    for i, n in enumerate(("quill", "seal", "blot", "claw")):
        im = Image.open(os.path.join(out, f"{n}.png"))
        sheet_.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (W * 3 + 10, 10 + i * 130))
    sheet_.save(os.path.join(out, "preview.png"))
    im = Image.open(os.path.join(out, "note.png"))
    back = Image.new("RGBA", (NW * 3 + 40, NH * 3 + 40), (60, 60, 70, 255))
    back.alpha_composite(im.resize((NW * 3, NH * 3), Image.NEAREST), (20, 20))
    back.save(os.path.join(out, "note_preview.png"))

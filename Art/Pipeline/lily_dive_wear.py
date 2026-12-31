"""What she wears, seen from behind, for the climb into the bin and the dive (lily_dive.py). Tops and what goes round the
hips are drawn from the same data as the front (lily_outfits: "chest" and "loin"); the other items have a painter each here,
by item id. Nothing is listed for what cannot be seen from behind: eyepatch, sunglasses, disguise glasses, the rosette.

Body painters work in the design rows of lily_dive.body_back (before it shifts the body down), bent-over painters in canvas
rows round the rim, head painters on the canvas as the front view's hats do."""
import numpy as np

import lily_base2 as lb
import lily_basics as bs
import lily_royal as ry
import lily_lunar_items as lu
import lily_ragcoat_items as rc
import lily_merc as mc
import lily_village as vl
import lily_capes as cp
import lily_adventure as ad
import lily_work as wk
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
from lily_pixels import Canvas, ell, grow, line, mirror, poly, rect

W, H, CX = lb.W, lb.H, lb.CX


def worn():
    """The item (or outfit) switched on now; None for none."""
    return lo.ACTIVE


# ------------------------------------------------------------------------------- tops
def top(cv, torso):
    c = worn() and worn()["chest"]
    if not c:
        return False
    m = rect(24, 52, 47, 57) & torso
    cv.paint(m, c["mat"], outline=False)
    if c["stripes"]:
        lo.pattern(cv, m, c["stripes"], lambda x, y: y % 3 == 0)
    if c["dots"]:
        lo.pattern(cv, m, c["dots"], lambda x, y: (x + 2 * y) % 5 == 0 and y % 2 == 0, tone=0)
    if c["trim"]:
        cv.paint(m & rect(0, 52, W, 53), c["trim"], outline=False, rim=1)
    if c["straps"]:
        for a, b in (((27, 45), (31, 52)), ((44, 45), (40, 52))):
            cv.px[line([a, b])] = lo.col(c["straps"], 2)
    return True


# ------------------------------------------------------------------------------- round the hips
def hips(cv, torso):
    l = worn() and worn()["loin"]
    if not l:
        return False
    if l["kind"] == "skirt":
        m = poly((24.5, 66), (46.5, 66), (53.5, 85), (17.5, 85))
        cv.paint(m, l["mat"])
        for fx in (27, 44):
            cv.px[line([(fx, 71), (fx + (-2 if fx < 35 else 2), 82)])] = lo.col(l["mat"], 2)
        cv.paint(m & rect(0, 83, W, 85), l["hem"], outline=False, rim=1)
        cv.paint(poly((24.5, 66), (46.5, 66), (47.6, 69.4), (23.4, 69.4)), l["belt"])
    elif l["kind"] == "sarong":
        m = poly((50, 67.5), (41, 71), (30, 70), (20.5, 66), (18, 76), (19, 90), (29, 86), (41, 81), (52.5, 77))
        cv.paint(m, l["mat"])
        lo.pattern(cv, m, l["dots"], lambda x, y: (x * 3 + y * 5) % 11 == 0, tone=0)
        cv.px[line([(52.5, 77), (41, 81), (29, 86), (19, 90)])] = lo.col("aqua", 1)
    else:
        if l["belt"]:
            cv.paint(line([(20, 68), (28, 73), (35.5, 74), (43, 73), (51, 68)], 4), l["belt"], clip=torso)
        top = 75 if l["belt"] else 68           # without its own belt it hangs from the one she wears
        back = poly((29, top), (42, top), (44, 88), (35.5, 92), (27, 88))
        cv.paint(back, l["panel"])
        if l["dots"]:
            lo.pattern(cv, back, l["dots"],
                       lambda x, y: (x + 2 * y) % 5 == 0 and y % 2 == 0, tone=0)
        if l["hem"]:
            cv.px[line([(27, 88), (35, 92), (44, 88)])] = lo.col(l["hem"], 1)
    return True


def hips_bent(cv, hips_m, rim):
    """Bent over the rim: only her hips and legs are out."""
    l = worn() and worn()["loin"]
    if not l:
        return False
    if l["kind"] in ("skirt", "sarong"):
        mat = l["mat"]
        m = poly((CX - 11, rim - 9), (CX + 11, rim - 9), (CX + 18, rim + 10), (CX - 18, rim + 10))
        if l["kind"] == "sarong":
            m = poly((CX - 12, rim - 9), (CX + 12, rim - 9), (CX + 17, rim + 5), (CX - 6, rim + 12), (CX - 17, rim + 9))
        cv.paint(m, mat)
        if l["kind"] == "skirt":
            cv.paint(m & rect(0, rim + 7, W, rim + 10), l["hem"], outline=False, rim=1)
            cv.paint(poly((CX - 12, rim - 9), (CX + 12, rim - 9), (CX + 13, rim - 6), (CX - 13, rim - 6)), l["belt"])
        else:
            lo.pattern(cv, m, l["dots"], lambda x, y: (x * 3 + y * 5) % 11 == 0, tone=0)
    else:
        if l["belt"]:
            cv.paint(line([(CX - 16, rim - 5), (CX, rim - 2), (CX + 16, rim - 5)], 4), l["belt"], clip=hips_m)
        top = rim - 1 if l["belt"] else rim - 7
        flap = poly((CX - 7, top), (CX + 7, top), (CX + 9, rim + 10), (CX, rim + 14), (CX - 9, rim + 10))
        cv.paint(flap, l["panel"])
        if l["dots"]:
            lo.pattern(cv, flap, l["dots"], lambda x, y: (x + 2 * y) % 5 == 0 and y % 2 == 0, tone=0)
        if l["hem"]:
            cv.px[line([(CX - 9, rim + 10), (CX, rim + 14), (CX + 9, rim + 10)])] = lo.col(l["hem"], 1)
    return True


# ------------------------------------------------------------------------------- neck, back, arms, legs, tail
def _band(mat, stripes=None, tail=False):
    def go(cv, info):
        m = poly((29, 40), (42, 40), (45, 43.5), (43, 46), (28, 46), (26, 43.5))
        cv.paint(m, mat)
        if stripes:
            lo.pattern(cv, m, stripes, lambda x, y: x % 3 == 0)
        if tail:
            t = poly((38, 45), (41.5, 45), (42, 57), (38, 57))
            cv.paint(t, mat)
            lo.pattern(cv, t, stripes, lambda x, y: y % 3 == 0)
    return go


def _garland(cv, info):
    cv.px[line([(29, 43), (32, 45.5), (39, 45.5), (42, 43)], 2)] = lo.col("mustard")


def _collar(cv, info):
    cv.paint(poly((26, 43), (45, 43), (43, 48), (35.5, 46), (28, 48)), "purple")


def _cloak(mat, hem):
    def go(cv, info):
        m = poly((24, 44), (47, 44), (53, 62), (57, hem - 2), (48, hem - 5), (41, hem), (35.5, hem - 4), (30, hem), (23, hem - 5),
                 (14, hem - 2), (18, 62))
        cv.paint(m, mat)
        for a, b in (((28, 50), (22, hem - 8)), ((43, 50), (49, hem - 8)), ((35.5, 58), (35.5, hem - 8))):
            cv.px[line([a, b])] = lo.col(mat, 2)
    return go


def _hood_down(cv, info):
    m = poly((27, 43), (44, 43), (45, 48), (41, 55), (35.5, 60), (30, 55), (26, 48))
    cv.paint(m, "forest")
    cv.px[line([(29, 45), (35.5, 47), (42, 45)], 2)] = lo.col("forest", 3)
    cv.px[line([(35.5, 50), (35.5, 57)])] = lo.col("forest", 2)


def _hands(mat):
    def go(cv, info):
        lo.recolor(cv, info["hands"], mat)
    return go


def _shins(mat, other=None, stripes=None):
    def go(cv, info):
        legs = info["shins"]
        if other:
            lo.recolor(cv, legs, mat, only=lambda x, y: (y // 2) % 2 == 0)
            lo.recolor(cv, legs, other, only=lambda x, y: (y // 2) % 2 == 1)
        else:
            lo.recolor(cv, legs, mat)
            if stripes:
                lo.recolor(cv, legs, stripes, from_mat=mat, only=lambda x, y: y % 4 == 0)
    return go


def _bell(cv, x, y):
    cv.paint(rect(x - 2, y - 4, x + 2, y - 3), "xmas", shade=False)
    cv.paint(ell(x - 2, y - 1, x + 2, y + 3), "mustard")


def _bow(mat):
    return lambda cv, x, y: lo.bow(cv, x, y - 4, mat)


BODY = {   # over her back, under the tail
    "autumn_scarf": _band("mustard", "rust", tail=True), "ice_scarf": _band("ice", "fur", tail=True), "garland": _garland,
    "witch_collar": _collar, "rain_cloak_down": _hood_down,
    "ice_mittens": _hands("ice"), "striped_stockings": _shins("purple", "black"), "leg_warmers": _shins("fur", stripes="ice"),
}
OVER_TAIL = {"witch_cape": _cloak("purple", 101), "rain_cloak": _cloak("forest", 99)}   # her tail comes out from under these
TAIL = {"tail_bell": _bell, "pink_bow": _bow("pink"), "aqua_bow": _bow("aqua")}
def _cloak_bent(mat):
    """Bent over, the cloak falls over her hips, down past the back cloth, and holds her tail down: a ridge runs where the
    tail lies, toward the tip that hangs out under the hem (info "sway", -1..1)."""
    def go(cv, info):
        rim, s = info["rim"], info.get("sway", 0.0)
        m = poly((CX - 14, rim - 9), (CX + 14, rim - 9), (CX + 18, rim + 15), (CX + 9 + 2 * s, rim + 13), (CX + 5 * s, rim + 18),
                 (CX - 9 + 2 * s, rim + 13), (CX - 18, rim + 15))
        cv.paint(m, mat)
        cv.px[line([(CX - 2, rim - 6), (CX - 2 + 2 * s, rim + 5), (CX - 2 + 5 * s, rim + 14)])] = lo.col(mat, 0)
        cv.px[line([(CX + 3, rim - 6), (CX + 3 + 2 * s, rim + 5), (CX + 3 + 5 * s, rim + 14)])] = lo.col(mat, 2)
    return go


BENT_OVER_TAIL = {"witch_cape": _cloak_bent("purple"), "rain_cloak": _cloak_bent("forest")}
BENT = {
    "striped_stockings": _shins("purple", "black"), "leg_warmers": _shins("fur", stripes="ice"),
}


def body(cv, info):
    f = worn() and BODY.get(worn()["name"])
    if f:
        f(cv, info)


def holds_tail():
    """True when what is on keeps her tail down while she is bent over."""
    return bool(worn()) and worn()["name"] in ("witch_cape", "rain_cloak", "night_cape", "crimson_train", "tattered_coat", *cp.BACK_OVER_TAIL)


def over_tail(cv, info):
    """What lies over her tail too, drawn after it: the cloaks (bent over, when info has "rim")."""
    f = worn() and (BENT_OVER_TAIL if "rim" in info else OVER_TAIL).get(worn()["name"])
    if f:
        f(cv, info)


def tail(cv, path, t=0.8):
    f = worn() and TAIL.get(worn()["name"])
    if f:
        x, y = path[int(len(path) * t)]
        f(cv, int(round(x)), int(round(y)))


def bent(cv, info):
    f = worn() and BENT.get(worn()["name"])
    if f:
        f(cv, info)


# ------------------------------------------------------------------------------- the back of her head
def _hood(cv, ctx):
    m = poly(*lo.HOOD_OUT)[:, ::-1]                         # its peak to the other side; still lit from the upper left
    cv.paint(m, "forest")
    cv.px[line([(35.5, 31), (35.5, 54)]) & m] = lo.col("forest", 2)
    for a, b in (((25, 40), (26, 54)), ((46, 40), (45, 54))):
        cv.px[line([a, b]) & m] = lo.col("forest", 2)


def _ears(cv, ctx):
    """The front view's ears and band turned round, all of it behind her: the band comes down toward her brow, so from
    here her head and horns stand before it and the ears rise from behind them."""
    t = Canvas()
    lo.bunny_ears(t, ctx)
    over = t.px[:, ::-1].copy()
    pink = np.array(lo.col("pink"), np.uint8)
    over[(over == pink).all(axis=-1)] = lo.col("fur", 2)        # their backs: no pink inside to see
    over[ctx.head[..., 3] > 0] = 0
    over[36:] = 0                                               # no stray end of the band beside her cheek
    cv.px[over[..., 3] > 0] = over[over[..., 3] > 0]


def _tricorn(cv, ctx):
    lo.tricorn(cv, ctx)
    badge = rect(34, 30, 38, 33)
    cv.px[badge & (cv.px[..., 3] > 0)] = lo.col("black")


def _flower(cv, ctx):
    lo.flower(cv, 24, 35, "pink")          # by her left horn: on the viewer's left from behind


def _hat(name):
    """The same hat as everywhere else (lily_hats), seen from behind."""
    def go(cv, ctx):
        import lily_hats
        getattr(lily_hats, name)(cv, "back", ctx.head)
    return go


HEADS = {
    "santa_hat": _hat("santa"), "witch_hat": _hat("witch"), "bunny_ears": _ears, "wreath": _hat("wreath"), "earmuffs": lo.earmuffs,
    "tricorn": _tricorn, "beach_flower": _flower, "rain_hood": _hood,
    "straw_hat": nods.back_straw_hat, "yellow_spikes": nods.back_yellow_spikes, "golden_spikes": nods.back_golden_spikes,
    "golden_mane": nods.back_golden_mane,
    "navy_party_hat": lambda cv, ctx: lo.party_hat(cv, "navy", "silver", "mustard", tilt=-1),
    "pink_party_hat": lambda cv, ctx: lo.party_hat(cv, "pink", "butter", "aqua", tilt=1, streamers=("aqua", "butter")),
}


BODY.update(md.BACK_BODY)
OVER_TAIL.update(md.BACK_OVER_TAIL)
BENT.update(md.BACK_BENT)
BENT_OVER_TAIL.update(md.BACK_OVER_TAIL)        # (the same net: its painter reads only the tail's mask)
HEADS.update(md.BACK_HEADS)
BODY.update(ad.BACK_BODY)
OVER_TAIL.update(ad.BACK_OVER_TAIL)
BENT.update(ad.BACK_BENT)
BENT_OVER_TAIL.update(ad.BACK_OVER_TAIL)
HEADS.update(ad.BACK_HEADS)
BODY.update(ry.BACK_BODY)
OVER_TAIL.update(ry.BACK_OVER_TAIL)
BENT.update(ry.BACK_BENT)
BENT_OVER_TAIL.update(ry.BACK_OVER_TAIL)
HEADS.update(ry.BACK_HEADS)
BODY.update(lu.BACK_BODY)
OVER_TAIL.update(lu.BACK_OVER_TAIL)
BENT.update(lu.BACK_BENT)
BENT_OVER_TAIL.update(lu.BACK_OVER_TAIL)
HEADS.update(lu.BACK_HEADS)
BODY.update(wk.BACK_BODY)
BODY["loose_tee"] = md.back_loose_tee
BENT.update(wk.BACK_BENT)
HEADS.update(wk.BACK_HEADS)
BENT_OVER_TAIL.update(night_cape=_cloak_bent("r_violet"), crimson_train=_cloak_bent("r_crimson"),
                      tattered_coat=_cloak_bent("rc_black"))
BODY.update(bs.BACK_BODY)
BENT.update(bs.BACK_BENT)
BODY.update(rc.BACK_BODY)
OVER_TAIL.update(rc.BACK_OVER_TAIL)
BENT.update(rc.BACK_BENT)
HEADS.update(rc.BACK_HEADS)
BODY.update(mc.BACK_BODY)
BENT.update(mc.BACK_BENT)
HEADS.update(mc.BACK_HEADS)
BODY.update(vl.BACK_BODY)
BENT.update(vl.BACK_BENT)
HEADS.update(vl.BACK_HEADS)
OVER_TAIL.update(vl.BACK_OVER_TAIL)
OVER_TAIL.update(cp.BACK_OVER_TAIL)
BENT_OVER_TAIL.update(cp.BENT_OVER_TAIL)


def head(cv, dy):
    """Puts the hat on the finished back of her head (cv: head_back's canvas, already in place)."""
    f = worn() and HEADS.get(worn()["name"])
    if not f:
        return
    ctx = lo.Ctx()
    ctx.head = np.roll(cv.px, -dy, axis=0)
    t = Canvas()
    f(t, ctx)
    t.px[:] = np.roll(t.px, dy, axis=0)
    cv.blit(t)

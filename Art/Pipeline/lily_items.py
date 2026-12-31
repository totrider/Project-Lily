"""Her wardrobe as single items: one piece per slot, cut out of the outfits of lily_outfits.py. An item is drawn with nothing
else on (lily_wear), so that lily_items_build.py can keep just what it changes. The same ids, with their names and slots, are
in assets/data/items.json for the game."""
import lily_basics as bs
import lily_hats as ht
import lily_work as wk
import lily_ragcoat_items as rc
import lily_merc as mc
import lily_village as vl
import lily_royal as ry
import lily_lunar_items as lu
import lily_capes as cp
import lily_adventure as ad
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
from lily_outfits import TQ_HEAD, _rain  # noqa: F401

ITEMS = {}


def item(id, slots, *, chest=None, loin=None, behind=None, body=None, head_back=None, head=None, arms_front=False,
         side=None, turn_neck=None, turn_body=None, tq_head=None, mittens=None, arm=None, top=False, bottom=False, pouch=False):
    ITEMS[id] = dict(name=id, when="", slots=slots, chest=chest, loin=loin, behind=behind, body=body, head_back=head_back,
                     head=head, arms_front=arms_front, swap={}, side=side, turn_neck=turn_neck, turn_body=turn_body,
                     tq_head=tq_head, mittens=mittens, arm=arm, wear=(top or chest is not None, bottom or loin is not None, pouch))


def of(outfit):
    return next(o for o in lo.OUTFITS if o["name"] == outfit)


item("bare", "")                                     # nothing at all: what the layers are measured against
item("own_top", "top", top=True)
item("own_bottom", "bottom", bottom=True)
item("own_pouch", "pouch", pouch=True)

# ---- tops and what goes round the hips
TOPS = dict(christmas="xmas_top", halloween="witch_top", beach="beach_top", new_year="navy_top", valentine="heart_top",
            easter="easter_top", midsummer="midsummer_top", autumn="autumn_top", pirate="sailor_top", frost="frost_top")
BOTTOMS = dict(christmas="xmas_skirt", halloween="witch_bottom", beach="beach_sarong", new_year="navy_bottom",
               valentine="rose_bottom", easter="easter_bottom", midsummer="midsummer_bottom", autumn="autumn_bottom",
               pirate="sailor_bottom", frost="frost_bottom")
for outfit, id in TOPS.items():
    item(id, "top", chest=of(outfit)["chest"])
for outfit, id in BOTTOMS.items():
    o = of(outfit)
    hips = (lo.SIDE.get(outfit) or {}).get("loin")
    item(id, "bottom", loin=o["loin"], arms_front=o["arms_front"], side=dict(loin=hips) if hips else None)

# her own cut and its variants once more without their belt and buckle: what shows while a belt is worn (items.json "hung"),
# so that the cloth hangs from that belt and she never has two on
HUNG = {"own_bottom": lo.L(), **{id: of(outfit)["loin"] for outfit, id in BOTTOMS.items() if of(outfit)["loin"]["kind"] == "panel"}}
for id, l in list(HUNG.items()):
    item(id + "_hung", "bottom", loin=dict(l, belt=None, buckle=None, stripes=None))

# ---- heads
for outfit, id in dict(christmas="santa_hat", halloween="witch_hat", new_year="navy_party_hat", birthday="pink_party_hat",
                       easter="bunny_ears", midsummer="wreath", frost="earmuffs").items():
    item(id, "head", head=of(outfit)["head"], side=dict(head=lo.SIDE[outfit]["head"]), tq_head=TQ_HEAD[outfit])

_rain_o = of("rain")
item("rain_hood", "head", head_back=_rain_o["head_back"], head=_rain_o["head"], side=dict(head=lo.side_hood("forest")),
     tq_head=TQ_HEAD["rain"])

# the pirate's hat and patch, and the beach's flower and glasses, were drawn together: here they are apart
_TRI = {"H20": lo.from_front(lo._tri(-3), 1, -1, clear=33), "H2": lo.from_front(lo._tri(-5), 2, -1, clear=33),
        "H60": lo.from_side(nods.seated(lo.side_tricorn, 2), 4, -1, clear=33)}
item("tricorn", "head", head=lo.tricorn, side=dict(head=nods.seated(lo.side_tricorn, 2)), tq_head={h: (None, f) for h, f in _TRI.items()})
_PATCH = lo.PATCH_TQ
item("eyepatch", "face", head=lambda cv, ctx: lo.eyepatch(cv), side=dict(head=lo.side_patch),
     tq_head={h: (None, f) for h, f in _PATCH.items()})


def _side_flower(cv, info):
    if not info.pouch:
        lo.flower(cv, 42, 41, "pink")


def _side_shades(cv, info):
    cv.paint(lo.rect(28.5, 35.5, 34.5, 37.5), "black", rim=1)
    lo.put(cv, [(30, 36), (31, 36)], "aqua", 0)
    cv.px[lo.line([(35.5, 37), (42, 38)])] = lo.col("black", 3)


item("beach_flower", "head", head=lambda cv, ctx: lo.flower(cv, 47, 35, "pink"), side=dict(head=_side_flower),
     tq_head={"H20": (None, lo.pick(lo._flower(47, 35), lo._flower(26, 36))),
              "H2": (None, lo.pick(lo._flower(46, 36), lo._flower(29, 35))),
              "H60": (None, lo.pick(lo._flower(46, 39), lambda cv, ctx: None))})
item("sunglasses", "face", head=lo.sunglasses, side=dict(head=_side_shades),
     tq_head={"H20": (None, lo._shades(((28, 33), (36, 42)), 32, (26, 44))),
              "H2": (None, lo._shades(((30, 34), (37, 43)), 32, (None, 45))),
              "H60": (None, lo.seq(lo._shades(((33, 39),), 33, (None,)),
                                   lambda cv, ctx: cv.px.__setitem__(lo.line([(40, 35), (46, 36)]), lo.col("black", 3))))})
item("moustache_glasses", "face", head=of("april_fools")["head"], side=dict(head=lo.side_fools), tq_head=TQ_HEAD["april_fools"])

# the nods: a hat and hair (drawn in lily_nods, every view)
for id, front, side, behind in (("straw_hat", nods.straw_hat, nods.side_straw_hat, None),
                                ("yellow_spikes", nods.yellow_spikes, nods.side_yellow_spikes, None),
                                ("golden_spikes", nods.golden_spikes, nods.side_golden_spikes, None),
                                ("golden_mane", nods.golden_mane, nods.side_golden_mane, nods.mane_back)):
    item(id, "head", head=front, behind=behind, side=dict(head=side), tq_head=nods.turn_yellow() if id == "yellow_spikes" else
         {h: (None, nods.turn_straw_head(h)) for h in ("H20", "H2", "H60")} if id == "straw_hat" else nods.turn_gold(mane=id == "golden_mane"))

# ---- the modern sets (lily_modern): a front painter, and one painter for the side walk and the turn poses
def piece(id, slots, front, masks, **kw):
    item(id, slots, body=front, side=dict(body=masks), turn_body=[masks], **kw)
    ITEMS[id]["own_front"] = True


piece("plain_tee", "top", md.plain_tee_front, md.plain_tee_masks, arm=dict(upper=("white2", 0.8)))
piece("loose_tee", "top", wk.dig_top, md.shaped(wk.dig_top_masks, "c_cream"), arm=dict(upper=("c_cream", 0.7)))
piece("studded_belt", "waist", md.studded_front, md.studded_masks, arms_front=True)
piece("ranger_belt", "waist", ad.ranger_belt_front, ad.ranger_belt_masks, arms_front=True)
piece("war_belt", "waist", ad.war_belt, ad.war_belt_masks, arms_front=True)
piece("band_tee", "top", md.tee_front, md.tee_masks, arm=dict(upper=("tee", 0.8)))
piece("ripped_shorts", "bottom", md.shorts_front, md.shorts_masks, arms_front=True)
piece("studded_wristbands", "arms", md.wristbands_front, md.wristbands_masks, arm=dict(fore=("tee", 0.65, 0.95)))
piece("choker", "neck", md.choker_front, md.choker_masks)
piece("goth_corset", "top", md.corset_front, md.corset_masks)
piece("ragged_skirt", "bottom", md.goth_skirt_front, md.goth_skirt_masks, arms_front=True)
piece("fishnets", "legs", md.fishnet_front, md.fishnet_masks)
piece("fishnet_tail", "tail", md.fishnet_tail_front, md.fishnet_tail_masks)
piece("fishnet_sleeves", "arms", md.gloves_front, md.gloves_masks,
      arm=dict(upper=("tee", 1.0), fore=("tee", 0.0, 1.0), hand="tee", net=True))
piece("goth_boots", "feet", md.boots_front, md.boots_masks)
piece("cottage_blouse", "top", md.blouse_front, md.blouse_masks,
      arm=dict(upper=("cream2", 1.0), fore=("cream2", 0.0, 0.3)))
piece("apron_skirt", "bottom", md.apron_front, md.apron_masks, arms_front=True)
item("kerchief", "head", **md.head_views(md.kerchief, md.side_kerchief))
piece("sport_tank", "top", md.tank_front, md.tank_masks)
piece("running_shorts", "bottom", md.sport_shorts_front, md.sport_shorts_masks, arms_front=True)
piece("sweatbands", "arms", md.sweatbands_front, md.sweatbands_masks, arm=dict(fore=("coral", 0.65, 0.95)))
piece("sneakers", "feet", md.sneakers_front, md.sneakers_masks)
item("sport_cap", "head", **md.cap_views())

# ---- the adventure sets (lily_adventure)
piece("ranger_tunic", "top", ad.tunic_front, ad.tunic_masks, arm=dict(upper=("tunic", 0.8)))
piece("ranger_trousers", "bottom", ad.trousers_front, ad.trousers_masks, arms_front=True)
piece("leather_bracers", "arms", ad.bracers_front, ad.bracers_masks, arm=dict(fore=("boot", 0.35, 0.95)))
piece("leather_boots", "feet", ad.ranger_boots_front, ad.ranger_boots_masks)
item("quiver", "back", behind=ad.quiver_behind, body=ad.strap_front, side=dict(body=ad.quiver_masks))
ITEMS["quiver"]["own_front"] = True
item("ranger_cap", "head", **ad.cap_views())
piece("breastplate", "top", ad.plate_front, ad.plate_masks, arm=dict(upper=("steel", 0.45)))
piece("plate_faulds", "bottom", ad.war_bottom_front, ad.war_bottom_masks, arms_front=True)
piece("vambraces", "arms", ad.vambraces_front, ad.vambraces_masks, arm=dict(fore=("steel", 0.3, 0.95)))
piece("greaves", "feet", ad.greaves_front, ad.greaves_masks)
piece("tail_plates", "tail", ad.tail_front, ad.tail_masks)
item("plate_helm", "head", **ht.views(ht.plate_helm))
piece("mage_robe", "top", ad.robe_top_front, ad.robe_top_masks, arm=dict(upper=("plum", 1.0), fore=("plum", 0.0, 0.85)))
piece("mage_skirt", "bottom", ad.robe_skirt_front, ad.robe_skirt_masks, arms_front=True)
item("mage_hood", "head", **ad.hood_views())

# ---- the royal sets (lily_royal)
piece("crimson_bodice", "top", ry.crimson_top_front, ry.crimson_top_masks, arm=dict(upper=("r_crimson", 0.35)))
piece("crimson_gown", "bottom", ry.crimson_gown_front, ry.crimson_gown_masks, arms_front=True)
item("crimson_train", "back", behind=ry.crimson_train_behind, side=dict(body=ry.crimson_train_masks))
piece("crimson_bangles", "arms", ry.bangles_front, ry.bangles_masks, arm=dict(fore=("brass", 0.7, 0.9)))
item("royal_crown", "head", **ht.views(ht.royal_crown))
piece("jade_robe", "top", ry.jade_top_front, ry.jade_top_masks, arm=dict(upper=("r_jade", 1.0), fore=("r_jade", 0.0, 0.85)))
piece("jade_skirt", "bottom", ry.jade_skirt_front, ry.jade_skirt_masks, arms_front=True)
piece("jade_bangles", "arms", ry.jade_bangles_front, ry.jade_bangles_masks, arm=dict(fore=("r_jade", 0.7, 0.9)))
piece("jade_tail_ring", "tail", ry.jade_ring_front, ry.jade_ring_masks)
item("jade_headdress", "head", **ht.views(ht.jade_headdress))
piece("night_bodice", "top", ry.night_body, ry.night_top_masks)
piece("night_gown", "bottom", ry.night_gown_front, ry.night_gown_masks, arms_front=True)
# the skill capes (lily_capes): the cloth behind her and the short mantle over her shoulders
# ---- the skill outfits (lily_work)
for id, slot, front, masks, arm in wk.PIECES:
    piece(id, slot, front, masks, arm=arm, arms_front=slot == "waist" or id in wk.HANDS_IN_FRONT)
    if id in wk.HANDS_IN_FRONT:
        ITEMS[id]["over"] = "top"       # bib, apron, sash, belt: over the shirt (items.json says the same)
for id, (behind, front, masks) in wk.PACKS:
    item(id, "back", behind=behind, body=front, side=dict(body=masks))
# rows each sits down on her skull in the side view, the brim left clear of her eye
HAT_DROP = dict(chef_toque=1, pith_helmet=2, smith_goggles=1, brawler_headband=2, angler_hat=1,
                scrounger_cap=2)
for id, front, side in wk.HATS:
    if id in HAT_DROP:
        side = nods.seated(side, HAT_DROP[id])
    item(id, "head", **wk.head_views(front, side))
ITEMS["miner_helmet"]["tq_head"] = {h: (None, wk.turn_dig_helmet(h)) for h in ("H20", "H2", "H60")}
# hats drawn once from one table of where her skull is in each view (lily_hats)
for id, draw in dict(santa_hat=ht.santa, sport_cap=ht.cap, angler_hat=ht.angler, ranger_cap=ht.ranger, witch_hat=ht.witch, brawler_headband=ht.brawler_headband,
                     smith_goggles=ht.smith_goggles, chef_toque=ht.toque, pith_helmet=ht.pith, moustache_glasses=ht.moustache, scrounger_cap=ht.scrounger, kerchief=ht.kerchief,
                     tricorn=ht.tricorn, wreath=ht.wreath, bunny_ears=ht.bunny_ears, earmuffs=ht.earmuffs).items():
    ITEMS[id].update(ht.views(draw))
for c in cp.CAPES:
    item(cp.ITEM_IDS[c[0]], "neck back", behind=lambda cv, c=c: cp.front_cape(cv, c),
         body=lambda cv, info, c=c: cp.front_mantle(cv, c), turn_neck=lambda cv, c=c: cp.front_mantle(cv, c),
         side=dict(body=cp.side(c)))
item("night_cape", "back", behind=ry.night_cape_behind, side=dict(body=ry.night_cape_masks))
piece("night_gloves", "arms", ry.gloves_front, ry.gloves_masks, arm=dict(fore=("r_night", 0.0, 1.0), hand="r_night"))
item("moon_tiara", "head", **ht.views(ht.moon_tiara))

# ---- the ragged coat set (lily_ragcoat_items)
for id, slot, front, masks, arm in rc.PIECES:
    piece(id, slot, front, masks, arm=arm, arms_front=id in ("belted_shorts", "ragged_belts"))
ITEMS["belted_shorts"]["over"] = "top"
item("tattered_coat", "back", behind=rc.coat_behind, body=rc.coat_front, side=dict(body=rc.coat_masks),
     turn_neck=rc.coat_collar, turn_body=[rc.coat_sleeves], arm=dict(upper=("rc_black", 0.9)))
ITEMS["tattered_coat"].update(own_front=True, over="top")
item("black_mane", "head", **rc.hair_views())

# ---- the mercenary sets (lily_merc); the blue one's hair is yellow_spikes
for id, slot, front, masks, arm in mc.PIECES:
    piece(id, slot, front, masks, arm=arm, arms_front=id in mc.HANDS_IN_FRONT)
item("swept_quills", "head", **mc.hair_views())

# ---- the village adventurer (lily_village)
for id, slot, front, masks, arm in vl.PIECES:
    piece(id, slot, front, masks, arm=arm, arms_front=id in vl.HANDS_IN_FRONT)
item(vl.HAIR, "head", **vl.hair_views())
item(vl.FALL, "back", behind=vl.hair_behind, side=dict(body=vl.fall_masks))

# ---- Chinese New Year (lily_lunar_items)
for id, slots, front, masks, arm, in_front in lu.PIECES:
    piece(id, slots, front, masks, arm=arm, arms_front=in_front)
for id, views in lu.HEADS.items():
    item(id, "head", **views)

# ---- plain clothes in two dyes, hers from the start (lily_basics)
for id, (_, slots, front, masks, kw, _dyes) in bs.PIECES.items():
    piece(id, slots, bs.finish(front, slots == "feet"), bs.finish(masks, slots == "feet"), **kw)

# ---- neck and back
item("witch_collar", "neck", body=lambda cv, info: lo.cape_collar(cv, "purple", "orange"),
     side=dict(body=lo.side_neck(lo._side_collar)), turn_neck=lo.TURN_NECK["halloween"])
item("garland", "neck", body=lambda cv, info: lo.garland(cv), side=dict(body=lo.side_neck(lo._side_garland)),
     turn_neck=lo.TURN_NECK["new_year"])
item("autumn_scarf", "neck", body=lambda cv, info: lo.scarf(cv, "mustard", "rust"),
     side=dict(body=lo.side_scarf("mustard", "rust")), turn_neck=lo.TURN_NECK["autumn"])
item("ice_scarf", "neck", body=lambda cv, info: lo.scarf(cv, "ice", "fur", tail_left=False),
     side=dict(body=lo.side_scarf("ice", "fur")), turn_neck=lo.TURN_NECK["frost"])
item("rosette", "neck", body=lambda cv, info: lo.rosette(cv, 28, 70), side=dict(body=lo.side_rosette),
     turn_neck=lo.TURN_NECK["birthday"])
item("witch_cape", "back", behind=lo.cape("purple"), side=dict(body=lo.side_cloak("purple", 112, jag=True)))
item("rain_cloak", "neck back", behind=_rain_o["behind"], body=_rain_o["body"],
     side=dict(body=lo.both(lo.side_cloak("forest", 110), lo.side_capelet("forest"))), turn_neck=lo.TURN_NECK["rain"])

# not a thing of its own: what the rain cloak shows as well while no rain hood is up (items.json "loose")
item("rain_cloak_down", "back", behind=lambda cv: lo.cloak_hood_back(cv, "forest"), side=dict(body=lo.side_hood_down("forest")))

# ---- arms, legs, tail
item("ice_mittens", "arms", body=lambda cv, info: lo.mittens(cv, info, "ice"), side=dict(body=lo.side_mittens("ice")),
     turn_body=[lo.side_mittens("ice")], mittens="ice")
item("striped_stockings", "legs", body=lambda cv, info: lo.leg_stripes(cv, info, "purple", "black"),
     side=dict(body=lo.side_legs("purple", "black")), turn_body=[lo.side_legs("purple", "black")])
item("leg_warmers", "legs", body=lambda cv, info: lo.leg_warmers(cv, info, "fur", "ice"),
     side=dict(body=lo.side_legs("fur", stripes="ice")), turn_body=[lo.side_legs("fur", stripes="ice")])
item("tail_bell", "tail", body=lo.tail_bell, side=dict(body=lo.side_tail("bell")), turn_body=[lo.side_tail("bell")])
item("pink_bow", "tail", body=lambda cv, info: lo.tail_bow(cv, info, "pink"), side=dict(body=lo.side_tail("bow", "pink")),
     turn_body=[lo.side_tail("bow", "pink")])
item("aqua_bow", "tail", body=lambda cv, info: lo.tail_bow(cv, info, "aqua"), side=dict(body=lo.side_tail("bow", "aqua")),
     turn_body=[lo.side_tail("bow", "aqua")])

# the outfits as sets of items (her own clothes fill top, bottom and pouch wherever a set does not)
SETS = {
    "christmas": ["santa_hat", "xmas_top", "xmas_skirt", "tail_bell"],
    "halloween": ["witch_hat", "witch_collar", "witch_cape", "witch_top", "witch_bottom", "striped_stockings"],
    "beach": ["beach_flower", "sunglasses", "beach_top", "beach_sarong"],
    "new_year": ["navy_party_hat", "garland", "navy_top", "navy_bottom"],
    "valentine": ["heart_top", "rose_bottom", "pink_bow"],
    "easter": ["bunny_ears", "easter_top", "easter_bottom"],
    "midsummer": ["wreath", "midsummer_top", "midsummer_bottom"],
    "autumn": ["autumn_scarf", "autumn_top", "autumn_bottom"],
    "pirate": ["tricorn", "eyepatch", "sailor_top", "sailor_bottom"],
    "april_fools": ["moustache_glasses"],
    "frost": ["earmuffs", "ice_scarf", "frost_top", "frost_bottom", "ice_mittens", "leg_warmers"],
    "rain": ["rain_hood", "rain_cloak"],
    "birthday": ["pink_party_hat", "rosette", "aqua_bow"],
}
# worn on the skin: a top's sleeve covers these (bracers, gloves and bangles lie over it)
for skin_wear in ("fishnet_sleeves", "hand_wraps", "sweatbands", "bandaged_arm"):
    ITEMS[skin_wear]["over"] = "bottom"
ITEMS["lucky_knot"]["over"] = "feet"       # her tail is behind her: a dress or skirt hangs over what is tied to it

# drawn back to front; an item with several slots goes at the first of these it fills
ORDER = ["back", "legs", "feet", "bottom", "top", "waist", "pouch", "arms", "tail", "neck", "face", "head"]
# in side views (frames "*_side_*") the cape hangs beside her, so it lies over her bottom, top and pouch (with an opening where the pouch is)
ORDER_SIDE = ["legs", "feet", "bottom", "top", "waist", "pouch", "back", "arms", "tail", "neck", "face", "head"]
# seen from behind (lily_dive.py: the climb and the dive) the cape covers her top, belt, pouch and tail
ORDER_BACK = ["legs", "feet", "bottom", "top", "waist", "pouch", "arms", "tail", "back", "neck", "face", "head"]


def hung(ids):
    """These worn things as they are drawn: with something round her waist, a loincloth hangs from that."""
    belted = any("waist" in ITEMS[i]["slots"].split() for i in ids)
    return [i + "_hung" if belted and i in HUNG else i for i in ids]

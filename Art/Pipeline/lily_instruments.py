"""Her instruments: weapons that are played, not swung. Drawn in lily_band.py (the guitar in lily_oddments.py); here is what lily_finds and lily_wield take."""
import lily_band

WEAPONS = [lily_band.entry(id_, label, tilt) for id_, label, tilt in (
    ("w_ocarina", "Ocarina", 0), ("w_dream_flute", "Sleepy flute", 0), ("w_war_horn", "War horn", 0), ("w_skull_trumpet", "Skull trumpet", 0),
    ("w_wind_baton", "Wind baton", 30), ("w_banjo", "Banjo", 25), ("w_lute", "Lute", 25), ("w_keytar", "Keytar", 20), ("w_harp", "Golden harp", 0),
    ("w_bongos", "Bongos", 0), ("w_triangle", "Triangle", 0))]
# the beater is not a find of its own: it is what her hand holds while the triangle hangs from the other
PARTS = {"w_beater"}
PARTS_DRAWN = [lily_band.entry("w_beater", "Triangle beater", 0)]
# where in its picture the notes leave each
MUZZLE = {
    "w_ocarina": (2, 14), "w_dream_flute": (1, 7), "w_war_horn": (5, 12), "w_skull_trumpet": (1, 14), "w_wind_baton": (1, 12), "w_banjo": (52, 13),
    "w_lute": (42, 16), "w_keytar": (36, 12), "w_harp": (18, 18), "w_bongos": (20, 7), "w_triangle": (13, 18),
}
IDS = set(MUZZLE) | {"w_metal_guitar"}

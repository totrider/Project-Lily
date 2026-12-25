"""The basic weapons (Design/basic-weapons.md): one of each type in each material, drawn on lily_hook's Art canvas. A type
is one shape; the material gives its colours and its surface. lily_finds adds these to its WEAPONS; how each type is held and
swung is in lily_wield (BY_TYPE). Weapon ids: w_<material>_<type>. All point left, the grip on the canvas's middle row."""
import lily_hook as lh

lh.MAT.update({
    "train": ("f0cf98", "c99a5e", "96693a", "4e3018"),      # pale practice wood
    "haft": ("b9855a", "8c5c38", "633c22", "321c0e"),       # the darker wood of a shaft
    "brz": ("ffd9a0", "d08c45", "96582a", "4c2810"),
    "stl": ("f4f8fc", "aebaca", "6c7a90", "2e384a"),
    "gld": ("fff6ae", "f5c832", "bf8614", "664006"),
    "crystal": ("ffffff", "cdeeff", "8fc4e8", "3d6a96"),
    "sinew": ("fffaf0", "e8dcc0", "b8a888", "6a5c44"),      # a practice weapon's cloth
})

# material -> the striking part, the fittings, the grip's binding
MATERIALS = {
    "wood": ("train", "haft", "sinew"),
    "bronze": ("brz", "brz", "leather"),
    "steel": ("stl", "stl", "leather"),
    "gold": ("gld", "gld", "ruby"),
    "gem": ("crystal", "silver", "indigo"),
}


def _poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def _rect(a, box, mat, tone=None):
    a.fill(a.mask("rect", box), mat, tone)


def _line(a, pts, mat, tone):
    a.fill(a.mask("line", pts), mat, tone)


def _bar(a, x0, x1, c, half, mat):
    """A level shaft: lit along the top, shaded along the bottom."""
    _rect(a, [x0, c - half, x1, c + half], mat, 1)
    for x in range(x0, x1 + 1):
        a.put(x, c - half, mat, 0), a.put(x, c + half, mat, 2)


def _bound(a, x0, x1, c, half, mat):
    """The binding where her hands go."""
    _bar(a, x0, x1, c, half, mat)
    for x in range(x0 + 1, x1 - 1, 3):
        a.put(x, c - half + 1, mat, 3), a.put(x + 1, c, mat, 3), a.put(x + 1, c + half - 1, mat, 3)


def _grain(a, c, xs):
    """Knots and grain on practice wood."""
    for x, dy in xs:
        a.put(x, c + dy, "train", 2), a.put(x + 1, c + dy, "train", 2), a.put(x + 2, c + dy, "train", 2)


def _facets(a, x0, x1, c, half, n):
    """Cut crystal between x0 and x1: flat facets either side of a ridge, with slanting edges like cleaved stone."""
    xs = [x0 + round(i * (x1 - x0) / n) for i in range(n + 1)]
    for left, right in zip(xs, xs[1:]):
        mid = (left + right) // 2
        _poly(a, [(left, c - 1), (mid, c - half), (right, c - 1)], "crystal", 0)
        _poly(a, [(left, c + 1), (mid, c + half), (right, c + 1)], "crystal", 2)
    _line(a, [(x0, c), (x1, c)], "crystal", 0)
    for left, right in zip(xs, xs[1:]):
        mid = (left + right) // 2
        _line(a, [(left, c - 1), (mid, c - half + 1)], "crystal", 2)
        _line(a, [(mid, c - half + 1), (mid + 3, c - 1)], "crystal", 1)
        _line(a, [(left + 3, c + 1), (mid + 2, c + half - 1)], "crystal", 3)


def sword(a, material):
    head, metal, wrap = MATERIALS[material]
    c = a.h // 2
    if material == "wood":
        _poly(a, [(3, c - 1), (6, c - 3), (37, c - 3), (37, c + 3), (6, c + 3), (3, c + 1)], head, 1)
        _line(a, [(6, c - 3), (37, c - 3)], head, 0), _line(a, [(6, c + 3), (37, c + 3)], head, 2)
        _grain(a, c, ((9, 0), (17, 1), (24, -1), (31, 0)))
        _rect(a, [38, c - 6, 40, c + 6], metal)
    else:
        _poly(a, [(2, c), (9, c - 4), (37, c - 4), (37, c + 4), (9, c + 4)], head, 1)
        if material == "gem":
            _facets(a, 9, 37, c, 4, 3)
        else:
            _line(a, [(9, c - 4), (37, c - 4)], head, 0), _line(a, [(9, c - 3), (37, c - 3)], head, 0)
            _line(a, [(9, c + 3), (37, c + 3)], head, 2), _line(a, [(9, c + 4), (37, c + 4)], head, 2)
            _line(a, [(3, c), (9, c)], head, 0), _line(a, [(10, c), (34, c)], head, 2)             # the edge and the fuller
        _poly(a, [(37, c - 7), (40, c - 6), (41, c - 2), (41, c + 2), (40, c + 6), (37, c + 7), (38, c + 2), (38, c - 2)], metal)
    _bound(a, 41 if material == "wood" else 42, 50, c, 1, wrap)
    _poly(a, [(51, c - 2), (54, c), (51, c + 2)], metal)


def spear(a, material):
    head, metal, wrap = MATERIALS[material]
    c = a.h // 2
    _bar(a, 18, 95, c, 1, "haft")
    if material == "wood":                                              # a practice spear: the point bundled in cloth
        a.fill(a.mask("ellipse", [6, c - 4, 19, c + 4]), "sinew")
        for x in (10, 14):
            _line(a, [(x, c - 3), (x + 2, c + 3)], "sinew", 2)
        _rect(a, [19, c - 2, 21, c + 2], "leather")
    else:
        _poly(a, [(2, c), (11, c - 5), (19, c - 2), (20, c), (19, c + 2), (11, c + 5)], head, 1)
        if material == "gem":
            _poly(a, [(3, c - 1), (11, c - 5), (18, c - 1)], head, 0), _poly(a, [(3, c + 1), (11, c + 5), (18, c + 1)], head, 2)
            _line(a, [(3, c), (19, c)], head, 0)
            _line(a, [(8, c - 1), (11, c - 4)], head, 2), _line(a, [(11, c - 4), (15, c - 1)], head, 1), _line(a, [(9, c + 1), (13, c + 4)], head, 3)
        else:
            _line(a, [(3, c), (11, c - 4)], head, 0), _line(a, [(11, c - 4), (19, c - 2)], head, 0)
            _line(a, [(4, c + 1), (11, c + 4)], head, 2), _line(a, [(11, c + 4), (19, c + 2)], head, 2)
            _line(a, [(5, c), (18, c)], head, 2)
        _rect(a, [20, c - 3, 22, c + 3], metal)                          # the socket
        _poly(a, [(23, c - 2), (28, c - 1), (28, c + 1), (23, c + 2)], metal)
    _bound(a, 56, 72, c, 1, wrap)
    _rect(a, [94, c - 2, 97, c + 2], metal)                              # the butt


def hammer(a, material):
    head, metal, wrap = MATERIALS[material]
    c = a.h // 2
    _bar(a, 20, 85, c, 2, "haft")
    if material == "wood":                                              # a big round-ended mallet
        _poly(a, [(5, c - 13), (21, c - 13), (23, c - 11), (23, c + 11), (21, c + 13), (5, c + 13), (3, c + 11), (3, c - 11)], head, 1)
        _rect(a, [4, c - 12, 9, c + 12], head, 0), _rect(a, [18, c - 12, 22, c + 12], head, 2)
        for x, y in ((8, -7), (11, 5), (13, -2), (9, 9), (14, -10)):
            _line(a, [(x, c + y), (x + 4, c + y)], head, 2)
        _rect(a, [3, c - 8, 23, c - 6], metal), _rect(a, [3, c + 6, 23, c + 8], metal)
    elif material == "gem":                                             # one great cut crystal in a silver band
        _poly(a, [(7, c - 15), (19, c - 15), (24, c - 9), (24, c + 9), (19, c + 15), (7, c + 15), (2, c + 9), (2, c - 9)], head, 1)
        _poly(a, [(7, c - 15), (19, c - 15), (13, c - 7)], head, 0), _poly(a, [(2, c - 9), (7, c - 15), (13, c - 7), (8, c)], head, 0)
        _poly(a, [(24, c - 9), (24, c + 9), (18, c)], head, 2), _poly(a, [(7, c + 15), (19, c + 15), (13, c + 7)], head, 2)
        _poly(a, [(13, c + 7), (19, c + 15), (24, c + 9), (18, c)], head, 3)
        _line(a, [(13, c - 7), (18, c), (13, c + 7), (8, c), (13, c - 7)], head, 0)
        _line(a, [(2, c + 9), (8, c)], head, 2)
        _rect(a, [23, c - 5, 27, c + 5], metal)
    else:
        _poly(a, [(4, c - 14), (22, c - 14), (24, c - 12), (24, c + 12), (22, c + 14), (4, c + 14), (2, c + 12), (2, c - 12)], head, 1)
        _rect(a, [3, c - 13, 23, c - 10], head, 0), _rect(a, [3, c + 10, 23, c + 13], head, 2)    # the two striking faces
        _line(a, [(3, c - 9), (23, c - 9)], head, 3), _line(a, [(3, c + 9), (23, c + 9)], head, 3)
        _rect(a, [9, c - 5, 17, c + 5], head, 2), _rect(a, [10, c - 4, 16, c + 4], head, 1)
        _line(a, [(10, c - 4), (16, c - 4)], head, 0), _line(a, [(5, c - 8), (5, c + 8)], head, 0)
        _rect(a, [25, c - 4, 27, c + 4], metal)
    _bound(a, 62, 84, c, 2, wrap)
    _rect(a, [85, c - 3, 88, c + 3], metal)


# type -> drawing, canvas, where her near fist closes, the labels' word, great = the great size class
TYPES = {
    "sword": (sword, (56, 27), (46, 13), False),
    "spear": (spear, (100, 17), (64, 8), False),
    "hammer": (hammer, (90, 35), (74, 17), True),
}

WEAPONS = [(f"w_{m}_{t}", f"{m} {t}", (lambda a, fn=fn, m=m: fn(a, m)), size, grip, 35)
           for t, (fn, size, grip, _) in TYPES.items() for m in MATERIALS]
GREAT = {f"w_{m}_{t}" for t, spec in TYPES.items() if spec[3] for m in MATERIALS}
IDS = {w[0] for w in WEAPONS}


def type_of(weapon):
    """The type of a basic weapon ("sword", "spear", "hammer"), or None for any other."""
    return weapon.rsplit("_", 1)[1] if weapon in IDS else None

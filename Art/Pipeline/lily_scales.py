"""Her scale markings: clusters of small dark flakes on the shoulders and upper hips, placed by the user on mock-ups
(2026-12-29). Each set is {row: columns}. The front view's are design coordinates; the side and three-quarter views' are
offsets from the near shoulder and hip joint, so they ride on the body as it moves. Painted last, on bare skin only: what
she wears covers them."""
import numpy as np
from lily_pixels import MAT, rgb

FRONT_SHOULDER_L = {43: (24, 26, 27,), 44: (23, 24, 27, 28,), 45: (26,), 46: (22, 23, 25, 26,), 47: (20, 22, 23,), 48: (27,), 49: (22,)}
FRONT_HIP_L = {74: (25,), 75: (25, 26,), 76: (25, 26, 27,), 77: (25, 29,), 78: (27,), 79: (24, 25, 26,), 80: (24, 25, 26,), 81: (25,), 82: (22,), 83: (25, 26,), 84: (25,)}
FRONT_SHOULDER_R = {43: (44, 46, 47,), 44: (42, 43, 46, 47, 49,), 45: (44,), 46: (44, 45, 47, 48,), 47: (47, 48, 50,), 48: (43,), 49: (48,)}
FRONT_HIP_R = {73: (48, 49,), 74: (46, 49, 50,), 75: (45, 46, 47, 50, 51,), 76: (44, 45, 46, 47, 48,), 77: (42, 46, 47, 50,), 78: (44, 49, 50,), 79: (45, 46, 47, 50,), 80: (45, 46, 47,), 81: (46, 49, 50,), 82: (49, 50,), 83: (45, 46,), 84: (46,)}
SIDE_SHOULDER = {-4: (-2, 0, 1,), -3: (-3, -2, 0, 1, 2, 4,), -2: (-4, -3, 0, 1, 3, 5,), -1: (-2, 4,), 0: (-2, -1, 1, 2,), 1: (1, 2, 4,), 2: (-3,), 3: (2,)}
SIDE_HIP = {-7: (10,), -6: (8, 9,), -5: (-1, 0, 2, 6,), -4: (-1, 0, 8, 9,), -3: (2, 7, 8, 9,), -2: (3, 4, 8, 9,), -1: (3, 4, 5,), 0: (4, 7, 8,), 1: (7,), 2: (3, 4,), 3: (4,)}
TQ_SHOULDER = {-4: (-1, 0,), -3: (-2, -1, 0, 2,), -2: (-2, -1, 2, 3,), -1: (0,), 0: (0, 1, 3, 4,), 1: (3, 4,), 2: (-1,), 3: (4,)}
TQ_HIP = {-9: (6,), -8: (5, 6, 7,), -7: (6, 7, 8,), -6: (4, 7, 8,), -5: (-2, 4, 5,), -4: (-2, -1, 4, 7, 8,), -3: (6, 7, 8,), -2: (3, 4, 7, 8,), -1: (2, 3, 4,), 0: (3, 6, 7,), 1: (6, 7,), 2: (2, 3,), 3: (3, 6,)}


def paint(cv, flakes, anchor=(0.0, 0.0), mask=None):
    """Put a cluster on whatever of her own skin is there (never on outlines, cloth or outside `mask`)."""
    ax, ay = int(round(anchor[0])), int(round(anchor[1]))
    skin = [np.array(rgb(c)) for c in MAT["red"][:3]]
    patch = (*rgb(MAT["patch"][1]), 255)
    h, w = cv.px.shape[:2]
    for dy, cols in flakes.items():
        for dx in cols:
            x, y = ax + dx, ay + dy
            if not (0 <= x < w and 0 <= y < h) or (mask is not None and not mask[y, x]):
                continue
            if cv.px[y, x, 3] > 0 and any((cv.px[y, x, :3] == c).all() for c in skin):
                cv.px[y, x] = patch

"""Tray icon: Lily's front-facing head, drawn small by the same code as the base sprite (no scaling of finished pixels).
Usage: python -I make_icon.py <out.png> [head scale] [size]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_base2 as lb

if __name__ == "__main__":
    out = sys.argv[1]
    k = float(sys.argv[2]) if len(sys.argv) > 2 else 0.7
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 32
    head = lb.draw_head(k, "E1", "I4", "open", "smile").image()
    box = head.getchannel("A").getbbox()
    head = head.crop(box)
    w, h = head.size
    if w > size or h > size:        # too big for the icon: keep the face, trim the horn tips and spine points evenly
        x0, y0 = max(0, (w - size) // 2), max(0, h - size)
        head = head.crop((x0, y0, x0 + min(w, size), y0 + min(h, size)))
        w, h = head.size
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.alpha_composite(head, ((size - w) // 2, size - h - (size - h) // 2))
    icon.save(out)
    print(f"head {w}x{h} at scale {k} -> {out}")

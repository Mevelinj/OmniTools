"""Ikon sederhana digambar dengan PIL (tidak bergantung emoji/font sistem)."""
from PIL import Image, ImageDraw
import customtkinter as ctk

_S = 96
_cache = {}


def _draw(name, color):
    im = Image.new("RGBA", (_S, _S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = 8
    if name == "home":
        d.line([(10, 48), (48, 14), (86, 48)], fill=color, width=w, joint="curve")
        d.line([(22, 42), (22, 84), (74, 84), (74, 42)], fill=color, width=w, joint="curve")
        d.rectangle([40, 58, 56, 84], outline=color, width=w - 2)
    elif name == "tools":
        d.line([(22, 74), (62, 34)], fill=color, width=14)
        d.ellipse([52, 10, 84, 42], outline=color, width=w)
        d.rectangle([62, 8, 74, 24], fill=(0, 0, 0, 0))
        d.line([(70, 70), (30, 30)], fill=color, width=w)
        d.polygon([(18, 18), (30, 24), (24, 30)], fill=color)
    elif name == "clock":
        d.ellipse([12, 12, 84, 84], outline=color, width=w)
        d.line([(48, 48), (48, 26)], fill=color, width=w)
        d.line([(48, 48), (64, 58)], fill=color, width=w)
    elif name == "user":
        d.ellipse([30, 10, 66, 46], outline=color, width=w)
        d.arc([14, 52, 82, 124], 180, 360, fill=color, width=w)
    elif name == "cart":
        d.line([(8, 16), (24, 16), (34, 62), (76, 62), (86, 30), (26, 30)], fill=color, width=w - 1, joint="curve")
        d.ellipse([34, 70, 48, 84], fill=color)
        d.ellipse([64, 70, 78, 84], fill=color)
    elif name == "receipt":
        d.line([(24, 10), (24, 86), (34, 78), (44, 86), (54, 78), (64, 86), (72, 80), (72, 10), (24, 10)],
               fill=color, width=w - 1, joint="curve")
        for y in (28, 44, 60):
            d.line([(36, y), (60, y)], fill=color, width=6)
    elif name == "box":
        d.rectangle([16, 34, 80, 84], outline=color, width=w - 1)
        d.line([(16, 34), (28, 12), (68, 12), (80, 34)], fill=color, width=w - 1, joint="curve")
        d.line([(48, 34), (48, 52)], fill=color, width=w - 2)
    elif name == "return":
        d.line([(80, 22), (80, 62), (34, 62)], fill=color, width=w, joint="curve")
        d.polygon([(12, 62), (38, 40), (38, 84)], fill=color)
    elif name == "back":
        d.line([(60, 14), (24, 48), (60, 82)], fill=color, width=w + 2, joint="curve")
    elif name == "pin":
        d.ellipse([26, 8, 70, 52], outline=color, width=w)
        d.polygon([(30, 44), (66, 44), (48, 88)], fill=color)
        d.ellipse([40, 22, 56, 38], fill=color)
    elif name == "search":
        d.ellipse([12, 12, 60, 60], outline=color, width=w)
        d.line([(54, 54), (84, 84)], fill=color, width=w + 2)
    elif name == "trash":
        d.line([(18, 26), (78, 26)], fill=color, width=w)
        d.line([(36, 26), (36, 14), (60, 14), (60, 26)], fill=color, width=6)
        d.line([(26, 30), (30, 84), (66, 84), (70, 30)], fill=color, width=w - 1, joint="curve")
    elif name == "chev":
        d.line([(34, 16), (66, 48), (34, 80)], fill=color, width=w, joint="curve")
    elif name == "check":
        d.line([(16, 52), (40, 76), (82, 24)], fill=color, width=w + 2, joint="curve")
    return im


def icon(name, color="#0F294A", size=24):
    key = (name, color, size)
    if key not in _cache:
        im = _draw(name, color).resize((size * 2, size * 2), Image.LANCZOS)
        _cache[key] = ctk.CTkImage(im, size=(size, size))
    return _cache[key]

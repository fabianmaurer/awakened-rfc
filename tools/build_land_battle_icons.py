"""Build the land combat glyphs, crossed-swords map marker, and shield button.

Run with .venv-art/Scripts/python.exe.
"""
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw


FONTS = Path(__file__).resolve().parents[1] / "Awakened RFC/Assets/res/Fonts"
BATTLE_MARKER = FONTS.parents[1] / "Art/Interface/PlotPicker/BattleSwords.dds"
DEFENSIVE_DRILL_BUTTON = FONTS.parents[1] / "Art/Interface/Buttons/Promotions/DefensiveDrill.dds"


def gradient(icon, points, top, bottom):
    size = icon.width
    mask = Image.new("L", icon.size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    fill = Image.new("RGBA", icon.size)
    draw = ImageDraw.Draw(fill)
    for y in range(size):
        color = tuple((a * (size - 1 - y) + b * y) // (size - 1) for a, b in zip(top, bottom))
        draw.line((0, y, size - 1, y), fill=color)
    fill.putalpha(mask)
    icon.alpha_composite(fill)


def armour(size):
    canvas_size = size * 8
    icon = Image.new("RGBA", (canvas_size, canvas_size))
    draw = ImageDraw.Draw(icon)

    shape = [(50, 6), (61, 12), (74, 16), (89, 18), (88, 43), (86, 56),
             (82, 68), (75, 78), (64, 87), (50, 95), (36, 87), (25, 78),
             (18, 68), (14, 56), (12, 43), (11, 18), (26, 16), (39, 12)]

    def contour(scale):
        return [(round((50 + (x - 50) * scale) * canvas_size / 100),
                 round((50 + (y - 50) * scale) * canvas_size / 100)) for x, y in shape]

    draw.polygon(contour(1.05), fill="#1c2c3a")
    gradient(icon, contour(0.92), (246, 251, 245), (109, 152, 172))
    gradient(icon, contour(0.70), (111, 165, 184), (33, 66, 94))
    return icon.resize((size, size), Image.Resampling.LANCZOS)


def penetration(size):
    canvas_size = size * 8
    icon = Image.new("RGBA", (canvas_size, canvas_size))
    draw = ImageDraw.Draw(icon)

    def points(vertices):
        return [(round(x * canvas_size / 100), round(y * canvas_size / 100)) for x, y in vertices]

    # Keep the left shoulder and pointed base legible as the same shield.
    draw.polygon(points([(46, 6), (58, 12), (51, 26), (62, 32), (48, 46),
                         (55, 57), (42, 67), (54, 75), (42, 91), (29, 82),
                         (19, 70), (13, 56), (9, 41), (8, 18), (27, 15)]),
                 fill="#1c2c3a")
    gradient(icon, points([(46, 10), (53, 14), (46, 27), (55, 33), (43, 45),
                           (50, 56), (37, 67), (48, 75), (41, 85), (31, 79),
                           (22, 68), (16, 55), (12, 40), (12, 22), (28, 19)]),
             (246, 251, 245), (109, 152, 172))
    gradient(icon, points([(44, 18), (40, 28), (47, 34), (36, 45), (43, 54),
                           (30, 65), (41, 76), (39, 79), (27, 67), (21, 55),
                           (17, 41), (17, 27), (30, 24)]),
             (111, 165, 184), (33, 66, 94))

    # The broken shoulder and lower quarter fly off to the right.
    for shard, face in (
        ([(65, 11), (83, 17), (82, 32), (68, 29), (58, 23)],
         [(66, 15), (79, 20), (78, 27), (69, 26), (63, 22)]),
        ([(63, 61), (76, 54), (82, 68), (73, 78), (62, 74)],
         [(65, 64), (74, 59), (78, 67), (72, 74), (65, 71)]),
        ([(56, 79), (65, 84), (66, 96), (52, 93)],
         [(57, 84), (62, 87), (63, 93), (55, 91)]),
        ([(87, 59), (97, 64), (85, 70)],
         [(89, 63), (93, 64), (88, 66)]),
    ):
        draw.polygon(points(shard), fill="#20313f")
        gradient(icon, points(face), (227, 244, 240), (118, 166, 182))

    arrow = [(2, 66), (12, 55), (23, 56), (75, 33), (67, 26),
             (96, 25), (80, 48), (78, 41), (25, 65), (16, 75), (3, 74)]
    draw.polygon(points(arrow), fill="#37261c")
    gradient(icon, points([(7, 67), (14, 59), (24, 60), (82, 34), (76, 30),
                           (90, 29), (82, 41), (81, 37), (23, 63), (15, 71), (8, 71)]),
             (255, 242, 184), (224, 148, 67))
    return icon.resize((size, size), Image.Resampling.LANCZOS)


def outlined_glyph(size, outline, face, color):
    icon = Image.new("RGBA", (size * 8, size * 8))

    def points(vertices):
        return [(round(x * icon.width / 100), round(y * icon.height / 100)) for x, y in vertices]

    ImageDraw.Draw(icon).polygon(points(outline), fill="#1c2c3a")
    gradient(icon, points(face), (255, 245, 196), color)
    return icon.resize((size, size), Image.Resampling.LANCZOS)


def ranged_reach(size):
    return outlined_glyph(size,
                 [(3, 70), (56, 32), (45, 17), (96, 16), (79, 64), (68, 51), (16, 90)],
                 [(8, 71), (63, 32), (54, 22), (89, 21), (77, 55), (69, 45), (15, 83)],
                 (224, 148, 67))


def flanking_reach(size):
    return outlined_glyph(size,
                 [(5, 76), (7, 51), (24, 31), (46, 22), (64, 22), (64, 5), (97, 34),
                  (64, 64), (64, 47), (48, 47), (36, 53), (28, 63), (28, 94), (5, 94)],
                 [(10, 76), (12, 53), (27, 35), (47, 27), (70, 27), (70, 16), (89, 34),
                  (70, 52), (70, 42), (47, 42), (33, 49), (23, 62), (23, 89), (10, 89)],
                 (94, 171, 126))


def accuracy(size):
    icon = Image.new("RGBA", (size * 8, size * 8))
    draw = ImageDraw.Draw(icon)
    for radius, color in ((46, "#1c2c3a"), (39, "#f7e5cd"), (30, "#a74942"),
                          (20, "#f7e5cd"), (10, "#c45645")):
        draw.ellipse(tuple(round(value * icon.width / 100) for value in
                           (50 - radius, 50 - radius, 50 + radius, 50 + radius)), fill=color)
    return icon.resize((size, size), Image.Resampling.LANCZOS)


def cover(size):
    return outlined_glyph(size,
                 [(4, 27), (33, 27), (33, 44), (43, 44), (43, 27), (64, 27), (64, 44),
                  (74, 44), (74, 27), (96, 27), (96, 93), (4, 93)],
                 [(10, 33), (28, 33), (28, 50), (48, 50), (48, 33), (59, 33), (59, 50),
                  (79, 50), (79, 33), (90, 33), (90, 87), (10, 87)],
                 (103, 116, 130))


def build_battle_marker():
    icon = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(icon)
    for tilt, steel, edge in ((-43, "#8199ae", "#c6d4de"), (43, "#becbd2", "#f5f3e1")):
        angle = radians(tilt)
        c, s = cos(angle), sin(angle)

        def draw_part(vertices, color):
            points = [((50 + x * c - y * s) * 2.56, (51 + x * s + y * c) * 2.56)
                      for x, y in vertices]
            draw.polygon(points, fill=color)

        draw_part([(0, -52), (8, -39), (8, 17), (14, 17), (14, 24), (5, 25),
                   (5, 37), (8, 41), (5, 47), (-5, 47), (-8, 41), (-5, 37),
                   (-5, 25), (-14, 24), (-14, 17), (-8, 17), (-8, -39)], "#1e2530")
        draw_part([(0, -46), (5, -37), (5, 17), (-5, 17), (-5, -37)], steel)
        draw_part([(0, -46), (0, 17), (-5, 17), (-5, -37)], edge)
        draw_part([(-12, 19), (12, 19), (12, 22), (-12, 23)], "#e8bf71")
        draw_part([(-3, 24), (3, 24), (3, 38), (-3, 38)], "#965234")
        draw_part([(-5, 41), (-3, 38), (3, 38), (5, 41), (3, 44), (-3, 44)], "#d6a656")

    BATTLE_MARKER.parent.mkdir(parents=True, exist_ok=True)
    icon.resize((64, 64), Image.Resampling.LANCZOS).save(BATTLE_MARKER, pixel_format="DXT5")


def pack(name, row, height):
    path = FONTS / name
    atlas = Image.open(path).convert("RGBA")
    cells, start = [], 0
    for x in range(atlas.width):
        if atlas.getpixel((x, row))[:3] == (255, 0, 255):
            if x > start:
                cells.append((start, x))
            start = x + 1
    if len(cells) < 25:
        raise ValueError("Missing land combat cells: " + str(path))
    icons = (armour, penetration, ranged_reach, flanking_reach, accuracy, cover)
    if len(cells) == 25:
        last_left, last_right = cells[-1]
        width = last_right - last_left
        new_right = last_right + 4 * (width + 1)
        if new_right >= atlas.width:
            raise ValueError("No room for the new glyphs: " + str(path))
        for right in range(last_right + width + 1, new_right + 1, width + 1):
            cells.append((right - width, right))
    if len(cells) != 23 + len(icons):
        raise ValueError("Unexpected land combat glyph layout: " + str(path))
    for (left, right), make_icon in zip(cells[23:], icons):
        width = right - left
        # Match the height of inline digits and sit lower on their baseline.
        size = min(width, height) - 5
        cell = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        cell.paste(make_icon(size), ((width - size) // 2, height - size))
        atlas.paste(cell, (left, row))
    atlas.save(path)


if __name__ == "__main__":
    pack("GameFont.tga", 240, 20)
    pack("GameFont_75.tga", 192, 16)
    build_battle_marker()
    armour(64).save(DEFENSIVE_DRILL_BUTTON, pixel_format="DXT5")

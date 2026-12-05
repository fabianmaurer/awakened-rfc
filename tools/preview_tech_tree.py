"""Render a rough SVG of the Civ IV tech chooser without launching the game."""

import argparse
import ast
from pathlib import Path
import sys
from types import SimpleNamespace
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Awakened RFC" / "Assets"
CHOOSER = ASSETS / "Python" / "screens" / "CvTechChooser.py"
LAYOUT_METHODS = {
    "prepareLayout", "techPosition", "drawArrows", "drawPrereqRoute",
    "getNextWidgetName", "getXStart", "getXSpacing", "prereqArrowArt",
}


def load_techs():
    root = ET.parse(ASSETS / "XML" / "Technologies" / "CIV4TechInfos.xml")
    entries = root.findall(".//{*}TechInfo")
    ids = {node.findtext("{*}Type"): index for index, node in enumerate(entries)}
    techs = []
    for node in entries:
        key = node.findtext("{*}Type")
        label = node.findtext("{*}Description", key).removeprefix("TXT_KEY_").removeprefix("TECH_")
        x, y = (int(node.findtext("{*}" + field, "-1")) for field in ("iGridX", "iGridY"))
        prereqs = {
            group: [ids.get(child.text, -1) for child in node.findall("{*}" + group + "/{*}PrereqTech")]
            for group in ("OrPreReqs", "AndPreReqs")
        }
        techs.append(SimpleNamespace(
            label=label.replace("_", " ").title(), key=key, column=x,
            getType=lambda key=key: key, getGridX=lambda x=x: x, getGridY=lambda y=y: y,
            getButton=lambda key=key: key,
            getPrereqOrTechs=lambda index, values=prereqs["OrPreReqs"]: prereq_at(values, index),
            getPrereqAndTechs=lambda index, values=prereqs["AndPreReqs"]: prereq_at(values, index),
        ))
    return techs


def prereq_at(values, index):
    return values[index] if index < len(values) else -1


def chooser_layout(techs, height):
    sys.path.insert(0, str(ASSETS / "Python"))
    try:
        import TechTreeRouting
    finally:
        sys.path.pop(0)
    sprites = []

    def add_sprite(widget, panel, texture, x, y, w, h, *args):
        if panel.startswith("TechRecord"):
            tech = int(panel[len("TechRecord"):])
            card_x, card_y = chooser.techPosition(tech)
            x += card_x - 6
            y += card_y - 6
        sprites.append((texture, x, y, w, h))

    screen = SimpleNamespace(getYResolution=lambda: height, addDDSGFCAt=add_sprite)
    defines = ET.parse(ASSETS / "XML" / "GlobalDefines.xml")
    limits = {entry.findtext("{*}DefineName"): entry.findtext("{*}iDefineIntVal")
              for entry in defines.findall(".//{*}Define")}
    globals_ = dict(
        TechTreeRouting=TechTreeRouting,
        CyGInterfaceScreen=lambda *args: screen,
        CvScreenEnums=SimpleNamespace(TECH_CHOOSER=0),
        WidgetTypes=SimpleNamespace(WIDGET_GENERAL=0, WIDGET_HELP_TECH_PREPREQ=0),
        ArtFileMgr=SimpleNamespace(getInterfaceArtInfo=lambda name: SimpleNamespace(getPath=lambda: name)),
        gc=SimpleNamespace(
            getTechInfo=techs.__getitem__, getNumTechInfos=lambda: len(techs),
            getNUM_OR_TECH_PREREQS=lambda: int(limits["NUM_OR_TECH_PREREQS"]),
            getNUM_AND_TECH_PREREQS=lambda: int(limits["NUM_AND_TECH_PREREQS"]),
        ),
    )
    tree = ast.parse(CHOOSER.read_text(encoding="utf-8"), filename=str(CHOOSER))
    constants = [node for node in tree.body if isinstance(node, ast.Assign)
                 and isinstance(node.value, ast.Constant)]
    chooser_class = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                         and node.name == "CvTechChooser")
    chooser_class.body = [node for node in chooser_class.body
                          if isinstance(node, ast.FunctionDef) and node.name in LAYOUT_METHODS]
    module = ast.Module(body=constants + [chooser_class], type_ignores=[])
    exec(compile(module, str(CHOOSER), "exec"), globals_)
    chooser = globals_["CvTechChooser"]()
    chooser.masteryUnit = lambda i: i if techs[i].key.startswith("TECH_UNIT_MASTERY_") else -1
    chooser.visibleTech = lambda i: techs[i].getGridX() >= 0 and techs[i].getGridY() >= 0
    chooser.masteryTileSize = globals_["MASTERY_TILE_SIZE"]
    chooser.techIconSize = globals_["TEXTURE_SIZE"]
    chooser.aiCurrentState = [None] * len(techs)
    chooser.prepareLayout(screen)
    chooser.drawArrows()
    return chooser, sprites


def svg_element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {key.replace("_", "-"): str(value) for key, value in attrs.items()})


def draw_sprite(svg, sprite, labels):
    texture, x, y, width, height = sprite
    color = "#81776b"
    outline = None
    if texture.startswith("Art/Interface/Screens/TechTree/"):
        arrow = Path(texture)
        if arrow.parent.name == "Researched":
            color = "#f2eee3"
            outline = "#716c63"
        texture = arrow.stem
    cx, cy = x + width / 2, y + height / 2
    if texture == "ARROW_HEAD":
        # The stock head's outer columns are transparent.
        tip = x + 3 * width / 4
        edge = {"stroke": outline, "stroke_width": 0.6} if outline else {}
        svg_element(svg, "polygon", points=f"{x},{y} {tip},{cy} {x},{y + height}", fill=color, **edge)
    elif texture in labels:
        badge = svg_element(svg, "g")
        svg_element(badge, "title").text = "Required: " + labels[texture]
        svg_element(badge, "rect", x=x, y=y, width=width, height=height, rx=3, fill="#acc0d9")
        svg_element(badge, "text", x=cx, y=cy + 4, text_anchor="middle", font_size=11).text = "AND"
    else:
        # Connect the centers of the same sprite edges used by the game.
        points = {
            "ARROW_X": ((x, cy), (x + width, cy)),
            "ARROW_Y": ((cx, y), (cx, y + height)),
            "ARROW_XY": ((x, cy), (cx, cy), (cx, y)),
            "ARROW_XMY": ((cx, y + height), (cx, cy), (x + width, cy)),
            "ARROW_MXMY": ((x, cy), (cx, cy), (cx, y + height)),
            "ARROW_MXY": ((cx, y), (cx, cy), (x + width, cy)),
        }[texture]
        line = " ".join(f"{px},{py}" for px, py in points)
        if outline:
            svg_element(svg, "polyline", points=line, fill="none", stroke=outline, stroke_width=3)
        svg_element(svg, "polyline", points=line,
                    fill="none", stroke=color, stroke_width=2)


def render(techs, chooser, sprites, columns):
    width = chooser.getXStart()
    column_width = width + chooser.getXSpacing()
    first, last = columns
    left = (first - 1) * column_width
    canvas_width = (last - first + 1) * column_width
    visible = [(i, t) for i, t in enumerate(techs) if chooser.visibleTech(i)]
    canvas_height = max(chooser.techPosition(i)[1] +
                        (chooser.masteryTileSize if chooser.masteryUnit(i) != -1 else chooser.techPanelHeight)
                        for i, _ in visible) + 10
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(canvas_width),
                     height=str(canvas_height), viewBox=f"{left} 0 {canvas_width} {canvas_height}",
                     attrib={"font-family": "system-ui, sans-serif"})
    svg_element(svg, "rect", x=left, y=0, width=canvas_width, height=canvas_height, fill="#202c35")
    for i, tech in visible:
        if not first <= tech.column <= last:
            continue
        x, y = chooser.techPosition(i)
        if chooser.masteryUnit(i) != -1:
            size = chooser.masteryTileSize
            icon = svg_element(svg, "g")
            svg_element(icon, "title").text = tech.label
            svg_element(icon, "rect", x=x, y=y, width=size, height=size, rx=4, fill="#c6a774")
            svg_element(icon, "text", x=x + size / 2, y=y + size / 2 + 5,
                        text_anchor="middle", font_size=12).text = "M"
            continue
        card = svg_element(svg, "g")
        svg_element(card, "title").text = tech.label
        inset = chooser.techPanelArtInset
        svg_element(card, "rect", x=x - 6 + inset, y=y - 6 + inset,
                    width=width + 6 - 2 * inset, height=chooser.techPanelHeight - 2 * inset,
                    rx=5, fill="#2f3941", stroke="#75858d")
        svg_element(card, "rect", x=x + 6, y=y + 6, width=chooser.techIconSize,
                    height=chooser.techIconSize, rx=3, fill="#9aaec8")
        svg_element(card, "text", x=x + 33, y=y + 21, font_size=12, fill="#f2eee3").text = tech.label
    labels = {tech.key: tech.label for tech in techs}
    for sprite in sprites:
        _, x, _, width, _ = sprite
        if x <= left + canvas_width and x + width >= left:
            draw_sprite(svg, sprite, labels)
    return ET.ElementTree(svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height", type=int, default=768, help="game screen height to model (default: 768)")
    parser.add_argument("--columns", nargs=2, type=int, metavar=("FIRST", "LAST"), help="crop to a column range")
    parser.add_argument("-o", "--output", type=Path, default=ROOT / "dist" / "tech-tree-preview.svg")
    args = parser.parse_args()
    techs = load_techs()
    chooser, sprites = chooser_layout(techs, args.height)
    last_column = max(tech.column for i, tech in enumerate(techs) if chooser.visibleTech(i))
    first, last = args.columns or (1, last_column)
    if not 1 <= first <= last <= last_column:
        parser.error(f"column range must lie within 1–{last_column}")
    diagram = render(techs, chooser, sprites, (first, last))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    diagram.write(args.output, encoding="utf-8", xml_declaration=True)
    print(args.output.resolve())


if __name__ == "__main__":
    main()

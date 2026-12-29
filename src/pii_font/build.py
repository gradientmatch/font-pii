"""Subsets the base font, adds glyphs, compiles the rules and saves to build/."""
import contextlib
import shutil
from pathlib import Path

import brotli
from fontTools import subset
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, woff2
from fontTools.ttLib.tables import otBase

from pii_font import detail_rules, label_rules, late_rules, name_rules, names, rules

ROOT = Path(__file__).resolve().parents[2]
VENDOR = ROOT / "vendor" / "ibm-plex-mono"
WIDTH = 600
_OVERLAP = 40
FAMILY = "PII Mono"
VERSION = "0.0.1"

_RANGES = [(0x20, 0x7E), (0xA0, 0x17F), (0x2010, 0x2011), (0x2013, 0x2014),
           (0x2018, 0x201A), (0x201C, 0x201E), (0x2022, 0x2022), (0x2026, 0x2026),
           (0x20AC, 0x20AC), (0x2122, 0x2122)]
# These are drawn with the glyph of the second character, so the rules see them as it.
_ALIASES = {0x00A0: 0x0020, 0x2007: 0x0020, 0x2009: 0x0020, 0x202F: 0x0020,
            0x2011: 0x002D}

_LIGHT = (0xFF / 255, 0xE0 / 255, 0x8A / 255, 1.0)
_DARK = (0x6B / 255, 0x52 / 255, 0x00 / 255, 1.0)


# Ways to compress the WOFF2, (mode, block size bits). Which one comes out smallest changes with
# any small change to the font, by more than a thousand bytes; all of them decompress the same.
_COMPRESSIONS = [(brotli.MODE_FONT, 0), (brotli.MODE_FONT, 16), (brotli.MODE_GENERIC, 0),
                 (brotli.MODE_GENERIC, 16), (brotli.MODE_GENERIC, 17)]


class _Smallest:
    """Stands in for the brotli module while fontTools writes a WOFF2."""

    MODE_FONT = brotli.MODE_FONT

    @staticmethod
    def compress(data, mode=brotli.MODE_FONT):
        return min((brotli.compress(data, mode=m, lgblock=bits) for m, bits in _COMPRESSIONS),
                   key=len)


def _save_woff2(web: TTFont, path: Path) -> None:
    web.flavor = "woff2"
    usual, woff2.brotli = woff2.brotli, _Smallest
    try:
        web.save(path)
    finally:
        woff2.brotli = usual


def _subset_base() -> TTFont:
    font = TTFont(VENDOR / "IBMPlexMono-Regular.ttf", recalcTimestamp=False)
    options = subset.Options()
    options.layout_features = []
    options.hinting = False
    options.glyph_names = True
    options.notdef_outline = True
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.drop_tables += ["meta"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[
        u for low, high in _RANGES for u in range(low, high + 1) if u not in _ALIASES
    ])
    subsetter.subset(font)
    for tag in ("GSUB", "GPOS", "GDEF", "DSIG", "meta", "STAT", "kern"):
        if tag in font:
            del font[tag]
    for table in font["cmap"].tables:
        if table.isUnicode():
            for alias, target in _ALIASES.items():
                table.cmap[alias] = table.cmap[target]
    return font


def _rectangle(x0, y0, x1, y1):
    pen = TTGlyphPen(None)
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()
    return pen.glyph()


def _add_glyphs(font: TTFont, model: names.Model) -> list[str]:
    """Adds every glyph. Returns the ones the structured rules can meet."""
    glyf, hmtx = font["glyf"], font["hmtx"]
    order = list(font.getGlyphOrder())

    def add(glyph_name, glyph):
        order.append(glyph_name)
        glyf.glyphs[glyph_name] = glyph
        glyf.glyphOrder = order
        glyph.recalcBounds(glyf)
        hmtx[glyph_name] = (WIDTH, getattr(glyph, "xMin", 0))

    for glyph_name in [*rules.INTERMEDIATE, *detail_rules.new_glyphs(),
                       *label_rules.new_glyphs(), *late_rules.new_glyphs()]:
        add(glyph_name, TTGlyphPen(None).glyph())

    hhea, head = font["hhea"], font["head"]
    # Slightly wider than the cell: without the overlap, browsers draw a hairline
    # between neighbouring boxes.
    add("block", _rectangle(-_OVERLAP, min(hhea.descent, head.yMin), WIDTH + _OVERLAP,
                            max(hhea.ascent, head.yMax)))
    add("underbar", _rectangle(40, -170, WIDTH - 40, -110))
    cmap = font.getBestCmap()
    detected = [*rules.T_GLYPHS, *name_rules.detected_glyphs(cmap)]
    structured = [*order, *(f"{base}.T" for base in detected)]
    for base in detected:
        pen = TTGlyphPen({g: None for g in order})
        if base != "space":
            pen.addComponent(base, (1, 0, 0, 1, 0, 0))
        pen.addComponent("underbar", (1, 0, 0, 1, 0, 0))
        add(f"{base}.T", pen.glyph())
    for glyph_name in name_rules.new_glyphs(cmap, model):
        add(glyph_name, TTGlyphPen(None).glyph())
    late = [*detail_rules.late_glyphs(), *label_rules.LATE, *late_rules.new_glyphs()]
    order = [g for g in order if g not in set(late)] + late
    glyf.glyphOrder = order
    font.setGlyphOrder(order)
    # The base font has a few zero-width glyphs; every glyph here is one cell wide.
    for glyph_name in order:
        hmtx[glyph_name] = (WIDTH, hmtx[glyph_name][1])
    return structured


def _add_colour(font: TTFont) -> None:
    layers = {}
    for base in [*rules.T_GLYPHS, *name_rules.detected_glyphs(font.getBestCmap())]:
        layers[f"{base}.T"] = [("block", 0)]
        if base != "space":
            layers[f"{base}.T"].append((base, 0xFFFF))  # 0xFFFF: the text colour
    font["COLR"] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
    # 1: usable on a light background; 2: usable on a dark background.
    font["CPAL"] = buildCPAL([[_LIGHT], [_DARK]], paletteTypes=[1, 2])


def _rename(font: TTFont) -> None:
    table = font["name"]
    table.names = [n for n in table.names
                   if n.nameID not in (1, 2, 3, 4, 5, 6, 7, 16, 17) and n.nameID < 256]
    postscript = FAMILY.replace(" ", "") + "-Regular"
    for name_id, value in {
        1: FAMILY,
        2: "Regular",
        3: f"{VERSION};{postscript}",
        4: FAMILY,
        5: f"Version {VERSION}",
        6: postscript,
    }.items():
        table.setName(value, name_id, 3, 1, 0x409)


@contextlib.contextmanager
def _stubs_last():
    """While saving. fontTools writes each lookup of GSUB and then the eight byte stubs of its
    extension subtables, so the offset to a late lookup counts every stub before it. Here all
    the lookups come first and then all the stubs: the same tables in another order, with room
    for about a third more subtables."""
    original = otBase.OTTableWriter._gatherTables
    depth = [0]

    def gather(writer, tables, extTables, done):
        depth[0] += 1
        try:
            original(writer, tables, extTables, done)
        finally:
            depth[0] -= 1
        if not depth[0] and writer.tableTag == "GSUB":
            # `tables` is in reverse order here, so what is to come last goes to its front.
            # A stub is a writer that fontTools has flagged "Extension".
            tables.sort(key=lambda table: not hasattr(table, "Extension"))

    otBase.OTTableWriter._gatherTables = gather
    try:
        yield
    finally:
        otBase.OTTableWriter._gatherTables = original


def build(out_dir: Path = ROOT / "build", model_path: Path = names.MODEL_PATH) -> dict[str, Path]:
    """Builds the fonts. With model_path None the font finds no names."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model = (names.Model({"words": [], "endings": {}, "init": [0], "rules": []})
             if model_path is None else names.Model.load(model_path))
    font = _subset_base()
    structured = _add_glyphs(font, model)
    _add_colour(font)
    _rename(font)
    cmap = font.getBestCmap()
    alphabet = name_rules.Alphabet(cmap)
    # Everything a line can hold besides letters and digits.
    others = sorted({cmap[ord(c)] for c in names.IN_FONT
                     if c not in names.LETTERS and c not in names.DIGITS
                     and c != "\u00ad"} | {".notdef"})
    addOpenTypeFeaturesFromString(font, rules.features(structured, alphabet.letters, others))
    if model_path is not None:
        name_rules.add_name_rules(font, model)
    paths = {"ttf": out_dir / "PIIMono.ttf", "woff2": out_dir / "PIIMono.woff2",
             "licence": out_dir / "OFL.txt"}
    # HarfBuzz's repacker, used whenever uharfbuzz is installed, would pass _stubs_last by.
    font.cfg[otBase.USE_HARFBUZZ_REPACKER] = False
    with _stubs_last():
        font.save(paths["ttf"])
    web = TTFont(paths["ttf"], recalcTimestamp=False)
    web["post"].formatType = 3.0
    _save_woff2(web, paths["woff2"])
    shutil.copyfile(VENDOR / "LICENSE.txt", paths["licence"])
    return paths


def main() -> None:
    paths = build()
    lookups = TTFont(paths["ttf"])["GSUB"].table.LookupList.LookupCount
    for key in ("ttf", "woff2"):
        print(f"{paths[key]}: {paths[key].stat().st_size} bytes")
    print(f"GSUB lookups: {lookups}")


if __name__ == "__main__":
    main()

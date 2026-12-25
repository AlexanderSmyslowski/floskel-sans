#!/usr/bin/env python3
"""
Floskel Grotesk – OpenType Font Builder

Erzeugt aus einer freien SIL-OFL-Grundschrift (IBMPlexSans-Regular.ttf)
die Schriftart „Floskel Grotesk“, die typisch deutsche KI-Floskeln ganz ohne
JavaScript ueber OpenType-Regeln (GSUB calt + COLR/CPAL v0) rot wellenfoermig
unterstreicht.

Nutzung:
  uv run --with fonttools --with brotli python3 scripts/build.py
"""

import json
import math
import os
import urllib.request
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_JSON = os.path.join(ROOT, "corpus", "floskeln.json")
CACHE_DIR = os.path.join(ROOT, ".cache")
BASE_TTF = os.path.join(CACHE_DIR, "IBMPlexSans-Regular.ttf")
BASE_URL = "https://github.com/IBM/plex/raw/master/packages/plex-sans/fonts/complete/ttf/IBMPlexSans-Regular.ttf"

OUT_DIR = os.path.join(ROOT, "docs")
OUT_TTF = os.path.join(OUT_DIR, "FloskelGrotesk-Regular.ttf")
OUT_WOFF2 = os.path.join(OUT_DIR, "FloskelGrotesk-Regular.woff2")


def ensure_base_font():
    os.makedirs(CACHE_DIR, exist_ok=True)
    if not os.path.isfile(BASE_TTF):
        print(f"Lade Grundschrift ({BASE_URL})...")
        urllib.request.urlretrieve(BASE_URL, BASE_TTF)


def make_wave_glyph(width: int, y_mid: int = -275, amp: int = 24, thickness: int = 34, period: int = 260) -> Glyph:
    """Erzeugt eine lueckenlose TrueType-Wellenlinie ueber exakt die Breite `width`."""
    w = max(width, 160)
    x0 = -6
    x1 = w + 6
    span = x1 - x0
    steps = max(12, int(round(span / 28.0)))
    top_pts = []
    bot_pts = []
    half_t = thickness / 2.0
    for i in range(steps + 1):
        x = x0 + (span * i) / steps
        y = y_mid + amp * math.sin(2.0 * math.pi * x / period)
        top_pts.append((int(round(x)), int(round(y + half_t))))
        bot_pts.append((int(round(x)), int(round(y - half_t))))

    pen = TTGlyphPen(None)
    pen.moveTo(top_pts[0])
    for pt in top_pts[1:]:
        pen.lineTo(pt)
    for pt in reversed(bot_pts):
        pen.lineTo(pt)
    pen.closePath()
    return pen.glyph()


def make_composite(base_glyph: str, wave_glyph: str) -> Glyph:
    """Monochromer Fallback-Glyph: Originalzeichen + Welle als TrueType-Komposit."""
    g = Glyph()
    g.numberOfContours = -1
    c1 = GlyphComponent()
    c1.glyphName = base_glyph
    c1.x = 0
    c1.y = 0
    c1.flags = 0x0204  # USE_MY_METRICS | ROUND_XY_TO_GRID

    c2 = GlyphComponent()
    c2.glyphName = wave_glyph
    c2.x = 0
    c2.y = 0
    c2.flags = 0x0004  # ROUND_XY_TO_GRID

    g.components = [c1, c2]
    return g


def rename_font(font: TTFont):
    """Benennt die Schrift SIL-OFL-konform in 'Floskel Grotesk' um (ohne 'Plex')."""
    name_table = font["name"]
    new_names = {
        1: "Floskel Grotesk",
        2: "Regular",
        3: "FloskelGrotesk-Regular-1.0",
        4: "Floskel Grotesk Regular",
        5: "Version 1.000",
        6: "FloskelGrotesk-Regular",
        16: "Floskel Grotesk",
        17: "Regular",
    }
    for rec in name_table.names:
        if rec.nameID in new_names:
            rec.string = new_names[rec.nameID]
        elif rec.nameID == 0:
            orig = rec.toUnicode()
            if "Floskel Grotesk" not in orig:
                rec.string = f"Copyright 2026 CommCats / Alexander Smyslowski (Floskel Grotesk, derived under SIL OFL 1.1 from: {orig})"


def char_to_glyph(cmap: dict, ch: str) -> str | None:
    if len(ch) != 1:
        return None
    return cmap.get(ord(ch))


def first_char_token(cmap: dict, ch: str) -> str | None:
    lo = ch.lower()
    hi = ch.upper()
    g_lo = char_to_glyph(cmap, lo)
    g_hi = char_to_glyph(cmap, hi)
    if g_lo and g_hi and g_lo != g_hi:
        return f"[{g_lo} {g_hi}]"
    return g_lo or g_hi


def main():
    ensure_base_font()
    os.makedirs(OUT_DIR, exist_ok=True)

    with open(CORPUS_JSON, "r", encoding="utf-8") as f:
        corpus = json.load(f)

    font = TTFont(BASE_TTF)
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_order = list(font.getGlyphOrder())

    german_letters = list(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZäöüßÄÖÜẞ"
    )
    extra_chars = [" ", ",", "-", "\u2013"]

    needed_chars = set(german_letters) | set(extra_chars)
    for item in corpus["phrases"] + corpus["stems"]:
        for ch in item:
            needed_chars.add(ch)
            if len(ch.lower()) == 1:
                needed_chars.add(ch.lower())
            if len(ch.upper()) == 1:
                needed_chars.add(ch.upper())

    base_glyphs = []
    seen = set()
    for ch in sorted(needed_chars):
        g = char_to_glyph(cmap, ch)
        if g and g not in seen:
            seen.add(g)
            base_glyphs.append(g)

    wave_by_width = {}
    colr_layers = {}
    ul_glyphs = []

    for g in base_glyphs:
        adv, lsb = hmtx[g]
        if adv not in wave_by_width:
            wname = f"slopwave.w{adv}"
            glyf[wname] = make_wave_glyph(adv)
            hmtx[wname] = (adv, 0)
            glyph_order.append(wname)
            wave_by_width[adv] = wname

        wname = wave_by_width[adv]
        ul_name = f"{g}.ul"
        if g == char_to_glyph(cmap, " "):
            glyf[ul_name] = make_wave_glyph(adv)
            hmtx[ul_name] = (adv, 0)
            colr_layers[ul_name] = [(wname, 0)]
        else:
            glyf[ul_name] = make_composite(g, wname)
            hmtx[ul_name] = (adv, lsb)
            colr_layers[ul_name] = [(g, 0xFFFF), (wname, 0)]

        glyph_order.append(ul_name)
        ul_glyphs.append(ul_name)

    font.setGlyphOrder(glyph_order)

    os2 = font["OS/2"]
    hhea = font["hhea"]
    if os2.usWinDescent < 350:
        os2.usWinDescent = 350
    if os2.sTypoDescender > -350:
        os2.sTypoDescender = -350
    if hhea.descent > -350:
        hhea.descent = -350

    if "GDEF" in font and getattr(font["GDEF"].table, "GlyphClassDef", None):
        class_defs = font["GDEF"].table.GlyphClassDef.classDefs
        for wname in wave_by_width.values():
            class_defs[wname] = 1
        for ul in ul_glyphs:
            class_defs[ul] = 1

    font["CPAL"] = buildCPAL([[(220 / 255.0, 38 / 255.0, 38 / 255.0, 1.0)]])
    font["COLR"] = buildCOLR(colr_layers, version=0, glyphMap=font.getReverseGlyphMap())

    letter_glyphs = []
    for ch in german_letters:
        g = char_to_glyph(cmap, ch)
        if g and g not in letter_glyphs:
            letter_glyphs.append(g)
            letter_glyphs.append(f"{g}.ul")

    fea_lines = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        "languagesystem latn DEU;",
        "",
        f"@BASE = [{' '.join(base_glyphs)}];",
        f"@UL   = [{' '.join(ul_glyphs)}];",
        f"@LETTER = [{' '.join(letter_glyphs)}];",
        "",
        "lookup U {",
        "  sub @BASE by @UL;",
        "} U;",
        "",
    ]

    lookup_names = []

    def seq_for_text(text: str) -> list[str] | None:
        toks = []
        for idx, ch in enumerate(text):
            tok = first_char_token(cmap, ch) if idx == 0 else char_to_glyph(cmap, ch)
            if not tok:
                return None
            toks.append(tok)
        return toks

    phrases = sorted(set(corpus["phrases"]), key=len, reverse=True)
    for i, phrase in enumerate(phrases):
        toks = seq_for_text(phrase)
        if not toks:
            continue
        lname = f"P_{i:03d}"
        lookup_names.append(lname)
        first_tok = toks[0]
        rest = " ".join(toks[1:])
        marked = " ".join(f"{t}' lookup U" for t in toks)
        fea_lines.append(f"lookup {lname} useExtension {{")
        fea_lines.append(f"  ignore sub @LETTER {first_tok}' {rest};")
        fea_lines.append(f"  ignore sub {first_tok}' {rest} @LETTER;")
        fea_lines.append(f"  sub {marked};")
        fea_lines.append(f"}} {lname};")

    suffix_variants = [
        ["u", "n", "g", "e", "n"],
        ["u", "n", "g"],
        ["t", "e", "n"],
        ["e", "[m n r s]"],
        ["t", "e"],
        ["e"],
        ["[n s t]"],
        [],
    ]
    stems = sorted(set(corpus["stems"]), key=len, reverse=True)
    for i, stem in enumerate(stems):
        base_toks = seq_for_text(stem)
        if not base_toks:
            continue
        lname = f"S_{i:03d}"
        lookup_names.append(lname)
        fea_lines.append(f"lookup {lname} useExtension {{")
        fea_lines.append(f"  ignore sub @LETTER {base_toks[0]}' {' '.join(base_toks[1:])};")
        for suf in suffix_variants:
            suf_toks = []
            ok = True
            for s in suf:
                if s.startswith("["):
                    inner = [char_to_glyph(cmap, c) for c in s[1:-1].split()]
                    if any(x is None for x in inner):
                        ok = False
                        break
                    suf_toks.append(f"[{' '.join(inner)}]")
                else:
                    g = char_to_glyph(cmap, s)
                    if not g:
                        ok = False
                        break
                    suf_toks.append(g)
            if not ok:
                continue
            seq = base_toks + suf_toks
            first_t = seq[0]
            rest_t = " ".join(seq[1:])
            marked = " ".join(f"{t}' lookup U" for t in seq)
            fea_lines.append(f"  ignore sub {first_t}' {rest_t} @LETTER;")
            fea_lines.append(f"  sub {marked};")
        fea_lines.append(f"}} {lname};")

    fea_lines.append("")
    fea_lines.append("feature calt {")
    for ln in lookup_names:
        fea_lines.append(f"  lookup {ln};")
    fea_lines.append("} calt;")

    fea_str = "\n".join(fea_lines)
    addOpenTypeFeaturesFromString(font, fea_str, tables=("GSUB",))
    rename_font(font)

    font.save(OUT_TTF)
    font.flavor = "woff2"
    font.save(OUT_WOFF2)

    print(f"OK Floskel Grotesk gebaut ({len(phrases)} Phrasen, {len(stems)} Staemme)")
    print(f"  TTF   : {OUT_TTF} ({os.path.getsize(OUT_TTF) / 1024:.1f} KB)")
    print(f"  WOFF2 : {OUT_WOFF2} ({os.path.getsize(OUT_WOFF2) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

import importlib.util
import unittest
from unittest.mock import patch

from genesis import lab_style as style
from genesis.lab_style import COLORS, TYPE, contrast_ratio, wrap_lines


class StyleTests(unittest.TestCase):
    def test_exact_paint_tokens(self):
        names = ("paper sheet wash hover active alert ink muted blue down prey rust gold "
                 "edge rule water bay deep tide jade clay grain").split()
        hexes = ("F6F3E9 FFFCF4 E9E7DB E4ECF8 D5E2F6 FBE6DF 182D36 485C62 2547A0 "
                 "193374 006160 A2361D 80500D 687977 CFD2C8 E7F0EA DCECE5 CEE4DD "
                 "B3D1C8 83C4B0 EA9B70 EABB5B").split()
        self.assertEqual(COLORS, dict(zip(names, ("#" + h for h in hexes), strict=True)))

    def test_permitted_pairs_before_rounding(self):
        for ground in "paper sheet wash hover active alert water bay deep".split():
            for paint in "ink muted blue prey rust gold".split():
                self.assertGreaterEqual(contrast_ratio(paint, ground), 4.5)
            self.assertGreaterEqual(contrast_ratio("edge", ground), 3)
        for ground in ("blue", "ink", "down", "rust"):
            self.assertGreaterEqual(contrast_ratio("sheet", ground), 4.5)
        for mark, fill in (("prey", "jade"), ("rust", "clay"), ("gold", "grain")):
            for ground in (fill, "water", "bay", "deep", "tide"):
                self.assertGreaterEqual(contrast_ratio(mark, ground), 3)
        self.assertEqual(round(contrast_ratio("rust", "deep"), 2), 5.12)
        self.assertLess(contrast_ratio("edge", "sheet"), 4.5)

    def test_type_scale(self):
        for name, size, height in (
            ("display", 68, 74), ("count", 56, 64), ("page", 36, 44),
            ("mark", 26, 32), ("section", 23, 30), ("lead", 18, 28),
            ("body", 16, 24), ("small", 15, 22), ("hint", 14, 20),
            ("readout", 26, 32), ("clock", 20, 26), ("input", 18, 24),
            ("legend", 18, 24), ("data", 16, 22), ("axis", 14, 20),
        ):
            self.assertEqual((TYPE[name].size, TYPE[name].height), (size, height))
        self.assertEqual(TYPE["mark"].tracking, 1.5)
        self.assertEqual(TYPE["kicker"].tracking, 1)
        self.assertTrue(TYPE["display_italic"].italic)
        self.assertEqual(TYPE["body_bold"].weight, 700)
        self.assertEqual(style.control_baseline((0, 16, 80, 40)), 41.5)
        self.assertGreaterEqual(min(s.size for s in TYPE.values()), 14)

    def test_geometry_motion_and_type_families(self):
        self.assertEqual(style.SPACE, (2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 56, 64))
        self.assertEqual(style.RADII, dict(field=0, bar=0, tag=4, input=5, button=6,
                                          dialog=8, focus=8, switch=14))
        self.assertEqual(style.MOTION, dict(instant=0, short=90, enter=160, exit=120, ripple=240))
        self.assertEqual(style.focus_rect((24,84,112,40)), (19,79,122,50))
        self.assertEqual(style.focus_rect((232,0,112,72), inset=True), (235,3,106,66))
        families = (
            ("display count page mark section", ("Georgia", "Times New Roman", "Liberation Serif", "serif")),
            ("lead body small hint", ("Segoe UI", "Arial", "Liberation Sans", "sans-serif")),
            ("readout clock input legend data axis kicker column",
             ("Consolas", "Courier New", "Liberation Mono", "monospace")),
        )
        for names, expected in families:
            for name in names.split():
                self.assertEqual(TYPE[name].families, expected, name)

    def test_wrap_breaks_words_before_code_points(self):
        self.assertEqual(wrap_lines("A bb ccc\n\n长字符串AB\n", 4, measure=len),
                         ["A bb", "ccc", "", "长字符串", "AB", ""])
        self.assertEqual(wrap_lines("ABC", 0, measure=len), ["A", "B", "C"])

    def test_whole_line_before_glyph_fallback(self):
        class Face:
            def __init__(self, chars):
                self.chars = chars

            def get_metrics(self, text):
                return [1 if c in self.chars else None for c in text]

        first, second = Face("ab"), Face("ab→")
        fonts = {"Segoe UI": first, "Arial": second, "Yu Gothic UI": Face("木")}
        with patch.object(style, "_face", side_effect=lambda name, *_: fonts.get(name)):
            self.assertIs(style.resolve_face(TYPE["body"], "ab→"), second)
            runs = style._runs(TYPE["body"], "a木×→…", 1)
            self.assertEqual("".join(text for _, text in runs), "a木x→...")
            self.assertIs(runs[1][0], fonts["Yu Gothic UI"])
            self.assertTrue(style.fallback_type())


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame not installed")
class FontTests(unittest.TestCase):
    def test_freetype_label_and_cache(self):
        import pygame

        self.addCleanup(style.clear_type_cache)
        target = pygame.Surface((640, 160), pygame.SRCALPHA)
        for name in ("body", "body_bold", "mark", "kicker", "display_italic"):
            face = style.resolve_face(TYPE[name], "GENESIS")
            self.assertTrue(face.antialiased and face.kerning and face.origin)
            self.assertEqual(face.resolution, 72)
            label, baseline = style.label_surface("GENESIS", TYPE[name], scale=1.25)
            self.assertIs(label, style.label_surface("GENESIS", TYPE[name], scale=1.25)[0])
            self.assertGreater(baseline, 0)
            self.assertGreater(label.get_bounding_rect().width, 0)
        before = style.small_surface.cache_info()
        style.draw_text(target, "× − → · — …", (24, 80), cache=False)
        self.assertGreater(target.get_bounding_rect().width, 0)
        self.assertEqual(style.small_surface.cache_info(), before)

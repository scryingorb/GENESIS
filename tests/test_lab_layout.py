import unittest
from unittest.mock import Mock, call

from genesis.lab_layout import Layout, Rect, TABS, WindowFrame, initial_window
from genesis.lab_navigation import Navigation, draw_ground
from genesis.lab_style import COLORS


class LayoutTests(unittest.TestCase):
    def test_base_frame(self):
        self.assertEqual(initial_window((0, 0, 1920, 1080)), (240, 60, 1440, 960))
        frame = Layout.measure((1440, 960))
        self.assertEqual(frame.viewport, (24, 136, 1000, 680))
        self.assertEqual(frame.world_rect(frame.fit_camera()), frame.viewport)
        self.assertEqual(frame.history, (24, 816, 1000, 144))
        self.assertEqual(frame.plot, (272, 840, 740, 80))
        self.assertEqual(frame.transport.zoom_out, (788, 84, 40, 40))
        self.assertEqual(frame.transport.zoom_center, (866, 104))
        self.assertEqual(frame.transport.fit.right, 1024)
        sheet = frame.sheet("Overview")
        self.assertEqual(sheet.bounds, (1048, 72, 392, 888))
        self.assertEqual(sheet.origin, (1072, 72))
        self.assertEqual(sheet.actions, (1072, 896, 344, 40))
        self.assertFalse(sheet.body.overflow)
        self.assertFalse(frame.sheet("Inspect", lineage=True).body.overflow)
        self.assertTrue(frame.sheet("Inspect", lineage=True, content_end=872).body.overflow)
        settings = frame.sheet("Settings", content_end=844)
        self.assertIsNone(settings.actions)
        self.assertEqual(settings.body.content, 764)

    def test_windowed_size_survives_fullscreen_resize_events(self):
        window = WindowFrame(initial_window((0, 0, 1920, 1080)), 0)
        manual = window.resized((2000, 0, 1120, 720), 1)
        fullscreen = manual.toggle().resized((0, 0, 3440, 1440), 0)
        self.assertEqual(fullscreen.toggle(), manual)

    def test_ground_clip_letterbox_and_camera_share_device_coordinates(self):
        # A recording fill target exercises the real ground pass without SDL.
        for drawable, dpi, scale, expected in (
            ((1440,960), 96, 100, (24,136,1000,680)),
            ((1040,680), 96, 100, (53,168,542,368)),
            ((1040,960), 96, 100, (24,288,600,408)),
            ((1366,768), 96, 100, (152,168,670,456)),
            ((1920,1080), 96, 100, (176,136,1176,800)),
            ((3440,1440), 96, 100, (671,136,1706,1160)),
            ((1300,850), 120, 100, (67,210,676,460)),
            ((1560,1020), 96, 150, (80,252,812,552)),
            ((750,500), 96, 125, (206,210,338,230)),
        ):
            with self.subTest(drawable=drawable, dpi=dpi, scale=scale):
                layout = Layout.measure(drawable, dpi=dpi, ui_scale=scale)
                camera = layout.fit_camera()
                target = Mock()
                self.assertEqual(draw_ground(target, layout, camera), expected)
                self.assertEqual(target.fill.call_args_list, [
                    call(COLORS["paper"]),
                    call(COLORS["wash"], layout.device_rect(layout.viewport)),
                    call(COLORS["water"], expected),
                ])
                world = layout.world_rect(camera)
                self.assertAlmostEqual(world.x*2+world.w, layout.viewport.x*2+layout.viewport.w)
                self.assertAlmostEqual(world.y*2+world.h, layout.viewport.y*2+layout.viewport.h)
                self.assertTrue(world.contains((world.x, world.y)))
                self.assertFalse(world.contains((world.right, world.y)))
                self.assertFalse(world.contains((world.x, world.bottom)))
                for point in ((0,0), (500,340), (1000,680)):
                    projected = camera.world_to_screen(*point)
                    logical = layout.logical(layout.device(projected))
                    for got, want in zip(camera.screen_to_world(*logical), point):
                        self.assertAlmostEqual(got, want, delta=.501/(camera.scale*layout.scale))

    def test_compact_fit_and_scrolling(self):
        frame = Layout.measure((1040, 680))
        self.assertEqual(frame.viewport, (24, 168, 600, 368))
        self.assertIsNone(frame.transport.divider)
        ticks = "Tick 123456789"
        short, hint = frame.transport.tick_label(ticks, lambda s: len(s) * 32)
        self.assertEqual((short, hint), ("Tick 12345…", ticks))
        camera = frame.fit_camera()
        world = frame.world_rect(camera)
        self.assertAlmostEqual(world.x, 53.41, places=2)
        self.assertAlmostEqual(world.right, 594.59, places=2)
        self.assertAlmostEqual(camera.scale, 368 / 680)
        self.assertFalse(world.contains((40, 200)))
        self.assertFalse(world.contains((world.right, 200)))
        self.assertTrue(world.contains((world.x, 200)))
        sheet = frame.sheet("Recipe", content_end=844)
        self.assertEqual(sheet.origin, (672, 72))
        self.assertEqual(sheet.actions.y, 616)
        self.assertEqual(sheet.footer_rule, 600.5)
        body = sheet.body
        self.assertEqual(body.clip.h, 424)
        self.assertEqual(body.thumb, (1027, 176, 6, 243))
        self.assertEqual(body.track, (1028, 176, 4, 424))
        self.assertEqual(body.hit_strip.w, 24)
        self.assertEqual(body.wheel(-1).offset, 48)
        self.assertEqual(body.page(1).offset, 316)
        self.assertEqual(body.drag(600).thumb.bottom, 600)
        self.assertEqual(body.drag(0).offset, 0)
        self.assertEqual(body.click_track(575).offset, 316)
        self.assertIsNone(body.visible((0, 401, 100, 40)))
        self.assertTrue(body.hit((0, 400, 100, 40), (674, 599)))
        self.assertFalse(body.hit((0, 400, 100, 40), (674, 600)))
        self.assertEqual(body.reveal(560, 40).offset, 184)

    def test_reflow_and_scale_floor(self):
        for kw in ({"tick_width": 132}, {"clock_width": 108}):
            self.assertEqual(Layout.measure((1440, 960), **kw).viewport.y, 168)
        for width in (1366, 1920, 3440):
            layout = Layout.measure((width, 768))
            self.assertEqual(layout.viewport.w, width - 440)
            self.assertEqual(layout.transport.two_rows, width < 1424)
        scaled = Layout.measure((2701, 1801), dpi=144, ui_scale=125)
        self.assertEqual((scaled.width, scaled.height), (1440, 960))
        self.assertEqual(scaled.device((1440, 960)), (2700, 1800))
        self.assertEqual(scaled.logical((2700, 1800)), (1440, 960))
        scaled = Layout.measure((750, 500), ui_scale=150)
        self.assertEqual(scaled.allowed_scales, (100, 125))
        self.assertEqual(scaled.ui_scale, 125)
        frame = Layout.measure((500, 300), ui_scale=150)
        self.assertEqual((frame.width, frame.height, frame.ui_scale), (600, 400, 100))
        self.assertEqual(frame.history.h, 48)
        self.assertEqual(frame.history_button.right, 576)
        self.assertEqual(frame.transport.play.w, 40)
        self.assertEqual(frame.transport.step.x, 72)
        self.assertEqual(frame.transport.speed.x, 128)
        shifted = frame.reveal(Rect(560, 360, 40, 40))
        self.assertEqual(shifted.logical((0, 0)), (100, 100))
        self.assertEqual(shifted.device((600, 400)), (500, 300))

    def test_mast_breakpoints_and_commands(self):
        self.assertEqual(TABS, ("Overview", "Inspect", "Recipe", "Diagnostics",
                                "Terrain", "Research", "Settings"))
        full = Layout.measure((1440, 960))
        self.assertEqual(tuple(full.mast), (*TABS, "Guide", "Export evidence"))
        self.assertEqual(full.mast["Guide"], (1116, 16, 104, 40))
        self.assertEqual(full.mast["Export evidence"], (1232, 16, 184, 40))
        self.assertEqual(full.mast["Overview"], (232, 0, 112, 72))
        self.assertEqual(Layout.measure((1300, 560)).mast["Guide"].w, 104)
        compact = Layout.measure((1040, 680))
        self.assertEqual(compact.mast["Overview"].x, 84)
        self.assertEqual(compact.mast["Guide"], (928, 16, 40, 40))
        self.assertEqual(compact.mast["Export evidence"], (976, 16, 40, 40))
        nav = Navigation()
        nav.offsets["Recipe"] = 42
        for i, name in enumerate(TABS, 1):
            self.assertEqual(nav.key(f"Alt+{i}", full), name)
            self.assertEqual(nav.stops(full), (name, "Guide", "Export evidence"))
        self.assertEqual(nav.key("Home", full), "Overview")
        self.assertEqual(nav.key("Right", full), "Inspect")
        self.assertEqual(nav.key("F1", full), "Guide")
        self.assertEqual(nav.key("Ctrl+E", full), "Export evidence")
        self.assertEqual(nav.active, "Inspect")
        self.assertEqual(nav.offsets["Recipe"], 42)
        self.assertEqual(nav.hit(full, (1116, 16)), "Guide")
        self.assertIsNone(nav.hit(full, (1220, 16)))
        nav.offsets["Inspect"] = 12
        nav.new_subject()
        self.assertEqual(nav.sheet(compact, lineage=True).body.offset, 0)
        nav.select("Recipe", compact)
        self.assertEqual(nav.sheet(compact).body.offset, 42)

    def test_narrow_sheet_never_refits_field(self):
        for size in ((1039, 680), (1440, 559), (600, 400)):
            layout = Layout.measure(size)
            nav = Navigation()
            viewport = layout.viewport
            self.assertEqual(viewport.w, size[0] - 48)
            self.assertEqual(layout.mast["Section"], (80, 16, 176, 40))
            nav.activate("Section", layout)
            self.assertEqual(tuple(nav.menu(layout)), TABS)
            self.assertEqual(nav.hit(layout, (80, 56)), "Overview")
            self.assertIsNone(nav.hit(layout, (layout.width - 100, 20)))
            nav.key("End", layout)
            self.assertEqual(nav.active, "Overview")
            nav.key("Enter", layout)
            self.assertEqual(nav.active, "Settings")
            self.assertTrue(nav.sheet_visible(layout))
            self.assertEqual(nav.key("Escape", layout), "Field")
            self.assertFalse(nav.sheet_visible(layout))
            self.assertEqual(layout.viewport, viewport)

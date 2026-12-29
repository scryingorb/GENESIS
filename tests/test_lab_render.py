import importlib.util
from math import dist, hypot, pi, radians, tau
import random
import unittest
from unittest.mock import call, patch

from genesis import lab_art as art, lab_field as field
from genesis.lab_layout import Layout
from genesis.lab_masters import Circle, MASTERS, Path
from genesis.lab_style import COLORS, small_surface
from genesis.neural import World


class Buffer:
    """Pitch accounting for surface_cache, without allocating the pixels."""
    def __init__(self, pitch=128, height=32):
        self.pitch, self.height = pitch, height

    def get_pitch(self):
        return self.pitch

    def get_height(self):
        return self.height


class MasterTests(unittest.TestCase):
    def test_paint_tokens_and_geometry(self):
        self.assertEqual(len(MASTERS["engraving"]), 237)
        self.assertEqual(len(MASTERS["genesis-mark"]), 9)
        self.assertEqual(MASTERS["genesis-mark"][-1], Circle((0, 0), 3.5, "rust"))
        self.assertEqual(MASTERS["grain-a"][0], Circle((0, 0), 2.3, "grain", "gold", 1))
        self.assertEqual(MASTERS["grain-b"][0].segments, ((0, -3.6), (3.2, 0), (0, 3.6), (-3.2, 0)))
        self.assertEqual(MASTERS["grain-c"][1], Circle((0, 0), 1.4, "gold"))
        self.assertEqual(MASTERS["hunter"][0].segments[2], (-3, 0))
        self.assertEqual(MASTERS["rock"][0].radius, 24)
        self.assertEqual(MASTERS["rock"][1], Circle((0, 0), 20.5, 'wash', 'edge', .8))
        self.assertEqual(len(MASTERS["rock"][2:]), 13)
        for hatch in MASTERS["rock"][2:]:
            self.assertTrue(all(abs(hypot(*point) - 20) < .01 for point in hatch.segments))
        for name, shapes in MASTERS.items():
            for shape in shapes:
                self.assertTrue(shape.fill or shape.stroke, name)
                if shape.fill:
                    self.assertIn(shape.fill, COLORS)
                if shape.stroke:
                    self.assertIn(shape.stroke, COLORS)
                    self.assertGreater(shape.width, 0)
                if isinstance(shape, Path):
                    self.assertEqual(len(shape.segments[0]), 2)
                    self.assertTrue(all(len(segment) in (2, 4, 6) for segment in shape.segments))
        for name in (*art.PADDLERS, *art.GRAINS, "hunter"):
            mono = art.project(MASTERS[name], 4, monochrome=True)
            tokens = {t for obj in mono for t in (obj.fill, obj.stroke) if t}
            self.assertEqual(tokens, {"ink", "sheet"})

    def test_poses_only_change_paddles(self):
        self.assertEqual([art.pose_for(n) for n in (0, 1, 2, 240, 196, 125)],
                         ["glide", "reach", "sweep", "glide", "reach", "sweep"])
        masters = [MASTERS[name] for name in art.PADDLERS]
        self.assertEqual(len({m[:6] for m in masters}), 3)
        self.assertEqual(len({m[6:] for m in masters}), 1)
        for pose in masters:
            self.assertEqual(pose[7].width, 1.6)
            self.assertEqual(pose[7].fill, "jade")
            self.assertEqual(pose[7].stroke, "prey")
            self.assertEqual(pose[12], Circle((-0.4, 0), 1.3, "prey"))
            for i in (0, 2, 4):
                for top, bottom in zip(pose[i].segments, pose[i + 1].segments, strict=True):
                    self.assertEqual(top[::2], bottom[::2])
                    self.assertEqual(top[1::2], tuple(-v for v in bottom[1::2]))

    def test_diamond_miters_extend_past_half_stroke(self):
        diamond = next(art.project(MASTERS["grain-b"], 4))
        outer, inner = art._diamond_layers(diamond)
        self.assertGreater(art._extent(outer), art._extent(diamond))
        self.assertEqual((outer.fill, inner.fill), ("gold", "grain"))
        for layer in (outer, inner):
            a, b = layer.segments[:2]
            midpoint = (6.4, -7.2)
            self.assertAlmostEqual(_distance(midpoint, a, b), diamond.width / 2)

    def test_key_selection_preserves_both_rng_states_and_world(self):
        world = World()
        before = world.digest(), world.rng.getstate(), random.getstate()
        for cell in reversed(world.cells.values()):
            radius = field.display_radius(cell.predator, cell.genome.size, 1.728)
            key = field.cell_key(cell.predator, cell.id, radius, cell.heading, 1.25)
            self.assertEqual(key[1], 0 if cell.predator else cell.id % 3)
            self.assertEqual(art.pose_for(cell.id), art.pose_for(cell.id + 3))
        self.assertEqual((world.digest(), world.rng.getstate(), random.getstate()), before)

    def test_radius_and_heading_quantization(self):
        self.assertEqual(field.display_radius(False, 1, 0.5), 5)
        self.assertEqual(field.display_radius(True, 2, 1), 7)
        self.assertEqual(field.display_radius(True, 6, 2), 15)
        self.assertEqual(field.cell_key(False, 125, 19, radians(-37.5), 1), (False, 2, 19, 43, 1))
        self.assertEqual(field.cell_key(True, 125, 23, radians(359), 1.25), (True, 0, 24, 0, 1.25))
        self.assertEqual(field.cell_key(True, 1, 300, pi, 1)[2], 90)
        for i in range(48):
            self.assertEqual(field.heading_index((i + 0.49) * tau / 48), i)
            self.assertEqual(field.heading_index((i - 0.49) * tau / 48), i)

    def test_midpoint_subdivision_in_device_coordinates(self):
        line = [(0, 0), (2, .25), (4, 0)]
        self.assertEqual(art.flatten_curve(line), [(0, 0), (4, 0)])
        # Collinear overshoot and a closed chord require actual segment distance.
        for points in ([(0, 0), (-2, 0), (4, 0)], [(0, 0), (4, 1), (0, 0)]):
            self.assertGreater(len(art.flatten_curve(points)), 2)
        curve = Path(((0, 0), (2, .25, 4, 0)), None, "ink", 1)
        large = next(art.project((curve,), 8, 90)).segments
        self.assertGreater(len(large), 2)
        self.assertAlmostEqual(large[-1][1], 32)
        cubic = [(0, 0), (0, 100), (100, 100), (100, 0)]
        segments = art.flatten_curve(cubic)
        self.assertIn((50, 75), segments)
        for i in range(101):
            t = i / 100
            point = (100 * t * t * (3 - 2 * t), 300 * t * (1 - t))
            nearest = min(_distance(point, a, b) for a, b in zip(segments, segments[1:]))
            self.assertLessEqual(nearest, .25)

    def test_three_map_radii_across_all_headings(self):
        for radius in (5, 7, 10):
            for direction in range(48):
                silhouettes = set()
                for name in art.PADDLERS:
                    shapes = tuple(art.project(MASTERS[name], radius / 5, direction * 7.5))
                    silhouettes.add(shapes[:4])
                    self.assertEqual(shapes[7].width, 1.6 * (radius / 5))
                    self.assertAlmostEqual(hypot(*shapes[12].center), .4 * radius / 5)
                self.assertEqual(len(silhouettes), 3)

    def test_cache_budgets_and_keys_without_display(self):
        self.addCleanup(field.invalidate)
        field.invalidate()

        with patch.object(field, "rasterize", side_effect=lambda *args: Buffer()):
            cached = field.cell_surface(False, 1, 5)
            self.assertIs(cached, field.cell_surface(False, 4, 5, tau))
            self.assertIsNot(cached, field.cell_surface(False, 2, 5))
            self.assertIsNot(cached, field.cell_surface(False, 1, 5, device_scale=1.25))
            self.assertIs(field.cell_surface(True, 1, 7), field.cell_surface(True, 2, 7))
            self.assertIs(field.food_surface(1, 0.5), field.food_surface(1, 0.8))
            self.assertIs(field.rock_surface(24), field.rock_surface(12, 2))
            self.assertEqual(field.terrain_pool.cache_info().bytes, 2 * 128 * 32)
        for pool, count, mib in ((field.cell_pool, 1024, 16), (field.terrain_pool, 128, 4),
                                 (art.plate_surface, 8, 8), (small_surface, 1536, 8)):
            info = pool.cache_info()
            self.assertEqual((info.maxsize, info.maxbytes), (count, mib * 1024 * 1024))
        field.invalidate()
        for pool in (field.cell_pool, field.terrain_pool, art.plate_surface, small_surface):
            self.assertEqual(pool.cache_info().bytes, 0)

    def test_public_artwork_uses_shared_masters_and_separate_cache_keys(self):
        field.invalidate()
        self.addCleanup(field.invalidate)
        with patch.object(art, "rasterize", side_effect=lambda *args: Buffer()) as draw:
            brand = art.mark(1.25)
            self.assertIs(brand, art.mark(device_scale=1.25))
            prey = art.engraving(2, -26, device_scale=1.5)
            self.assertIs(prey, art.engraving(2, -26, device_scale=1.5))
            hunter = art.predator_detail(2, -26, device_scale=1.5)
            self.assertIsNot(prey, hunter)
            self.assertIs(hunter, art.predator_detail(2, -26, device_scale=1.5))
            glyph = art.glyph("paddler-reach", 2, 45, device_scale=1.25)
            self.assertIs(glyph, art.glyph("paddler-reach", 2, 45, device_scale=1.25))
            mono = art.glyph("paddler-reach", 2, 45, device_scale=1.25, monochrome=True)
            self.assertIsNot(glyph, mono)
            self.assertEqual(draw.call_args_list, [
                call(MASTERS["genesis-mark"], 1.25),
                call(MASTERS["engraving"], 3, -26),
                call(MASTERS["predator-detail"], 3, -26),
                call(MASTERS["paddler-reach"], 2.5, 45, False),
                call(MASTERS["paddler-reach"], 2.5, 45, True),
            ])
            field.invalidate()
            self.assertIsNot(brand, art.mark(1.25))
            self.assertIsNot(prey, art.engraving(2, -26, device_scale=1.5))

    def test_map_sprites_use_key_masters_with_clockwise_degree_rotation(self):
        field.invalidate()
        self.addCleanup(field.invalidate)
        with patch.object(field, "rasterize", side_effect=lambda *args: Buffer()) as draw:
            for i, name in enumerate(("paddler", "paddler-reach", "paddler-sweep")):
                sprite = field.cell_surface(False, i, 10, -pi/2, device_scale=1.25)
                draw.assert_called_with(MASTERS[name], 2.5, 270)
                self.assertIs(field.cell_surface(False, i+3, 10, 3*pi/2, device_scale=1.25), sprite)
            field.cell_surface(True, 2, 14, pi/4, device_scale=1.5)
            draw.assert_called_with(MASTERS["hunter"], 3, 45)
            for kind, name in enumerate(("grain-a", "grain-b", "grain-c")):
                field.food_surface(kind, .5, device_scale=1.25)
                draw.assert_called_with(MASTERS[name], 1)
            field.rock_surface(36, 2, device_scale=1.25)
            draw.assert_called_with(MASTERS["rock"], 3.75)
            self.assertEqual(draw.call_count, 8)

    def test_plate_cache_evicts_least_recent_by_bytes_and_bypasses_oversize(self):
        field.invalidate()
        self.addCleanup(field.invalidate)
        def rasterize(shapes, scale, angle):
            # Three normal entries would exceed 8 MiB before reaching the count limit.
            return Buffer(4096, 768 if scale == 1 else 2049)

        with patch.object(art, "rasterize", rasterize):
            first = art.engraving()
            second = art.predator_detail()
            self.assertIs(first, art.engraving())
            art.engraving(angle=90)
            info = art.plate_surface.cache_info()
            self.assertEqual((info.currsize, info.bytes), (2, 6*1024**2))
            self.assertIsNot(art.engraving(2), art.engraving(2))
            self.assertEqual(art.plate_surface.cache_info().bytes, info.bytes)
            self.assertIs(first, art.engraving())
            self.assertIsNot(second, art.predator_detail())


def _distance(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy)
    t = min(1, max(0, t))
    return dist(point, (a[0] + t * dx, a[1] + t * dy))


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame not installed")
class RasterTests(unittest.TestCase):
    def tearDown(self):
        field.invalidate()

    def test_real_surfaces_and_cache_pixels(self):
        import pygame

        for sprite in (art.mark(), art.engraving(4.3, -22.5), field.rock_surface(24),
                       *(field.food_surface(i) for i in range(3)),
                       *(art.glyph(name, 4, monochrome=True) for name in (*art.PADDLERS, "hunter"))):
            bounds = sprite.get_bounding_rect()
            self.assertGreater(bounds.w, 0)
            self.assertTrue(sprite.get_rect().inflate(-2, -2).contains(bounds))
        for predator in (False, True):
            for angle in (0, 37.5, -105):
                key = field.cell_key(predator, 1, 10, radians(angle), 1)
                cached = field.cell_pool(*key)
                raw = field.cell_pool.__wrapped__(*key)
                self.assertEqual(pygame.image.tobytes(raw, "RGBA"), pygame.image.tobytes(cached, "RGBA"))
        for r in (5, 7, 10):
            for h in range(48):
                images = {pygame.image.tobytes(field.cell_surface(False, i, r, h * tau / 48), "RGBA")
                          for i in range(3)}
                self.assertEqual(len(images), 3)

    def test_ground_letterbox_and_mast(self):
        import pygame
        from genesis.lab_navigation import Navigation, draw_ground, draw_mast

        for size in ((1440, 960), (1040, 680), (600, 400)):
            target = pygame.Surface(size)
            frame = Layout.measure(size)
            clip = draw_ground(target, frame, frame.fit_camera())
            self.assertEqual(target.get_at(pygame.Rect(clip).center), pygame.Color(COLORS["water"]))
            if size[0] < 1440:
                self.assertEqual(target.get_at((24, 170)), pygame.Color(COLORS["wash"]))
            icons = []
            draw_mast(target, frame, Navigation(), lambda _, name, *args: icons.append(name))
            self.assertEqual(icons, ["chevron", "book", "export"] if frame.narrow else ["book", "export"])
            self.assertEqual(target.get_at((44, 36)), pygame.Color(COLORS["rust"]))

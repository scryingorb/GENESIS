"""Littoral 09–10. No model, storage or display required for logical frame checks."""
from dataclasses import replace
import importlib.util
import random
from threading import Event, current_thread
import unittest
from unittest.mock import Mock, patch

from genesis.lab_controls import Canvas
from genesis.lab_layout import Rect, TABS
from genesis.lab_recipe import LABELS, display
from genesis.lab_research import IGNORED, INVALID, READY, UNAVAILABLE
from genesis.lab_style import COLORS, TYPE
from genesis.lab_views import LabViews
from genesis.neural import Recipe, World
from genesis.research_ai import Report


def measure(text, style):
    return len(text)*TYPE[style].size*(.48 if style.startswith(("body", "small", "page")) else .57)


def labels(ui, now=None):
    result = {}

    def record(p, value, x, y, style="body", color="ink", align="left", **kwargs):
        result[p.x+x, p.y+y] = str(value), style, color, align

    with patch.object(Canvas, "text", record):
        ui.draw(None, now_ms=now)
    return result


def click(ui, key):
    x, y, w, h = ui.targets[key].visible
    point = x+w/2, y+h/2
    ui.pointer("down", point)
    return ui.pointer("up", point)


class PlateTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.ui = LabViews(self.world, drawable=(1040,680), measure=measure)
        self.ui.draw(None)

    def test_ready_full_and_compact_navigation(self):
        ui = self.ui
        self.assertIsNone(click(ui, "Research"))
        self.assertEqual(ui.nav.active, "Research")
        self.assertEqual(ui.layout.viewport, (24,168,600,368))
        ui.resize((1440,960))
        with patch.object(Canvas, "box", autospec=True) as box:
            text = labels(ui)
        self.assertEqual(text[1072,157], ("Local research","page","ink","left"))
        self.assertEqual(text[1072,196], ("Qwen   ·   On request","body_bold","prey","left"))
        self.assertEqual(text[1072,266][0], "Current snapshot")
        self.assertEqual(text[1244,573.5], ("Analyze ecosystem","body_bold","sheet","center"))
        self.assertEqual(text[1072,668][0], "What comes back")
        self.assertEqual(text[1088,834], ("OFFLINE BY DEFAULT","kicker","blue","left"))
        self.assertEqual(ui.targets["Analyze ecosystem"].visible, (1072,548,344,40))
        self.assertFalse(ui.scroll.overflow)
        self.assertIn(((0,732,344,116),"hover"), [c.args[1:] for c in box.call_args_list])
        self.assertEqual(ui.key("Ctrl+E"), "Export evidence")
        ui.key("Left")
        self.assertEqual(ui.nav.active, "Terrain")
        ui.key("Alt+6")
        self.assertEqual(ui.nav.active, "Research")
        ui.resize((600,400))
        ui.draw(None)
        click(ui, "Section")
        ui.draw(None)
        click(ui, "Research")
        ui.draw(None)
        self.assertTrue(ui.nav.overlay_open)
        ui.set_focus("Analyze ecosystem")
        ui.draw(None)
        self.assertEqual(ui.targets["Analyze ecosystem"].visible.h, 40)

    def test_plate_10_mast_and_projected_rulers(self):
        ui = self.ui
        self.assertEqual(tuple(ui.layout.mast), (*TABS, "Guide", "Export evidence"))
        for key, x in zip(TABS, (140,244,340,452,562,664,772)):
            self.assertEqual(ui.hit((x,42)), key)
        for key, x in (("Guide",928), ("Export evidence",976)):
            self.assertEqual(ui.targets[key].rect, (x,16,40,40))
            self.assertEqual(ui.targets[key].hint, key)
            ui.pointer("move", (x+20,36))
            self.assertNotIn(key, [t[0] for t in labels(ui,ui.now+449).values()])
            self.assertIn(key, [t[0] for t in labels(ui,ui.now+1).values()])
        self.assertEqual(click(ui,"Export evidence"), "Export evidence")
        click(ui,"Guide")
        self.assertTrue(ui.blocking)
        ui.key("Escape")
        ui.activate("Recipe")
        with patch.object(Canvas, "line", autospec=True) as line:
            text = labels(ui)
        self.assertEqual(text[48,150][0], "Paused")
        self.assertEqual(text[140,151][0], "00:00.00")
        self.assertEqual(text[260,150][0], "0 ticks")
        self.assertEqual(text[466,110][0], "100%")
        self.assertEqual(ui.layout.plot, (272,560,340,80))
        self.assertEqual(ui.layout.viewport, (24,168,600,368))
        bounds = ui.layout.world_rect(ui.camera)
        self.assertAlmostEqual(bounds.x, 53.41, places=2)
        self.assertAlmostEqual(bounds.right, 594.59, places=2)
        x = ui.camera.world_to_screen(100,0)[0]
        self.assertIn([(x,168),(x,168+9*368/680)], [c.args[1] for c in line.call_args_list])
        for point in ((40,200), (603,200)):
            self.assertIsNone(ui.hit(point))
            ui.wheel(point, 2)
            ui.pointer("down", point)
            ui.pointer("up", point)
        self.assertIsNone(ui.run.selected)
        self.assertEqual(ui.camera.zoom, 1)
        self.assertEqual(ui.nav.active, "Recipe")

    def test_invalid_seed_paint_and_scroll_targets(self):
        ui = self.ui
        ui.key("Alt+3")
        ui.draw(None)
        ui.set_focus("seed")
        ui.edit.insert(ui.draft, "-1")
        with patch.object(Canvas, "line", autospec=True) as line:
            text = labels(ui)
        self.assertEqual(text[1002,255], ("-1","input","rust","right"))
        self.assertIn(([(332,166),(332,188)],"rust",1.6), [c.args[1:] for c in line.call_args_list])
        self.assertEqual(text[672,302], ("! Enter a whole number from 0 to 4294967295.",
                                        "small","rust","left"))
        self.assertEqual(ui.scroll.clip, Rect(672,176,344,424))
        self.assertEqual(ui.scroll.thumb, (1027,176,6,243))
        self.assertEqual(ui.scroll.content,740)
        for key, y in zip(("seed","prey","predators","food_rate","mutation"), (229,333,401,469,537)):
            self.assertEqual(ui.targets[key].visible, (868,y,148,40))
        self.assertIsNone(ui.targets["pressure"].visible)
        self.assertEqual(ui.targets["Repeat run"].visible, (672,616,144,40))
        self.assertEqual(ui.targets["Review draft"].visible, (828,616,188,40))
        self.assertFalse(ui.targets["Review draft"].enabled)
        self.assertFalse(ui.targets["Next seed"].enabled)
        self.assertIsNone(click(ui,"Review draft"))
        self.assertIsNone(ui.review)
        ui.pointer("down", (1030,180))
        ui.pointer("move", (1030,500))
        ui.pointer("up", (1030,500))
        ui.draw(None)
        self.assertEqual(ui.scroll.offset,316)
        self.assertEqual(ui.targets["Repeat run"].visible, (672,616,144,40))
        self.assertIsNone(ui.targets["seed"].visible)
        self.assertIsNone(ui.hit((875,175)))
        click(ui, "Defaults")
        ui.draw(None)
        self.assertEqual(ui.draft.validate(), self.world.recipe)
        self.assertEqual(ui.scroll.offset,280)

    def test_error_below_fold_and_shifted_selector_across_resize(self):
        ui = self.ui
        ui.key("Alt+3")
        ui.draw(None)
        ui.set_focus("pressure")
        ui.draw(None)
        ui.edit.insert(ui.draft, "2")
        text = labels(ui)
        baseline = ui.targets["pressure"].rect.y+73
        self.assertEqual(text[672,baseline][0],"! Enter a number from 0.60 to 1.50.")
        self.assertLessEqual(baseline+5, ui.scroll.clip.bottom-8)
        ui.key("Enter")
        ui.resize((1440,960))
        ui.draw(None)
        ui.set_focus("strategy")
        ui.key("Enter")
        ui.draw(None)
        ui.resize((1040,680))
        ui.draw(None)
        self.assertEqual(ui.menu, "strategy")
        ui.key("Escape")
        ui.draw(None)
        self.assertEqual(ui.targets["strategy"].visible,ui.targets["strategy"].rect)
        self.assertLessEqual(ui.targets["strategy"].rect.bottom, ui.scroll.clip.bottom-8)
        ui.wheel((700,200), 2)
        offset = ui.scroll.offset
        ui.draw(None)
        self.assertEqual(ui.scroll.offset, offset)


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.report = Report("Observation text", "Hypothesis text",
                             Recipe(seed=4294967295, mutation=.12345678912345678))
        self.analyze = Mock(return_value=self.report)
        self.ui = LabViews(self.world, measure=measure, analyze=self.analyze, playing=True)
        self.ui.key("Alt+6")
        self.ui.draw(None, now_ms=500)

    def finish(self):
        # Only the test waits, with a bound. The production poll is nonblocking.
        worker = self.ui.research.worker
        self.assertTrue(worker.daemon)
        worker.join(3)
        self.assertFalse(worker.is_alive())
        return self.ui.poll_research()

    def test_only_explicit_request_detached_tick_and_frozen_readings(self):
        ui, world = self.ui, self.world
        control = World(world.recipe)
        entered, release = Event(), Event()
        self.addCleanup(release.set)
        seen = []

        def delayed(evidence):
            seen.append((current_thread(), evidence))
            entered.set()
            if not release.wait(5):
                raise TimeoutError
            evidence["history"][0]["death_causes"].clear()
            return self.report

        self.analyze.side_effect = delayed
        with patch.object(ui, "_evidence", wraps=world.evidence) as capture:
            ui.pointer("move", (1160,560))
            ui.key("Ctrl+E")
            ui.key("Alt+3")
            ui.key("Alt+6")
            ui.draw(None, now_ms=1000)
            capture.assert_not_called()
            self.analyze.assert_not_called()
            expected = world.evidence()
            ui.set_focus("Analyze ecosystem")
            ui.key("Enter", repeat=True)
            self.analyze.assert_not_called()
            ui.key("Enter")
            capture.assert_called_once_with()
        self.assertTrue(entered.wait(2))
        self.assertNotEqual(seen[0][0], current_thread())
        self.assertEqual(seen[0][1], expected)
        self.assertIsNot(seen[0][1]["history"][0], world.samples[0])
        self.assertTrue(ui.running)
        self.assertIsNone(ui.poll_research())
        for tick in range(1,111):
            world.step()
            control.step()
            ui.on_step(world, now_ms=1000+tick*50)
        ui.activate("Analyze ecosystem")
        text = labels(ui, 6999)
        self.assertEqual(text[1072,266][0], "Snapshot · tick 0")
        self.assertEqual(text[1244,573.5][0], "Analyzing · 5s")
        self.assertEqual(labels(ui,7000)[1244,573.5][0], "Analyzing · 6s")
        living = expected["current"]["prey"]+expected["current"]["predators"]
        for i, val in enumerate(("0.00 s", str(living), "8", "1")):
            self.assertEqual(text[1416,310+36*i], (val,"data","ink","right"))
        self.assertFalse(ui.targets["Analyze ecosystem"].enabled)
        click(ui,"Analyze ecosystem")
        ui.key("Alt+1")
        release.set()
        self.assertEqual(self.finish(), READY)
        ui.draw(None)
        self.assertEqual(ui.nav.active, "Overview")
        self.assertEqual(ui.focus, "Overview")
        self.assertEqual(ui.notice[0], "Proposal ready")
        self.assertEqual(ui.research.source.tick, 0)
        self.assertEqual(ui.research.source.run_id, ui.run_id)
        self.assertEqual(ui.research.report, self.report)
        self.analyze.assert_called_once()
        self.assertEqual(world.samples,control.samples)
        self.assertEqual(world.digest(),control.digest())
        click(ui,"Review")
        self.assertEqual(ui.nav.active,"Research")
        self.assertIsNone(ui.review)
        self.assertTrue(ui.running)

    def test_completion_notice_keyboard_focus_without_automatic_review(self):
        ui = self.ui
        click(ui, "Analyze ecosystem")
        ui.key("Alt+3")
        self.assertEqual(self.finish(), READY)
        ui.draw(None)
        ui.key("Ctrl+M", shift=True)
        self.assertEqual(ui.focus,"Review")
        ui.draw(None, now_ms=6500)
        self.assertIn("Review",ui.targets)
        ui.key("Escape")
        self.assertEqual(ui.focus,"Recipe")
        self.assertIsNone(ui.notice)
        self.assertIsNone(ui.review)
        self.assertEqual(ui.research.report, self.report)

    def test_no_host_adapter_offline_and_no_automatic_retry(self):
        ui = LabViews(self.world, measure=measure)
        with patch("genesis.research_ai.Client") as client:
            ui.activate("Research")
            ui.draw(None)
            click(ui,"Analyze ecosystem")
            ui.draw(None,now_ms=50000)
            self.assertIsNone(ui.research.pending)
            self.assertEqual(ui.research.error, UNAVAILABLE)
            self.assertIn("Retry",ui.targets)
            self.assertNotIn("Review proposal",ui.targets)
            client.assert_not_called()

    def test_proposal_rows_review_dirty_invalid_draft_cancel_and_confirm_once(self):
        ui = self.ui
        ui.draft.set_value("seed", "-1")
        click(ui, "Analyze ecosystem")
        self.assertEqual(self.finish(), READY)
        text = labels(ui)
        self.assertEqual(text[1072,196][0], "Proposal · seed 42 · tick 0")
        self.assertEqual(text[1072,252][0], "Observation")
        self.assertEqual(text[1072,288][0], self.report.observation)
        self.assertEqual(text[1072,328][0], "Hypothesis")
        self.assertEqual(text[1072,364][0], self.report.hypothesis)
        self.assertEqual(text[1072,404][0], "Next recipe")
        for i, (key,label) in enumerate(LABELS.items()):
            changed = key in ("seed","mutation")
            top = 420+40*i
            self.assertEqual(text[1084,top+(16 if changed else 26)][0], label)
            self.assertEqual(text[1416,top+26], (display(key,getattr(self.report.recipe,key)),
                                                "data","blue" if changed else "ink","right"))
        self.assertEqual(ui.targets["Review proposal"].rect, (1072,896,200,40))
        self.assertEqual(ui.targets["Analyze again"].rect, (1284,896,132,40))
        self.assertIsNone(ui.review)
        click(ui, "Review proposal")
        ui.draw(None)
        self.assertTrue(ui.review.dirty)
        self.assertFalse(ui.running)
        self.assertEqual(ui.focus, "Cancel")
        self.assertEqual(ui.review.recipe, self.report.recipe)
        self.assertEqual(ui.key("Enter"), None)
        self.assertEqual(ui.focus, "Review proposal")
        self.assertTrue(ui.running)
        self.assertEqual(ui.draft.values["seed"], "-1")
        self.assertEqual(self.world.recipe, Recipe())
        ui.draw(None)
        ui.key("Enter")
        ui.draw(None)
        ui.key("Tab")
        ui.key("Tab")
        candidate = ui.key("Enter")
        self.assertEqual(candidate, self.report.recipe)
        self.assertIsNone(ui.key("Enter"))
        ui.replace_run(World(candidate))
        self.assertFalse(ui.playing)
        self.assertEqual(ui.run_id,1)
        self.assertIsNone(ui.research.report)
        self.assertIsNone(ui.research.source)
        self.assertEqual(ui.draft.validate(), candidate)
        self.assertEqual(ui.nav.active,"Overview")

    def test_stale_run_slot_and_late_serial_and_close(self):
        ui = self.ui
        release = Event()
        self.addCleanup(release.set)
        self.analyze.side_effect = lambda evidence: release.wait(5) and self.report
        click(ui, "Analyze ecosystem")
        ui.activate("Repeat run")
        ui.replace_run(World(ui.activate("Start paused")))
        ui.key("Alt+6")
        self.assertEqual(labels(ui)[1244,573.5][0], "Finishing previous request")
        self.assertFalse(ui.targets["Analyze ecosystem"].enabled)
        ui.activate("Analyze ecosystem")
        release.set()
        self.assertEqual(self.finish(), IGNORED)
        self.assertEqual(ui.notice[0], IGNORED)
        self.assertIsNone(ui.poll_research())
        self.assertIsNone(ui.research.report)
        self.analyze.assert_called_once()
        ui.draw(None)
        click(ui, "Analyze ecosystem")
        ui.research.discard()
        self.assertEqual(self.finish(), IGNORED)
        self.assertIsNone(ui.research.report)
        ui.activate("Analyze ecosystem")
        ui.close_research()
        self.assertIsNone(self.finish())
        self.assertIsNone(ui.research.report)
        ui.activate("Analyze ecosystem")
        self.assertEqual(self.analyze.call_count, 3)

    def test_retry_is_manual_errors_are_sanitized_and_reanalysis_clears(self):
        ui = self.ui
        outcomes = [(RuntimeError("private detail"), UNAVAILABLE),
                    (ValueError("private detail"), INVALID),
                    ({"unexpected":"private detail"}, INVALID),
                    (replace(self.report, hypothesis=""), INVALID),
                    (replace(self.report, observation="p"*701), INVALID),
                    (replace(self.report, recipe={"seed": 42}), INVALID)]
        self.analyze.side_effect = [o for o, _ in outcomes]+[self.report, self.report]
        for i, (_, reason) in enumerate(outcomes,1):
            click(ui, "Retry" if i > 1 else "Analyze ecosystem")
            self.assertEqual(self.finish(),reason)
            text = labels(ui, 500+i*50000)
            self.assertEqual(text[1088,254][0], "! "+reason)
            self.assertNotIn("private detail", str(text))
            self.assertNotIn("Review proposal", ui.targets)
            self.assertIsNone(ui.research.report)
            self.assertTrue(ui.running)
            self.assertEqual(self.analyze.call_count,i)
        click(ui, "Retry")
        self.assertEqual(self.finish(), READY)
        ui.draw(None)
        click(ui, "Analyze again")
        self.assertIsNone(ui.research.report)
        self.assertIsNone(ui.research.source)
        self.assertEqual(self.finish(), READY)
        self.assertEqual(self.analyze.call_count,len(outcomes)+2)

    def test_long_plain_text_limited_to_visible_page_and_keyboard_scroll(self):
        ui = self.ui
        ui.resize((1040,680))
        self.analyze.return_value = replace(self.report, observation="界"*700,
                                            hypothesis="Hello\n\n<no markup>\n"+"\n"*180)
        ui.draw(None)
        click(ui, "Analyze ecosystem")
        self.assertEqual(self.finish(), READY)
        text = labels(ui)
        self.assertTrue(ui.scroll.overflow)
        self.assertTrue(any("界" in s[0] for s in text.values()))
        self.assertEqual(ui.targets["Review proposal"].rect, (672,616,200,40))
        self.assertEqual(ui.targets["Analyze again"].rect, (884,616,132,40))
        ui.key("Page Down")
        ui.draw(None)
        self.assertEqual(ui.scroll.offset,400)
        ui.set_focus("Review proposal")
        ui.key("Ctrl+End")
        text = labels(ui)
        self.assertEqual(ui.scroll.offset,ui.scroll.content-424)
        self.assertFalse(any("界" in s[0] for s in text.values()))
        self.assertEqual(ui.targets["Review proposal"].rect, (672,616,200,40))
        ui.key("Ctrl+Home")
        ui.draw(None)
        self.assertEqual(ui.scroll.offset,0)
        self.assertIsNone(ui.review)

    def test_three_seeds_detached_evidence_matches_lockstep_controls(self):
        initial = random.getstate()
        for seed in (42,43,44):
            world = World(Recipe(seed=seed))
            control = World(world.recipe)
            self.ui = ui = LabViews(world, measure=measure, analyze=self.analyze, playing=True)
            for tick in range(1,122):
                world.step()
                control.step()
                ui.on_step(world, now_ms=tick*50)
                if tick == 20:
                    ui.key("Alt+3")
                    ui.resize((1040,680))
                    ui.draw(None)
                    ui.set_focus("seed")
                    ui.edit.insert(ui.draft, "-1")
                    ui.draw(None)
                    ui.key("Enter")
                if tick == 121:
                    ui.key("Alt+6")
                    ui.draw(None)
                    ui.activate("Analyze ecosystem")
                    self.assertEqual(self.finish(),READY)
                    self.assertEqual(self.analyze.call_args.args[0],control.evidence())
                    ui.draw(None)
                    click(ui,"Review proposal")
                    ui.draw(None)
                    ui.key("Escape")
            self.assertEqual(world.digest(),control.digest())
            self.assertEqual(world.rng.getstate(),control.rng.getstate())
            self.assertEqual(world.samples,control.samples)
            self.assertEqual(world.metrics(),control.metrics())
        self.assertEqual(random.getstate(),initial)


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame not installed")
class NativePlatesTests(unittest.TestCase):
    def test_ready_and_compact_pixels(self):
        import pygame
        ui = LabViews(World())
        ui.activate("Research")
        surface = pygame.Surface((1440,960))
        ui.draw(surface)
        self.assertEqual(surface.get_at((1088,560)), pygame.Color(COLORS["blue"]))
        self.assertEqual(surface.get_at((1088,820)), pygame.Color(COLORS["hover"]))
        surface = pygame.Surface((1040,680))
        ui.activate("Recipe")
        ui.draw(surface)
        ui.set_focus("seed")
        ui.edit.insert(ui.draft, "-1")
        ui.draw(surface)
        self.assertEqual(surface.get_clip(), surface.get_rect())
        for point, token in (((932,36),"paper"), ((980,36),"sheet"), ((340,69),"blue"),
                             ((40,220),"wash"), ((605,220),"wash"), ((53,220),"edge"),
                             ((880,240),"alert"), ((868,249),"rust"), ((863,249),"blue"),
                             ((1004,249),"rust"), ((1030,218),"edge"), ((1030,560),"wash"),
                             ((850,625),"wash")):
            self.assertEqual(surface.get_at(point), pygame.Color(COLORS[token]), point)

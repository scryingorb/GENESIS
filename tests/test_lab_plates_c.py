"""Littoral 05–08. Logical geometry, input and real local observations, no user storage."""
from dataclasses import replace
import importlib.util
from io import StringIO
import json
from math import cos, pi, sin
import random
import unittest
from unittest.mock import Mock, patch

from genesis import lab_art, lab_network, lab_terrain
from genesis.lab_controls import Canvas
from genesis.lab_guide import FOLIO
from genesis.lab_layout import Rect, WindowFrame
from genesis.lab_observer import number
from genesis.lab_settings import DisplayPrefs, DisplayStore, SESSION_ONLY
from genesis.lab_style import COLORS, TYPE
from genesis.lab_views import LabViews
from genesis.neural import Genome, NICHES, Recipe, World


def measure(text, style):
    return len(text)*TYPE[style].size*(.48 if style.startswith(("body", "lead", "page")) else .57)


def labels(ui, now=None):
    result = {}
    def record(p, value, x, y, *args, **kwargs):
        result[p.x+x, p.y+y] = str(value)
    with patch.object(Canvas, "text", record):
        ui.draw(None, now_ms=now)
    return result


def click(ui, key):
    r = ui.targets[key].visible
    center = (r.x+r.w/2, r.y+r.h/2)
    ui.pointer("down", center)
    return ui.pointer("up", center)


class GuideTests(unittest.TestCase):
    def test_first_run_geometry_focus_and_recipe(self):
        world = World(Recipe(seed=999, prey=41, predators=0))
        written = []
        ui = LabViews(world, measure=measure, prefs=DisplayPrefs(), save_prefs=written.append, playing=True)
        with patch.object(Canvas, "glyph", autospec=True) as glyph:
            text = labels(ui, 1000000)
        self.assertEqual(text[824,782], "Seed 999   /   41 prey   /   0 predators")
        self.assertEqual(text[824,332], "to the next.")
        self.assertEqual(text[876,682], "Trace a family")
        self.assertEqual(text[728,914], "Illustration · not to scale")
        self.assertEqual(text[663,318], "Food")
        self.assertEqual(glyph.call_args_list[1].args[1:], ("engraving",318,316,2.9,-26))
        self.assertEqual(glyph.call_args_list[2].args[1:], ("predator-detail",481,561,1.3,-151))
        self.assertEqual(len(glyph.call_args_list), 9)
        self.assertEqual(len(FOLIO),16)
        self.assertEqual(len(FOLIO[0]),124)
        self.assertAlmostEqual(FOLIO[0][0][0],855.45,places=2)
        self.assertEqual(len(lab_art.MASTERS["predator-detail"]),70)
        self.assertEqual(list(ui.targets), ["Explore paused","Start running","Skip guide"])
        self.assertEqual(ui.targets[ui.focus].rect, (824,812,250,48))
        self.assertEqual(ui.targets["Start running"].rect, (1090,812,270,48))
        self.assertEqual(ui.targets["Skip guide"].rect, (1240,16,176,40))
        ui.key("Tab",shift=True)
        self.assertEqual(ui.focus, "Skip guide")
        ui.key("Tab")
        for key in ("P","F1",".","Alt+5","N","I","F11","Ctrl+E"):
            self.assertIsNone(ui.key(key))
        ui.wheel((500,300), 2)
        self.assertEqual((world.tick,ui.camera.zoom,ui.running,written), (0,1,False,[]))
        ui.key("Enter")
        self.assertEqual((ui.focus,ui.running,ui.blocking), ("Field",False,False))
        self.assertTrue(written[0]["guide_seen"])
        self.assertFalse(LabViews(world, prefs=DisplayPrefs.load(written[0])).blocking)

    def test_dismiss_reopen_restores_exact_context(self):
        for choice in ("Escape","Skip guide","Start running"):
            world = World()
            ui = LabViews(world, prefs=DisplayPrefs(), measure=measure)
            ui.draw(None)
            if choice == "Escape":
                ui.key(choice)
            else:
                click(ui,choice)
            self.assertEqual(ui.running, choice=="Start running")
            self.assertTrue(ui.prefs.guide_seen)
            world.step()
            ui.on_step(world)
            ui.activate("4×")
            ui.activate("Settings")
            ui.draw(None)
            click(ui,"Open guide")
            text = labels(ui)
            self.assertIn("00:00.05",text[824,782])
            self.assertEqual(set(ui.targets), {"Guide back","Back to run"})
            self.assertFalse(ui.running)
            ui.key("P")
            click(ui,"Guide back")
            self.assertEqual((ui.rate, ui.running, ui.focus, world.tick),
                             (4,choice=="Start running","Open guide",1))
            ui.key("F1")
            ui.key("Escape")
            self.assertEqual(ui.focus,"Open guide")

    def test_reflow_and_preparation_failure(self):
        for size in ((1366,768), (1040,680), (600,400)):
            ui = LabViews(World(), prefs=DisplayPrefs(), drawable=size, measure=measure)
            ui.draw(None)
            before = ui.targets["Explore paused"].rect
            self.assertTrue(ui.scroll.overflow)
            ui.key("Ctrl+End")
            text = labels(ui)
            self.assertEqual(ui.targets["Explore paused"].rect,before)
            y = next(y for (x,y),value in text.items() if value.startswith("Seed "))
            self.assertLess(y,before.y)
            self.assertGreater(y,ui.scroll.clip.y)
            self.assertEqual(ui.scroll.offset,ui.scroll.content-ui.scroll.clip.h)
        ui = LabViews(None, launch_recipe=Recipe(), measure=measure)
        self.assertIn("Couldn’t prepare the experiment", labels(ui).values())
        self.assertFalse(ui.targets["Start running"].enabled)
        self.assertIsNone(click(ui,"Explore paused"))
        self.assertTrue(ui.blocking)
        self.assertEqual(ui.key("Enter"),"Retry")
        self.assertEqual(click(ui,"Close"),"Close")
        ui = LabViews(None, launch_recipe=Recipe(), drawable=(600,400), measure=measure)
        text = labels(ui)
        self.assertNotIn("QUICK GUIDE", text.values())
        self.assertEqual(ui.scroll.offset, ui.scroll.content-ui.scroll.clip.h)
        self.assertLess(ui.targets["Retry"].rect.right,ui.targets["Close"].rect.x)

    def test_reopening_across_a_resize_keeps_the_invoker(self):
        ui = LabViews(World(),measure=measure)
        ui.activate("Settings")
        ui.draw(None)
        click(ui,"Open guide")
        ui.resize((600,400))
        ui.draw(None)
        ui.key("Escape")
        ui.draw(None)
        self.assertTrue(ui.nav.overlay_open)
        self.assertEqual(ui.focus,"Open guide")
        self.assertEqual(ui.targets["Open guide"].visible.h,40)


class TerrainTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.ui = LabViews(self.world,measure=measure)
        self.ui.key("Alt+5")
        self.ui.draw(None)

    def test_counts_by_kind_and_reference_geometry(self):
        ui = self.ui
        grains = ((1,220,210,2), (2,770,250,2), (4,770,250,0))
        ui.run.frame = replace(ui.run.frame, food=grains, obstacles=((10,15,20),))
        text = labels(ui)
        self.assertEqual(text[1072,196],"1,000 × 680 u   ·   One seeded rock")
        self.assertEqual(text[1416,265],"3 / 420")
        for i,(x,y) in enumerate(NICHES):
            self.assertEqual(text[1278,349+44*i],f"{x}, {y}")
            self.assertEqual(text[1416,349+44*i],str((1,0,2)[i]))
        self.assertEqual(text[1416,485],f"{self.world.recipe.food_rate} / s")
        self.assertEqual(ui.targets["Centers and spread"].rect, (1072,751,344,56))
        self.assertFalse(ui.scroll.overflow)
        self.assertEqual(tuple(lab_terrain.spread_kinds(ui)),())
        ui.set_focus("A")
        self.assertEqual(tuple(lab_terrain.spread_kinds(ui)),(0,))
        ui.key("Down")
        self.assertEqual(tuple(lab_terrain.spread_kinds(ui)),(1,))
        ui.pointer("move",(1130,430))
        self.assertEqual(tuple(lab_terrain.spread_kinds(ui)),(2,))
        ui.pointer("move",(250,420))
        self.assertFalse(lab_terrain.spread_kinds(ui))
        click(ui,"Centers and spread")
        self.assertEqual(tuple(lab_terrain.spread_kinds(ui)),(0,1,2))
        click(ui,"Niche contours")
        click(ui,"Reference grid")
        ui.key("R")
        new = World(ui.activate("Start paused"))
        ui.replace_run(new)
        self.assertEqual((ui.field.grid,ui.field.contours,ui.field.spread),(False,False,True))

    def test_collision_search_and_unavailable(self):
        bounds = Rect(0,0,1000,680)
        center = (220,210)
        self.assertEqual(lab_terrain.place_label(bounds,center,1,[])[:2],(220,98))
        collisions = [(220+112*sin(i*pi/12),210-112*cos(i*pi/12),5) for i in range(24)]
        self.assertEqual(lab_terrain.place_label(bounds,center,1,collisions[:1])[:2],collisions[1][:2])
        self.assertIsNone(lab_terrain.place_label(bounds,center,1,collisions))
        with patch.object(lab_terrain,"NICHES",()):
            self.assertIn("No centers recorded",labels(self.ui).values())
            self.assertFalse(self.ui.targets["Centers and spread"].enabled)
            self.assertTrue(self.ui.targets["Reference grid"].enabled)

    def test_rocks_hover_priority_keyboard_list_and_empty(self):
        ui = self.ui
        obstacles = ui.run.frame.obstacles
        x,y,r = obstacles[0]
        point = ui.camera.world_to_screen(x,y)
        expected = f"Rock 1 · ({x:.2f}, {y:.2f}) · r {r:.2f} u"
        self.assertEqual(lab_terrain.rock_hint(point,ui.camera,obstacles),expected)
        ui.field.marks = {}
        ui.pointer("move",(25,137))
        ui.now = 1000
        ui.pointer("move",point)
        self.assertNotIn(expected,labels(ui,1449).values())
        self.assertIn(expected,labels(ui,1450).values())
        ui.field.marks[1] = (*point,7,0)
        ui.pointer("move",point)
        self.assertEqual(ui.hover_cell,1)
        self.assertNotIn(expected,labels(ui,2000).values())
        ui.set_focus("Rocks")
        ui.key("Enter")
        text = labels(ui)
        self.assertEqual(text[1072,272],expected)
        self.assertIn("Blocks food and opponent sight", text.values())
        ui.key("Tab")
        ui.key("End")
        self.assertEqual(ui.focus,f"rock:{len(obstacles)}")
        ui.key("Escape")
        self.assertEqual(ui.focus,"Rocks")
        ui.run.frame = replace(ui.run.frame,obstacles=())
        ui.activate("Rocks")
        self.assertIn("No rocks in this field", labels(ui).values())


class SettingsTests(unittest.TestCase):
    def test_store_only_replaces_the_lab_record_after_close(self):
        store = DisplayStore("unused")
        def verify(destination):
            self.assertTrue(output.closed)
            self.assertEqual(destination.parts[-3:], ("GENESIS", "NeuralLab", "display-v1.json"))
        class Output(StringIO):
            name = "unused-temporary-record"
            def close(self):
                self.record = json.loads(self.getvalue())
                super().close()
        output = Output()
        with (patch("genesis.lab_settings.NamedTemporaryFile",return_value=output) as temp,
              patch.object(type(store.path),"mkdir"),
              patch.object(type(store.path),"replace",side_effect=verify) as swap):
            self.assertTrue(DisplayPrefs().save(store.save))
            self.assertEqual(temp.call_args.kwargs["dir"],store.path.parent)
            swap.assert_called_once_with(store.path)
        self.assertEqual(output.record,dict(guide_seen=False,scale=100,motion="system",ripples=True))

    def test_preferences_validate_isolate_and_handle_write_failure(self):
        defaults = DisplayPrefs()
        for malformed in (None, "bad", [], {"scale":True}, {"guide_seen":1},
                          {"motion":[]}, {"ripples":"true"}, {"scale":125.0}):
            self.assertEqual(DisplayPrefs.load(malformed),defaults)
        record = {"scale":125, "guide_seen":True, "motion":"standard","ripples":False}
        prefs = DisplayPrefs.load(dict(record, other="ignore"))
        writer = Mock()
        self.assertTrue(prefs.save(writer))
        writer.assert_called_once_with(record)
        store = DisplayStore("unused")
        with patch.object(type(store.path), "read_text", return_value="{"):
            self.assertEqual(store.load(),defaults)
        with patch("genesis.lab_style.system_motion",return_value=True):
            ui = LabViews(World(),measure=measure,prefs=defaults,
                          save_prefs=Mock(side_effect=PermissionError))
            self.assertTrue(ui.reduced)
            ui.key("Enter")
            ui.key("Alt+7")
            self.assertTrue(ui.prefs.guide_seen)
            self.assertIn(SESSION_ONLY,labels(ui).values())
            self.assertFalse(LabViews(World(),prefs=prefs).reduced)

    def test_reduce_motion_locks_ripples_without_changing_preference(self):
        writes = []
        ui = LabViews(World(),measure=measure,playing=True,reduced=False,save_prefs=writes.append)
        ui.key("Alt+7")
        ui.draw(None)
        self.assertEqual(ui.targets["Reduce motion"].rect, (1072,381,344,56))
        ui.poses.rings.append((0,50,50,False))
        click(ui,"Reduce motion")
        text = labels(ui)
        self.assertEqual(text[1332,597],"Off")
        self.assertEqual(text[1332,651],"F11")
        self.assertEqual(ui.poses.rings,[])
        self.assertTrue(ui.running)
        self.assertTrue(ui.prefs.ripples)
        self.assertFalse(ui.ripples)
        self.assertFalse(ui.targets["Birth ripples"].enabled)
        click(ui,"Birth ripples")
        self.assertEqual(len(writes),1)
        ui.key("Space")
        self.assertTrue(ui.ripples)
        ui.draw(None)
        click(ui,"Birth ripples")
        ui.activate("Reduce motion")
        ui.activate("Reduce motion")
        self.assertFalse(ui.ripples)
        self.assertEqual(writes[-1]["motion"],"standard")
        self.assertEqual(ui.run.frame.tick,0)

    def test_scale_focus_reflow_and_floor(self):
        ui = LabViews(World(),drawable=(1100,680),measure=measure)
        ui.activate("Settings")
        ui.draw(None)
        ui.set_focus("100%")
        ui.key("Right")
        ui.draw(None)
        self.assertEqual((ui.focus,ui.layout.ui_scale),("125%",125))
        self.assertTrue(ui.nav.overlay_open)
        self.assertTrue(ui.targets["125%"].selected)
        ui.resize((760,510))
        ui.draw(None)
        self.assertEqual(ui.layout.allowed_scales,(100,125))
        self.assertFalse(ui.targets["150%"].enabled)
        self.assertEqual(ui.targets["150%"].hint,"A larger window is needed.")
        click(ui,"150%")
        self.assertEqual(ui.prefs.scale,125)
        ui.resize((600,400))
        ui.draw(None)
        self.assertEqual((ui.focus,ui.layout.ui_scale), ("100%",100))
        self.assertIsNotNone(ui.targets[ui.focus].visible)
        ui.resize((1440,960))
        self.assertEqual((ui.focus,ui.layout.ui_scale), ("125%",125))

    def test_host_window_round_trip_and_denial(self):
        window = WindowFrame(Rect(55,66,1040,680),2)
        mode = Mock(side_effect=[((1920,1080),120), ((1040,680),96), RuntimeError])
        ui = LabViews(World(),drawable=(1040,680),window=window,window_mode=mode,measure=measure)
        ui.key("F11")
        self.assertTrue(ui.window.fullscreen)
        self.assertEqual(ui.drawable,(1920,1080))
        ui.key("F11")
        self.assertEqual(mode.call_args.args[0],window)
        self.assertEqual(ui.window,window)
        self.assertEqual(ui.drawable,(1040,680))
        ui.key("F11")
        self.assertEqual(ui.window,window)
        self.assertEqual(ui.notice[0],"Fullscreen unavailable")

    def test_hide_interface_pan_and_select_on_the_full_field(self):
        ui = LabViews(World(),playing=True,measure=measure)
        ui.select(1)
        ui.activate("Settings")
        ui.draw(None)
        ui.wheel((524,476),4)
        click(ui,"Hide interface")
        self.assertEqual(set(ui.draw(None)), {"Show interface","Field"})
        self.assertEqual(ui.camera.viewport,(0,0,1440,960))
        self.assertIsNone(ui.field.tag)
        self.assertTrue(ui.running)
        ui.pointer("down",(1210,430),3)
        ui.pointer("move",(1170,410))
        ui.pointer("up",(1170,410),3)
        self.assertGreater(ui.camera.x,500)
        pan = ui.camera.x,ui.camera.y,ui.camera.zoom
        click(ui,"Show interface")
        ui.draw(None)
        self.assertEqual((ui.focus,ui.nav.active),("Hide interface","Settings"))
        self.assertEqual(pan,(ui.camera.x,ui.camera.y,ui.camera.zoom))
        ui.key("I")
        ui.activate("Fit")
        ui.draw(None)
        x,y,*_ = ui.field.marks[2]
        ui.pointer("down",(x,y))
        ui.pointer("up",(x,y))
        self.assertEqual((ui.hidden,ui.nav.active,ui.run.selected),(False,"Inspect",2))
        ui.key("I")
        ui.key("Escape")
        self.assertEqual(ui.run.selected,2)
        self.assertFalse(ui.hidden)

    def test_help_hold_focus_scroll_and_escape(self):
        ui = LabViews(World(),drawable=(600,400),measure=measure,playing=True)
        ui.activate("Settings")
        ui.draw(None)
        ui.set_focus("Keyboard shortcuts")
        ui.draw(None)
        ui.key("Enter")
        ui.draw(None)
        self.assertFalse(ui.running)
        self.assertIn("help:Global",ui.targets)
        self.assertNotIn("Field",ui.targets)
        ui.key("Alt+1")
        ui.key("P")
        ui.wheel((300,200),-2)
        self.assertEqual(ui.help_offset,96)
        ui.key("Tab")
        ui.draw(None)
        self.assertEqual(ui.focus,"help:Field focus")
        self.assertIsNotNone(ui.targets[ui.focus].visible)
        ui.key("Escape")
        self.assertEqual((ui.focus,ui.nav.active,ui.running),("Keyboard shortcuts","Settings",True))
        ui.key("/",shift=True)
        ui.draw(None)
        click(ui,"Done")
        self.assertFalse(ui.blocking)


class NetworkTests(unittest.TestCase):
    def test_indices_bias_threshold_sign_and_width(self):
        weights = [0.0]*111
        for i,w in ((0,.60),(1,-.60),(2,1.5),(3,-1.501),(14,4),(89,-4),
                    (90,-.61),(96,3),(109,2),(110,1)):
            weights[i] = w
        rows = lab_network.weight_rows(tuple(weights))
        self.assertEqual(len(rows),111)
        inputs = "fa fp ea ep wa oa op en vs me ph fl sa sp Bias".split()
        hidden = [f"H{i}" for i in range(6)]
        for i,row in enumerate(rows):
            if i<90:
                expected = inputs[i%15],hidden[i//15]
            else:
                expected = (hidden+["Bias"])[(i-90)%7],("Turn","Effort","Memory")[(i-90)//7]
            self.assertEqual(row,(i,*expected,weights[i]))
        edges = lab_network.visible_edges(tuple(weights))
        self.assertEqual([e.index for e in edges],[2,3,90,109])
        self.assertEqual([(e.color,e.width,e.dash) for e in edges],
                         [("prey",1.5,None),("rust",2.4,(5,4)),("rust",1.5,(5,4)),("prey",2.4,None)])
        self.assertEqual(edges[0].curve,((40,336),(70,336),(116,301),(146,301)))
        self.assertEqual(edges[-1].curve,((208,551),(238,551),(238,526),(268,526)))
        self.assertIs(lab_network.visible_edges(tuple(weights)),edges)

    def test_retained_values_empty_invalid_and_last_seen(self):
        world = World()
        ui = LabViews(world,measure=measure)
        ui.select(1)
        ui.draw(None)
        ui.set_focus("Lineage")
        ui.key("Right")
        text = labels(ui)
        self.assertTrue(ui.targets["Network"].selected)
        self.assertEqual(text[1235,378],"—")
        self.assertIn("Awaiting first activation",text.values())
        self.assertEqual(text[1072,373],"fa")
        self.assertEqual(text[1072,633],"sp")
        self.assertEqual(ui.targets[lab_network.BROWSE].rect, (1072,896,344,40))
        world.step()
        ui.on_step(world)
        cell = world.cells[1]
        with patch.object(Genome,"activate",side_effect=AssertionError):
            text = labels(ui)
        for i,v in enumerate(cell.hidden):
            self.assertEqual(text[1235,378+50*i],number(v,2,signed=True))
        for i,v in enumerate(cell.output):
            self.assertEqual(text[1357,403+100*i],number(v,2,signed=True))
        self.assertEqual(text[1416,783],cell.genome.fingerprint)
        saved = ui.run.last
        ui.run.last = saved._replace(output=(0.,-0.,-.5))
        self.assertEqual(labels(ui)[1357,403],"+0.00")
        for invalid in ((0,), (float("nan"),)*6, None):
            ui.run.last = saved._replace(hidden=invalid)
            text = labels(ui)
            self.assertIn("Activation unavailable",text.values())
            self.assertNotIn("fa",text.values())
            self.assertTrue(ui.targets[lab_network.BROWSE].enabled)
        ui.run.last = saved
        ui.run.subject.lost = world.tick
        self.assertIn(number(cell.hidden[0],2,signed=True),labels(ui).values())
        self.assertFalse(ui.targets["Follow"].enabled)

    def test_weight_browse_scroll_return_and_reselection(self):
        ui = LabViews(World(),measure=measure,drawable=(1040,680))
        ui.select(1)
        ui.activate("Network")
        ui.draw(None)
        click(ui,lab_network.BROWSE)
        text = labels(ui)
        self.assertEqual((text[672,272],text[728,272],text[820,272]),("0","fa","H0"))
        self.assertEqual(text[1016,272],number(ui.run.last.genome.weights[0],4,signed=True))
        self.assertEqual(sum(k.startswith("weight:") for k in ui.targets),111)
        ui.key("Tab")
        ui.key("End")
        ui.draw(None)
        self.assertEqual(ui.focus,"weight:110")
        self.assertEqual(ui.targets[ui.focus].visible.h,44)
        offset = ui.scroll.offset
        ui.key("Enter")
        text = labels(ui)
        self.assertIn("Bias",text.values())
        self.assertIn("Memory",text.values())
        self.assertIn(repr(ui.run.last.genome.weights[110]),text.values())
        click(ui,"Back")
        ui.draw(None)
        self.assertEqual((ui.focus,ui.scroll.offset),("weight:110",offset))
        ui.key("Home")
        ui.key("Enter")
        self.assertIn("Food bearing sine",labels(ui).values())
        ui.key("]")
        ui.draw(None)
        self.assertEqual(ui.details,[])
        self.assertEqual((ui.inspect_tab,ui.run.selected),("Lineage",2))
        ui.activate("Network")
        ui.select(2)
        self.assertEqual(ui.inspect_tab,"Network")
        ui.activate(lab_network.BROWSE)
        ui.draw(None)
        self.assertEqual(ui.scroll.offset,0)

    def test_script_isolation_on_three_seeds(self):
        initial = random.getstate()
        for seed in (42,43,44):
            world = World(Recipe(seed=seed,prey=20,predators=0))
            control = World(world.recipe)
            ui = LabViews(world,measure=measure,prefs=DisplayPrefs())
            ui.activate("Start running")
            ui.select(min(world.cells))
            for tick in range(1,61):
                rate = (1,2,4)[(tick-1)//20]
                if tick in (1,21,41):
                    ui.key(str(rate))
                for model in (world,control):
                    model.step()
                ui.on_step(world,now_ms=tick*50)
                if tick%5 == 0:
                    for key in ("Terrain","Centers and spread","Settings","Reduce motion",
                                "Guide","Back to run","Inspect","Network",lab_network.BROWSE,"Back"):
                        ui.activate(key)
                        ui.draw(None)
                if tick % 20 == 0:
                    self.assertEqual(ui.rate, rate)
                    self.assertEqual(ui.run.frame.metrics, control.metrics())
                    self.assertEqual(world.rng.getstate(), control.rng.getstate())
            self.assertEqual(world.digest(),control.digest())
            self.assertEqual(world.rng.getstate(),control.rng.getstate())
            self.assertEqual(world.samples,control.samples)
            self.assertEqual(world.metrics(),control.metrics())
        self.assertEqual(random.getstate(),initial)


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame not installed")
class NativePlatesTests(unittest.TestCase):
    def test_offscreen_plates_and_cache(self):
        import pygame
        from genesis.lab_field import invalidate
        self.addCleanup(invalidate)
        world = World()
        before = world.digest(),world.rng.getstate()
        for size,dpi in (((1440,960),96),((1366,768),96),((1040,680),96),((900,600),144)):
            ui = LabViews(world,drawable=size,dpi=dpi,prefs=DisplayPrefs(motion="standard"))
            surface = pygame.Surface(size)
            for action in (None,"Explore paused","Terrain","Centers and spread","Rocks","Back",
                           "Settings","Reduce motion","Keyboard shortcuts","Done","Inspect cell",
                           "Network",lab_network.BROWSE,"weight:14","Back"):
                if action:
                    ui.activate(action)
                ui.draw(surface)
                self.assertEqual(surface.get_clip(),surface.get_rect())
                # The genesis mark at logical (44,36) anchors the frame. A full-screen
                # modal (review comparison / help) can cover the masthead in small
                # viewports, so the anchor is asserted only when no such modal is open.
                if ui.review is None and not ui.help_open:
                    self.assertEqual(surface.get_at(ui.layout.device((44,36))),pygame.Color(COLORS["rust"]))
                if not action and size == (1440,960):
                    self.assertEqual(surface.get_at((50,120)),pygame.Color(COLORS["water"]))
                    self.assertEqual(surface.get_at((1100,830)),pygame.Color(COLORS["blue"]))
        self.assertEqual((world.digest(),world.rng.getstate()),before)

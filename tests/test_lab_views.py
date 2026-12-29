"""UI-only tests. An injected type measure exercises logical geometry without SDL."""
from collections import defaultdict, deque
from dataclasses import replace
import importlib.util
import random
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from genesis.lab_camera import Picker
from genesis.lab_controls import Canvas
from genesis.lab_diagnostics import recent_rates
from genesis.lab_field import place_tag
from genesis.lab_layout import Rect, TABS
from genesis.lab_overview import history_cursor, plot_samples
from genesis.lab_style import COLORS, TYPE
from genesis.lab_views import LabViews
from genesis.neural import Recipe, World


def measure(text, style):
    return len(text)*TYPE[style].size*(.48 if style in ("body","body_bold","small","page") else .57)


def labels_at(ui):
    labels = {}
    def record(p, text, x, y, style="body", color="ink", align="left", limit=None, *, cache=True):
        labels[x+p.x, y+p.y] = (str(text), style, color, align)
    with patch.object(Canvas, "text", record):
        ui.draw(None)
    return labels


def click(ui, x, y, button=1):
    ui.pointer("down", (x,y), button)
    return ui.pointer("up", (x,y), button)


class PlatesTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.ui = LabViews(self.world, measure=measure, reduced=False)
        self.ui.draw(None)

    def test_real_replay_plate_data_and_unchanged_digest(self):
        ui, world = self.ui, self.world
        control = World(world.recipe)
        # Equal recipes replay on the same runtime. Populations, poses and even
        # which families survive can differ between Python versions.
        seen = dict.fromkeys(control.cells, 0)
        paths = {i: [i] for i in control.cells}
        children = defaultdict(list)
        births = deque(maxlen=48)
        global_rng = random.getstate()
        ui.key("P")
        for tick in range(1,2401):
            control.step()
            for i in sorted(control.cells.keys() - seen.keys()):
                child = control.cells[i]
                seen[i] = tick
                paths[i] = paths[child.parent] + [i]
                children[child.parent].append(i)
                births.append((tick, child.x, child.y, child.predator))
            world.step()
            self.assertTrue(ui.on_step(world, now_ms=tick*50))
            # Include the final tick even when its batch is empty. Checking the
            # whole run also exercises real, nonempty batches on either runtime.
            expected = [(x, y, 8 + 12 * ((tick-born)*50 / 240), "rust" if hunter else "prey")
                        for born, x, y, hunter in births if (tick-born)*50 < 240]
            self.assertEqual(list(ui.poses.ripple_batch(ui.now)), expected, tick)
            if tick % 200 == 0:
                ui.draw(None)
                self.assertEqual(world.rng.getstate(), control.rng.getstate())
        self.assertEqual(world.digest(), control.digest())
        self.assertEqual(world.samples, control.samples)
        self.assertEqual(random.getstate(), global_rng)
        initial = world.digest(), world.rng.getstate(), random.getstate()
        metrics = control.metrics()
        self.assertEqual(ui.run.frame.metrics, metrics)
        labels = labels_at(ui)
        self.assertEqual(labels[1072,235][0], str(len(control.cells)))
        for key, y in (("prey",342), ("predators",382), ("food",422)):
            self.assertEqual(labels[1416,y][0], str(metrics[key]))
        for x, key in ((1072,"births"), (1192,"deaths"), (1312,"catches")):
            self.assertEqual(labels[x,566][0], f"{metrics[key]:,}")
        self.assertEqual(labels[1416,678][0], str(metrics["generation"]))
        self.assertEqual(labels[1416,714][0], str(metrics["distinct_brains"]))
        self.assertEqual(labels[1416,750][0], f"{metrics['mean_energy']:.2f}")
        self.assertEqual(labels[1416,786][0], f"{metrics['mean_grouping']:.2f} u")
        self.assertEqual(labels[524,111][0], "02:00.00")
        self.assertEqual(labels[644,110][0], "2,400 ticks")
        self.assertEqual(ui.field.marks.keys(), control.cells.keys())
        expected_food = tuple((f.id, f.x, f.y, f.kind) for f in control.food.values())
        self.assertEqual(ui.run.frame.food, expected_food)
        plot = ui.layout.plot
        start, rows, series = plot_samples(ui.run.frame.samples, plot)
        self.assertEqual((start, len(rows)), (0,121))
        self.assertEqual(rows, control.samples)
        for species in ("prey", "predators"):
            for second, (x,y) in enumerate(series[species]):
                self.assertAlmostEqual(x, 272 + 740*second/120)
                self.assertAlmostEqual(y, 920 - 80*control.samples[second][species]/220)
            self.assertEqual(len(series[species]), 121)
        self.assertEqual(history_cursor(rows, plot, plot.x), 0)
        for i in range(120):
            x = plot.x+(i+.5)*plot.w/120
            self.assertEqual(history_cursor(rows, plot, x), 20*i)
            self.assertEqual(history_cursor(rows, plot, x+.01), 20*(i+1))

        ui.key("P")
        self.assertFalse(ui.poses.rings)
        self.assertEqual(ui.run.family.records.keys(), seen.keys())
        for i, first_tick in seen.items():
            self.assertEqual(ui.run.family.records[i].seen, first_tick)
            self.assertEqual(ui.run.family.ancestry(i), paths[i])
            self.assertEqual(ui.run.family.children(i), children[i])
        self.check_replay_lineage(control, paths, children, seen)

        ui.select(None)
        ui.activate("Fit")
        ui.key("N")
        ui.set_focus("seed")
        ui.key("End")
        labels = labels_at(ui)
        seed = control.recipe.seed
        next_seed = str((seed+1) % 2**32)
        self.assertEqual(labels[1402,255], (next_seed,"input","blue","right"))
        self.assertEqual(labels[1400,830][0], f"Seed {seed} → {next_seed}")
        self.assertEqual(ui.draft.values["seed"], next_seed)
        self.assertEqual(ui.run.frame.recipe.seed, seed)
        ui.key("Enter")
        ui.key("Alt+4")
        labels = labels_at(ui)
        self.assertEqual(labels[1072,196][0], "Measured at tick 2,400")
        deaths = metrics["deaths"]
        self.assertEqual(labels[1416,390][0], f"+{control.births:,}")
        self.assertEqual(labels[1416,424][0], f"−{deaths:,}")
        self.assertEqual(labels[1400,474][0], str(len(control.cells)))
        for j, cause in enumerate(("caught", "starved", "age")):
            count = control.deaths[cause]
            self.assertEqual(labels[1294,614+36*j][0], f"{count:,}")
            self.assertEqual(labels[1416,614+36*j][0], f"{count/deaths:.1%}")
        self.assertEqual(labels[1416,839][0], f"{control.collisions:,}")
        dt, rates = recent_rates(ui.run.frame)
        self.assertEqual(dt, 60)
        prior = control.samples[60]
        deltas = {k: metrics[k]-prior[k] for k in ("births","deaths","catches","collisions")}
        deltas["net living"] = len(control.cells)-prior["prey"]-prior["predators"]
        deltas["food"] = metrics["food"] - prior["food"]
        self.assertEqual(list(rates.items()), [(key, (n, n/60)) for key, n in deltas.items()])

        ui.activate("Terrain")
        ui.activate("Centers and spread")
        labels = labels_at(ui)
        for kind in range(3):
            count = sum(f.kind == kind for f in control.food.values())
            self.assertEqual(labels[1416,349+44*kind][0], str(count))
        ui.activate("Research")
        labels = labels_at(ui)
        evidence = control.evidence()
        for y, value in ((310,"120.00 s"), (346,len(control.cells)),
                         (382,len(evidence["brain_samples"])), (418,len(evidence["history"]))):
            self.assertEqual(labels[1416,y][0], str(value))
        self.assertIsNone(ui.research.pending)
        self.assertEqual(initial, (world.digest(), world.rng.getstate(), random.getstate()))

    def check_replay_lineage(self, control, paths, children, seen):
        ui = self.ui
        living = control.cells
        # Prefer a single-child line that fits all six stops, without assuming
        # the illustrated subject or its parent survived this particular replay.
        candidates = [c for c in living.values() if not c.predator and c.parent in living]
        self.assertTrue(candidates)
        cell = max(candidates, key=lambda c: (len(children[c.id]) == 1, len(paths[c.id]) == 5))
        parent = living[cell.parent]
        path, kids = paths[cell.id], children[cell.id]
        ui.select(cell.id)
        ui.key("F")
        ui.key("F")
        labels = labels_at(ui)
        self.assertEqual(ui.camera.zoom, 1.728)
        self.assertEqual(ui.run.subject.seen, seen[cell.id])
        center = ui.camera.world_to_screen(cell.x, cell.y)
        radius = max(5, round(1.25*cell.genome.size*1.728))
        self.assertEqual(ui.field.marks[cell.id], (*center, radius, cell.heading))
        blockers = ui.field.blockers(ui.camera, ui.run.frame)
        _, tag = place_tag(ui.layout.viewport, center, radius+7, 62, blockers)
        self.assertEqual(ui.field.tag, tag)
        self.assertEqual(labels[1072,157][0], f"Prey #{cell.id}")
        self.assertEqual(labels[1416,196][0], f"{cell.age:.2f} s")
        self.assertEqual(labels[1416,300][0], f"{cell.energy:.2f} / 170")
        self.assertEqual(labels[1200,356][0], f"{cell.meals:,}")
        self.assertEqual(labels[1416,356][0], f"{cell.memory:+z.2f}".replace("-", "−"))
        self.assertEqual(labels[1416,454][0], f"VS #{parent.id}")
        traits = (("speed"," u/s"), ("sense"," u"), ("size"," u"), ("fov"," rad"), ("longevity","×"))
        for j, (key, unit) in enumerate(traits):
            delta = getattr(cell.genome, key) - getattr(parent.genome, key)
            places = 3 if key == "longevity" else 2
            self.assertEqual(labels[1296,486+32*j][0], f"{getattr(cell.genome,key):.{places}f}{unit}")
            expected = f"{delta:+z.{places}f}".replace("-", "−")
            self.assertEqual(labels[1416,486+32*j][0], expected)
        dead = [i for i in path[:-1] if i not in living]
        alive = sum(i in living for i in kids)
        if len(dead) == 1 and len(kids) == alive == 1:
            summary = (f"#{dead[0]} died. Parent #{parent.id} and one child,", f"#{kids[0]}, are alive.")
        else:
            summary = (f"Parent #{parent.id} living · {len(kids)} observed children",
                       f"{alive} living · {len(kids)-alive} dead · 0 records pruned")
        self.assertEqual((labels[1072,806][0], labels[1072,830][0]), summary)
        expanded = len(path)+len(kids) > 6 or len(kids) > 1
        self.assertEqual(ui.scroll.overflow, expanded)
        if expanded:
            ui.wheel((1100,400), -2)
            labels = labels_at(ui)
        genome_y = 881 + 56*expanded - ui.scroll.offset
        self.assertLess(genome_y, ui.scroll.clip.bottom)
        self.assertEqual(labels[1072,genome_y][0], cell.genome.fingerprint)
        # Plate 08 must use the very same committed cell and camera as plate 02.
        ui.activate("Network")
        network = labels_at(ui)
        self.assertEqual(ui.field.marks[cell.id], (*center, radius, cell.heading))
        self.assertEqual(network[1416,783][0], cell.genome.fingerprint)
        for values, x, y, pitch in ((cell.hidden,1235,378,50), (cell.output,1357,403,100)):
            for j, value in enumerate(values):
                self.assertEqual(network[x,y+pitch*j][0], f"{value:+z.2f}".replace("-", "−"))
        ui.activate("Lineage")
        ui.draw(None)
        slot = min(len(path)+bool(kids), 6) - 2 - bool(kids)
        click(ui, 1096+59*slot, 728-ui.scroll.offset)
        preview = labels_at(ui)
        self.assertEqual(ui.details[-1][:2], ("Relative",parent.id))
        self.assertEqual(preview[1072,180][0], f"Relative #{parent.id}")
        minutes, seconds = divmod(seen[parent.id]/20, 60)
        self.assertEqual(preview[1416,404][0], f"{int(minutes):02}:{seconds:05.2f}")
        self.assertEqual(ui.run.selected, cell.id)
        ui.activate("Select relative")
        self.assertEqual(ui.run.selected, parent.id)

    def test_six_stops_with_one_dead_ancestor_and_only_southwest_tag_clear(self):
        # A detached plate 02 fixture guarantees the rare summary and exact
        # tag geometry even on a replay with no matching family.
        ui = self.ui
        frame = ui.run.frame
        founder = frame.cells[1]
        positions = [(530,310), (470,310), (530,370), (500,340), (600,400)]
        cells = {i: founder._replace(id=i, parent=1 if i == 101 else i-1, generation=i-100,
                                     x=x, y=y, genome=replace(founder.genome, size=7))
                 for i, (x,y) in enumerate(positions, 101)}
        frame = replace(frame, tick=1, cells=cells, food=(), obstacles=())
        ui.run.frame = frame
        ui.run.family.observe(frame)
        ui.poses.observe(frame, False, 50)
        ui.select(104)
        ui.key("F")
        labels = labels_at(ui)
        self.assertEqual(ui.field.tag, Rect(429,508,62,30))
        self.assertEqual(labels[1072,806][0], "#1 died. Parent #103 and one child,")
        self.assertEqual(labels[1072,830][0], "#105, are alive.")
        self.assertEqual(labels[1072,881][0], cells[104].genome.fingerprint)
        self.assertFalse(ui.scroll.overflow)
        for j, i in enumerate((1, 101, 102, 103, 104, 105)):
            self.assertEqual(labels[1096+59*j,763][0], f"#{i}")
        click(ui, 1273, 728)
        ui.draw(None)
        self.assertEqual(ui.details[-1][:2], ("Relative",103))
        self.assertEqual(ui.run.selected, 104)
        ui.activate("Select relative")
        self.assertEqual(ui.run.selected, 103)

    def test_navigate_pick_zoom_follow_and_inert_letterbox(self):
        ui = self.ui
        ui.select(1)
        ui.key("F")
        location = (ui.camera.zoom,ui.camera.x,ui.camera.y)
        for name in ("Recipe","Diagnostics","Overview","Inspect"):
            ui.activate(name)
            ui.draw(None)
            self.assertEqual((ui.camera.zoom,ui.camera.x,ui.camera.y), location)
            self.assertTrue(ui.following)
        ui.set_focus("Field")
        ui.key("Home")
        self.assertFalse(ui.following)
        ui.resize((1040,680))
        ui.draw(None)
        click(ui,25,220)
        self.assertEqual(ui.run.selected, 1)
        x,y,*_ = ui.field.marks[20]
        click(ui,x,y)
        self.assertEqual(ui.run.selected, 20)
        ui.wheel((300,300), 3)
        ui.pointer("down", (300,300), 3)
        ui.pointer("move", (710,300))
        ui.pointer("up", (710,300), 3)
        self.assertIsNone(ui.drag)
        self.assertLess(ui.camera.x,500)
        ui.key("]")
        self.assertEqual(ui.run.selected, 21)
        ui.key("[")
        self.assertEqual(ui.run.selected, 20)

    def test_all_destinations_retain_the_run_on_both_frames(self):
        titles = ("Field census", "Prey #1", "Next experiment", "Diagnostics",
                  "Terrain", "Local research", "Settings")
        for size, origin in (((1440,960),1072), ((1040,680),672)):
            ui = LabViews(self.world, measure=measure, drawable=size)
            ui.key("N")
            ui.select(1)
            ui.key("F")
            ui.draw(None)
            click(ui, ui.layout.plot.x, ui.layout.plot.y+8)
            location = ui.camera.x, ui.camera.y, ui.camera.zoom
            viewport = ui.layout.viewport
            for index, (name, title) in enumerate(zip(TABS, titles, strict=True), 1):
                with self.subTest(size=size, tab=name):
                    # Reach each destination both from the keyboard and by release.
                    ui.key(f"Alt+{index}")
                    labels = labels_at(ui)
                    self.assertEqual(labels[origin,157][0], title)
                    self.assertEqual(labels[origin,110][0], "SEED 42   /   BALANCED")
                    self.assertEqual(ui.nav.active, name)
                    self.assertEqual([k for k in TABS if ui.targets[k].selected], [name])
                    next_name = TABS[index % len(TABS)]
                    r = ui.layout.mast[next_name]
                    click(ui, r.x+r.w/2, 36)
                    ui.draw(None)
                    self.assertEqual(ui.nav.active, next_name)
                    self.assertEqual(ui.layout.viewport, viewport)
                    self.assertEqual((ui.camera.x, ui.camera.y, ui.camera.zoom), location)
                    self.assertTrue(ui.following)
                    self.assertEqual((ui.run.selected, ui.pinned, ui.cursor), (1, True, 0))
                    self.assertEqual(ui.draft.values["seed"], "43")
                    self.assertEqual(self.world.tick, 0)
            ui.activate("Network")
            labels = labels_at(ui)
            self.assertEqual(ui.nav.active, "Inspect")
            self.assertEqual(labels[origin,302][0], "Neural activity")
            self.assertTrue(ui.targets["Network"].selected)
            ui.key("F1")
            ui.draw(None)
            self.assertEqual(set(ui.targets), {"Guide back", "Back to run"})
            ui.key("Escape")
            ui.draw(None)
            self.assertEqual((ui.focus, ui.run.selected, ui.cursor), ("Network", 1, 0))
            self.assertEqual(ui.key("Ctrl+E"), "Export evidence")
            self.assertIsNone(ui.research.pending)

    def test_press_cancellation_and_region_focus(self):
        ui = self.ui
        ui.pointer("down", (380,36))
        ui.pointer("move", (470,36))
        ui.pointer("up", (380,36))
        self.assertEqual(ui.nav.active, "Overview")
        ui.set_focus("Field")
        for expected in ("Chart", "generation", "Inspect cell", "Overview", "Playback", "Field"):
            ui.key("F6")
            self.assertEqual(ui.focus, expected)
        ui.key("F6", shift=True)
        self.assertEqual(ui.focus, "Playback")
        ui.key("Space")
        ui.draw(None)
        self.assertTrue(ui.running)
        ui.key("Tab")
        self.assertEqual(ui.focus, "1×")  # Disabled Step is skipped.
        ui.key("End")
        self.assertEqual(ui.rate, 4)
        self.assertEqual(self.world.tick, 0)
        ui.key("I")
        ui.draw(None)
        self.assertTrue(ui.hidden)
        ui.key("Alt+5")
        ui.draw(None)
        self.assertFalse(ui.hidden)
        self.assertEqual((ui.nav.active, ui.focus), ("Terrain", "Terrain"))

    def test_device_events_edit_once_and_release_capture_on_focus_loss(self):
        # Feed the pygame boundary device coordinates at 125% without opening a window.
        pg = SimpleNamespace(WINDOWFOCUSLOST=1, TEXTINPUT=2, KEYDOWN=3, MOUSEWHEEL=4,
                             MOUSEMOTION=5, MOUSEBUTTONDOWN=6, MOUSEBUTTONUP=7,
                             KMOD_SHIFT=1, KMOD_CTRL=2, KMOD_ALT=4,
                             key=SimpleNamespace(name=lambda key: key),
                             mouse=SimpleNamespace(get_pos=lambda: (405,440)))
        ui = self.ui
        ui.resize((1300,850), dpi=120)
        ui.draw(None)
        def send(kind, **fields):
            return ui.handle_event(SimpleNamespace(type=kind, **fields))

        with patch.dict("sys.modules", pygame=pg):
            send(pg.KEYDOWN, key="3", mod=pg.KMOD_ALT)
            ui.draw(None)
            self.assertEqual(ui.nav.active, "Recipe")
            for kind in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
                send(kind, pos=(1175,311), button=1, clicks=2)
            self.assertEqual(ui.edit.key, "seed")
            send(pg.KEYDOWN, key="4", mod=0)
            self.assertEqual(ui.draft.values["seed"], "42")
            send(pg.TEXTINPUT, text="4")
            send(pg.KEYDOWN, key="return", mod=0)
            self.assertEqual(ui.draft.values["seed"], "4")
            send(pg.KEYDOWN, key="[2]", mod=0)
            send(pg.KEYDOWN, key="p", mod=0)
            self.assertEqual((ui.rate, ui.running), (2, True))
            send(pg.MOUSEWHEEL, y=1)
            ui.draw(None)
            self.assertEqual(ui.camera.zoom, 1.2)
            send(pg.MOUSEBUTTONDOWN, pos=(405,440), button=3)
            self.assertIsNotNone(ui.drag)
            send(pg.WINDOWFOCUSLOST)
            self.assertIsNone(ui.drag)
            self.assertFalse(ui.running)
            self.assertEqual(ui.notice[0], "Paused while away")
            self.assertEqual((self.world.tick,self.world.recipe.seed), (0,42))

    def test_inspect_and_family_use_the_map_pose_while_legends_glide(self):
        ui = self.ui
        for i, name in ((1,"paddler-reach"), (2,"paddler-sweep"), (3,"paddler"), (91,"hunter")):
            with self.subTest(cell=i):
                ui.select(i)
                with patch.object(Canvas, "glyph", autospec=True) as glyph:
                    ui.draw(None)
                icons = {(args[2],args[3]): args[1] for args, _ in glyph.call_args_list}
                self.assertEqual(icons[14,119], name)
                self.assertEqual(icons[24,656], name)
                self.assertEqual(icons[35,885], "paddler")
                self.assertEqual(icons[35,917], "hunter")

    def test_cycle_skips_losses_and_breaks_ties_by_id(self):
        picker = Picker()
        marks = {8:(9,10,5,0), 5:(11,10,5,0), 7:(10,12,5,0)}
        self.assertEqual(picker.cycle_hits((10,10), 0, marks), 5)
        del marks[8]
        self.assertEqual(picker.cycle_hits((10,10), 100, marks), 7)
        self.assertEqual(picker.cycle_hits((10,10), 601, marks), 5)
        self.assertIsNone(picker.cycle_hits((25,26), 602, marks))

    def test_edit_review_hold_cancel_and_confirm(self):
        ui = self.ui
        ui.key("P")
        ui.key("N")
        ui.draw(None)
        ui.set_focus("seed")
        ui.edit.insert(ui.draft, "49")
        ui.key("P")
        ui.key("Alt+1")
        self.assertTrue(ui.playing)
        self.assertEqual(ui.nav.active,"Recipe")
        ui.key("Escape")
        self.assertEqual(ui.draft.values["seed"],"43")
        ui.key("R")
        ui.draw(None)
        self.assertFalse(ui.running)
        self.assertEqual(ui.focus,"Cancel")
        self.assertEqual(ui.review.recipe, self.world.recipe)
        click(ui,30,100)
        self.assertIsNotNone(ui.review)
        ui.key("Enter")
        self.assertTrue(ui.running)
        ui.draw(None)
        ui.activate("Review draft")
        ui.draw(None)
        self.assertEqual(ui.activate("Export first"),"Export evidence")
        self.assertIsNotNone(ui.review)
        with self.assertRaises(ValueError):
            ui.replace_run(World(Recipe(seed=43)))
        ui.key("Tab")
        ui.key("Tab")
        self.assertEqual(ui.key("Enter"), Recipe(seed=43))
        self.assertIsNone(ui.key("Enter"))
        ui.start_failed()
        ui.draw(None)
        self.assertEqual(ui.run.frame.recipe,Recipe())
        self.assertEqual(ui.focus,"Cancel")
        candidate = World(ui.activate("Retry"))
        ui.replace_run(candidate)
        self.assertEqual((ui.run_id,ui.nav.active,ui.rate,ui.playing), (1,"Overview",1,False))
        self.assertEqual(ui.draft.diff(candidate.recipe),{})
        self.assertIsNone(ui.run.selected)
        self.assertEqual(self.world.recipe.seed,42)

    def test_compact_validation_and_keyboard_reveal(self):
        ui = self.ui
        ui.resize((1040,680))
        ui.activate("Recipe")
        ui.draw(None)
        ui.set_focus("seed")
        ui.edit.insert(ui.draft,"-1")
        ui.draw(None)
        self.assertEqual(ui.scroll.thumb.h,243)
        self.assertEqual(ui.targets["prey"].rect.y,72+225+36)
        self.assertFalse(ui.targets["Review draft"].enabled)
        self.assertFalse(ui.targets["Next seed"].enabled)
        self.assertTrue(ui.targets["Defaults"].enabled)
        self.assertEqual(ui.targets["Repeat run"].visible, Rect(672,616,144,40))
        self.assertIsNone(ui.targets["strategy"].visible)
        ui.key("Escape")
        ui.draw(None)
        ui.set_focus("strategy")
        ui.draw(None)
        self.assertEqual(ui.targets["strategy"].visible.h,40)
        ui.key("Enter")
        ui.draw(None)
        ui.key("Down")
        ui.key("Escape")
        self.assertEqual(ui.draft.values["strategy"],"balanced")
        ui.draw(None)
        ui.key("Enter")
        ui.draw(None)
        ui.key("Down")
        ui.key("Enter")
        self.assertEqual(ui.draft.values["strategy"],"cautious")
        ui.draw(None)
        ui.wheel((680,260),-2)
        offset = ui.scroll.offset
        ui.activate("Overview")
        ui.draw(None)
        ui.activate("Recipe")
        ui.draw(None)
        self.assertEqual(ui.scroll.offset,offset)
        self.assertEqual(ui.camera.zoom,1)

    def test_edit_pointer_and_keyboard_selection_without_system_clipboard(self):
        ui = self.ui
        copied = []
        ui.copy_text = copied.append
        ui.paste_text = lambda: "4294967295"
        ui.activate("Recipe")
        ui.draw(None, now_ms=500)
        click(ui,1398,247)
        self.assertEqual(ui.edit.selection, [2,2])
        ui.draw(None, now_ms=600)
        click(ui,1398,247)
        self.assertEqual(ui.edit.selection, [0,2])
        ui.key("Ctrl+X")
        self.assertEqual(copied, ["42"])
        self.assertEqual(ui.draft.values["seed"], "")
        ui.key("Ctrl+V")
        ui.key("Home", shift=True)
        self.assertEqual(ui.edit.selection, [0,10])
        ui.key("Tab")
        self.assertEqual(ui.edit.key, "prey")
        self.assertEqual(ui.draft.validate().seed, 4294967295)
        ui.key("Escape")
        ui.activate("Next seed")
        self.assertEqual(ui.draft.values["seed"], "0")
        self.assertEqual(self.world.recipe.seed,42)

    def test_narrow_menus_modal_capture_and_dpi(self):
        ui = self.ui
        ui.resize((900,600), dpi=144)
        ui.draw(None)
        self.assertEqual(ui.layout.logical((120,24)), (80,16))
        click(ui,128,36)
        ui.draw(None)
        self.assertEqual(len(ui.targets),7)
        click(ui,100,160)
        ui.draw(None)
        self.assertEqual(ui.nav.active,"Recipe")
        self.assertTrue(ui.nav.overlay_open)
        self.assertIsNone(ui.hit((211,294)))
        ui.key("Escape")
        ui.draw(None)
        self.assertFalse(ui.nav.overlay_open)
        click(ui,514,378)
        ui.draw(None)
        self.assertEqual(list(ui.targets), ["Chart"])
        ui.key("Escape")
        self.assertFalse(ui.blocking)

    def test_resize_with_open_selector_and_focused_edit(self):
        ui = self.ui
        ui.activate("Recipe")
        ui.draw(None)
        ui.activate("strategy")
        ui.draw(None)
        ui.resize((600,400))
        ui.draw(None)
        self.assertTrue(ui.nav.overlay_open)
        self.assertEqual(ui.focus, "balanced")
        self.assertTrue(all(t.visible for t in ui.targets.values()))
        ui.key("Escape")
        ui.draw(None)
        ui.set_focus("pressure")
        ui.draw(None)
        self.assertEqual(ui.targets["pressure"].visible.h, 40)
        ui.resize((1440,960))
        ui.draw(None)
        self.assertEqual(ui.edit.key, "pressure")
        self.assertEqual(ui.targets["pressure"].visible.h, 40)

    def test_cancel_review_after_resize_restores_the_visible_invoker(self):
        ui = self.ui
        ui.key("N")
        ui.draw(None)
        click(ui, 1320, 916)
        ui.draw(None)
        self.assertEqual(ui.focus, "Cancel")
        ui.resize((600,400))
        ui.draw(None)
        ui.key("Escape")
        ui.draw(None)
        self.assertEqual(ui.focus, "Review draft")
        self.assertTrue(ui.nav.overlay_open)
        self.assertEqual(ui.targets[ui.focus].visible, Rect(388,336,188,40))
        self.assertEqual(ui.draft.values["seed"], "43")
        self.assertEqual(self.world.tick, 0)

    def test_narrow_keyboard_skips_covered_controls_and_restores_history(self):
        ui = self.ui
        ui.resize((600,400))
        ui.activate("Recipe")
        ui.draw(None)
        ui.set_focus("Field")
        ui.key("F6")
        self.assertEqual(ui.focus, "seed")  # History is behind the sheet.
        ui.key("Escape")
        ui.key("Escape")
        ui.draw(None)
        self.assertEqual(ui.focus, "Field")
        ui.key("F6")
        self.assertEqual(ui.focus, "History")
        ui.key("Enter")
        ui.draw(None)
        self.assertTrue(ui.history_open)
        ui.resize((1440,960))
        ui.draw(None)
        self.assertFalse(ui.blocking)
        self.assertEqual(ui.focus, "Chart")
        self.assertEqual(ui.targets[ui.focus].visible, ui.layout.plot)

    def test_chart_pin_and_disabled_step_no_implicit_world_step(self):
        ui = self.ui
        self.assertEqual(ui.key("."), "Step")
        self.assertIsNone(ui.key(".",repeat=True))
        self.assertEqual(self.world.tick,0)
        ui.key("P")
        ui.draw(None)
        self.assertIsNone(click(ui,160,100))
        for _ in range(20):
            self.world.step()
            ui.on_step(self.world)
        ui.draw(None)
        click(ui,272,843)
        self.assertTrue(ui.pinned)
        self.assertEqual(ui.cursor,0)
        ui.key("Right")
        self.assertEqual(ui.cursor,20)
        ui.key("Escape")
        self.assertIsNone(ui.cursor)
        self.assertEqual(self.world.tick,20)

    def test_rolling_chart_expires_only_the_departing_pin_and_retains_founders(self):
        ui = self.ui
        founders = self.world.samples[0]
        # Synthetic sample timestamps exercise the 3,600-row retention boundary
        # without changing the real World or stepping through an hour.
        source = SimpleNamespace(**vars(self.world))
        source.samples = [dict(founders, tick=t*20, seconds=t) for t in range(3600)]
        source.tick = source.samples[-1]["tick"]
        ui.on_step(source)
        ui.draw(None)
        click(ui, 272, 850)
        self.assertTrue(ui.pinned)
        self.assertEqual(ui.cursor, 3479*20)
        source.tick += 20
        source.samples = source.samples[1:]+[dict(founders, tick=source.tick, seconds=3600)]
        ui.on_step(source)
        self.assertFalse(ui.pinned)
        self.assertIsNone(ui.cursor)
        self.assertEqual(ui.notice[0], "Sample left the chart.")
        self.assertEqual(ui.run.at_tick(0), founders)
        start, rows, series = plot_samples(ui.run.frame.samples, ui.layout.plot)
        self.assertEqual((start,len(rows),rows[-1]["tick"]), (3480,121,72000))
        self.assertEqual(series["prey"][-1][0], ui.layout.plot.right)

    def test_terminal_census_distinguishes_unseeded_missing_and_measured_zero(self):
        world = World(Recipe(prey=20, predators=0))
        ui = LabViews(world, measure=measure, playing=True)
        for i, cell in world.cells.items():
            if i != 1:
                cell.energy = 0
        world.step()
        ui.on_step(world)
        labels = labels_at(ui)
        self.assertEqual(labels[1110,382][0], "Predators · none seeded")
        self.assertEqual(labels[1416,786][0], "150.00 u")
        self.assertTrue(ui.running)
        world.cells[1].energy = 0
        world.step()
        ui.on_step(world)
        labels = labels_at(ui)
        self.assertEqual(labels[432,110][0], "Ended")
        self.assertEqual(labels[1110,342][0], "Prey · extinct")
        self.assertEqual([labels[1416,y][0] for y in (678,714,750,786)], ["—","0","—","—"])
        self.assertEqual(ui.notice[0], "Run ended · no living cells")
        for key in ("Playback", "Step", "1×", "2×", "4×"):
            self.assertFalse(ui.targets[key].enabled)
        self.assertTrue(ui.targets["Repeat run"].enabled)
        self.assertIsNone(ui.key("."))
        ui.key("P")
        self.assertFalse(ui.running)
        self.assertEqual(ui.key("Ctrl+E"), "Export evidence")
        self.assertEqual((world.tick, len(world.samples)), (2,1))

    def test_selected_death_retains_last_reading_and_stops_follow(self):
        ui = self.ui
        ui.select(1)
        ui.key("F")
        self.world.cells[1].energy = 0
        self.world.step()
        ui.on_step(self.world)
        self.assertFalse(ui.run.subject.alive)
        self.assertFalse(ui.following)
        self.assertEqual(ui.run.last.energy,92)
        self.assertEqual(ui.run.subject.event,0)
        ui.draw(None)
        self.assertIsNone(ui.field.tag)
        self.assertFalse(ui.targets["Follow"].enabled)
        ui.key("]")
        self.assertNotEqual(ui.run.selected,1)
        self.assertTrue(ui.run.subject.alive)

    def test_failed_observation_holds_and_retries(self):
        ui = self.ui
        ui.key("P")
        self.world.step()
        with patch.object(self.world, "metrics", side_effect=RuntimeError):
            self.assertFalse(ui.on_step(self.world))
        self.assertFalse(ui.playing)
        self.assertEqual(ui.run.frame.tick,0)
        ui.draw(None)
        self.assertEqual(ui.activate("Retry read"), "Retry read")
        self.assertTrue(ui.on_step(self.world))
        self.assertEqual(ui.run.frame.tick,1)


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame not installed")
class NativeViews(unittest.TestCase):
    def test_pygame_offscreen_draw_and_isolation(self):
        import pygame
        from genesis.lab_field import invalidate
        self.addCleanup(invalidate)
        world = World()
        before = world.digest(), world.rng.getstate()
        ui = LabViews(world)
        for size, dpi in (((1440,960),96), ((1300,850),120), ((900,600),144)):
            surface = pygame.Surface(size)
            ui.resize(size,dpi=dpi)
            for key in ("Overview","Inspect","Inspect cell","Recipe","Next seed","Review draft",
                        "Cancel","Diagnostics","Recent rates","Deaths","Population means","Back"):
                ui.activate(key)
                ui.draw(surface)
                # The genesis mark at logical (44,36) anchors the frame. A full-screen
                # modal (review comparison / help) can cover the masthead in small
                # viewports, so the anchor is asserted only when no such modal is open.
                if ui.review is None and not ui.help_open:
                    self.assertEqual(surface.get_at(ui.layout.device((44,36))),pygame.Color(COLORS["rust"]))
                self.assertEqual(surface.get_clip(),surface.get_rect())
        self.assertEqual(before,(world.digest(),world.rng.getstate()))

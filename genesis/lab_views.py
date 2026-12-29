"""Navigable Littoral plates 01–10 for a pygame host.

Attach at tick zero. The owner calls on_step after EACH completed tick, pumps
handle_event and calls draw(surface, now_ms=...). It owns the clock, World and
external actions. A returned Recipe means explicit Start paused. Build it before
calling replace_run, or call start_failed. No handler steps or mutates a World.

Pass prefs=DisplayPrefs() or a loaded record for interactive first launch.
Without prefs this attaches directly, including for smoke and run replacement.
If launch construction failed, pass None and launch_recipe, then handle the
Retry and Close commands in the owner and attach again on success.

An optional analyze(evidence) adapter returns a research_ai.Report. It runs only
on the request worker. Poll via draw or poll_research while idle, and call
close_research on final close. Export evidence remains a host command.
"""
from contextlib import contextmanager
from dataclasses import replace

from . import lab_camera, lab_diagnostics, lab_field, lab_inspect, lab_overview, lab_recipe
from . import lab_network, lab_research, lab_settings, lab_terrain
from .lab_controls import Canvas, icon
from .lab_guide import Guide
from .lab_input import ViewInput
from .lab_layout import Layout, PINNED_END, Rect, ScrollRegion, TABS, TARGET, WindowFrame
from .lab_navigation import Navigation, draw_ground, draw_mast
from .lab_observer import RunView, clock
from .neural import Recipe
from .lab_style import MOTION, RADII, TYPE, text_width


class LabViews(ViewInput):
    def __init__(self, world, *, drawable=TARGET, dpi=96, ui_scale=100,
                 playing=False, reduced=None, measure=None, copy_text=None, paste_text=None,
                 prefs=None, save_prefs=None, window=None, window_mode=None, launch_recipe=None,
                 analyze=None):
        if world is None and launch_recipe is None:
            raise ValueError("Expected a World or the launch recipe after preparation failed")
        self.run = RunView.capture(world) if world is not None else None
        self.nav = Navigation()
        self.draft = lab_recipe.Draft.from_recipe(world.recipe if self.run else launch_recipe)
        self.run_id = 0
        self.research = lab_research.RequestState(analyze)
        self._evidence = world.evidence if self.run else None
        self.poses = lab_field.PoseBuffer(self.run.frame) if self.run else None
        self.field = lab_field.FieldPainter()
        self.picker = lab_camera.Picker()
        self.failures = lab_diagnostics.reconcile(self.run.frame) if self.run else ()
        self.failed = self.following = self.history_open = self.pinned = False
        self.playing = bool(playing and self.run and world.cells and not self.failures)
        self.rate = 1
        self.window = window or WindowFrame(Rect(0,0,*drawable), 0)
        self.window_mode = window_mode
        self.fullscreen_failed = self.session_only = self.hidden = self.help_open = False
        self.guide = None
        self.prefs = prefs or lab_settings.DisplayPrefs(guide_seen=True, scale=ui_scale)
        if reduced is not None:
            self.prefs = replace(self.prefs, motion="reduce" if reduced else "standard")
        self.save_prefs = save_prefs
        self.prefs.apply(self)
        self.now = self.hover_at = 0
        self.last_draw = self.step_at = self.cursor = self.notice = self.notice_caller = None
        self.focus, self.keyboard = "Field", False
        self.diagnostic = "Totals"
        self.inspect_tab = "Lineage"
        self.details = []
        self.return_focus = self.review = self.menu = self.edit = None
        self.pressed = self.drag = self.hover = self.hover_cell = self.last_click = None
        self.hover_rock = None
        self.pointer_at = (0, 0)
        self.targets = {}
        self.scroll = None
        self.reveal_row = None
        self.offsets = {}
        self.copy_text, self.paste_text = copy_text, paste_text
        self._measure = measure
        self.resize(drawable, dpi=dpi, ui_scale=self.prefs.scale)
        if not self.run or (not self.prefs.guide_seen and self.run.frame.tick == 0):
            self.playing = False
            Guide.open(self, first=True)

    @property
    def ripples(self):
        return self.prefs.ripples and not self.reduced

    @property
    def blocking(self):
        return self.review is not None or self.history_open or self.guide is not None or self.help_open

    @property
    def running(self):
        """A blocking measurement or confirmation holds the host's tick budget."""
        return self.playing and not self.blocking

    def measure(self, text, style):
        if self._measure:
            return self._measure(text, style)
        return text_width(text, TYPE[style], scale=self.layout.scale)

    def _viewport(self, layout):
        if self.hidden:
            return replace(layout, viewport=Rect(0,0,layout.width,layout.height))
        return layout

    def hold_focus(self):
        target = self.targets.get(self.focus)
        row = None
        if target and target.region == "body" and self.scroll:
            row = (target.rect.y-self.scroll.clip.y+self.scroll.offset, target.rect.h)
        return self.focus, bool(target and target.region in ("header", "body", "footer")), row

    def restore_focus(self, held):
        """A held control may have moved to a narrow sheet or a compact mast."""
        caller, sheet, self.reveal_row = held
        if self.layout.narrow and caller in TABS:
            caller = "Section"
        elif not self.layout.narrow and caller in ("Section", "Field/Sheet"):
            caller = self.nav.active
        elif caller in lab_settings.SCALE_KEYS:
            caller = f"{self.layout.ui_scale}%"
        if sheet and self.layout.narrow:
            self.nav.overlay_open = True
        self.focus = caller
        self.reveal_focus = True

    def resize(self, drawable, *, dpi=None, ui_scale=None, windowed=None, monitor=None):
        """The host may include the windowed client position and monitor on moves."""
        dpi = dpi if dpi is not None else self.dpi
        ui_scale = ui_scale if ui_scale is not None else self.ui_scale
        if self.prefs.scale != ui_scale:
            self.prefs = replace(self.prefs, scale=ui_scale)
        saved = self.window.windowed
        self.window = self.window.resized(windowed or (saved.x,saved.y,*drawable),
                                          self.window.monitor if monitor is None else monitor)
        self.drawable, self.dpi, self.ui_scale = drawable, dpi, ui_scale
        layout = self._viewport(Layout.measure(drawable, dpi=dpi, ui_scale=ui_scale))
        if hasattr(self, "layout"):
            if layout.scale != self.layout.scale:
                lab_field.invalidate()
                lab_overview._traces.cache_clear()
            if self.menu == "Section" and not layout.narrow:
                self.dismiss_menu()
            if self.history_open and layout.history.h == 144:
                self.escape()
            if self.focus == "History" and not layout.history_button:
                self.focus = "Chart"
            elif self.focus == "Chart" and layout.history_button and not self.history_open:
                self.focus = "History"
            focused = self.targets.get(self.focus)
            if focused and focused.region == "body" and not self.blocking:
                self.reveal_row = self.hold_focus()[2]
            if layout.narrow and not self.layout.narrow:
                self.nav.overlay_open = bool(self.menu == "strategy" or self.edit or self.details or
                    self.focus in lab_settings.SCALE_KEYS or
                    (focused and focused.region in ("header", "body", "footer")))
                if self.focus in TABS:
                    self.focus = "Section"
            elif not layout.narrow and self.focus in ("Section", "Field/Sheet"):
                self.focus = self.nav.active
            if self.focus in lab_settings.SCALE_KEYS:
                self.focus = f"{layout.ui_scale}%"
            self.camera.resize(layout.viewport)
        else:
            self.camera = layout.fit_camera()
        self.layout = layout
        self.drag = self.pressed = None
        self.reveal_focus = True

    def replace_run(self, candidate):
        """Accept a successfully constructed, confirmed tick-zero candidate."""
        if (not self.review or not self.review.confirmed or candidate.tick
                or candidate.recipe != self.review.recipe):
            raise ValueError("Expected the reviewed recipe at tick 0")
        new = type(self)(candidate, drawable=self.drawable, dpi=self.dpi,
                         prefs=self.prefs, save_prefs=self.save_prefs, measure=self._measure,
                         window=self.window, window_mode=self.window_mode,
                         copy_text=self.copy_text, paste_text=self.paste_text)
        new.run_id = self.run_id+1
        self.research.discard()
        new.research = self.research
        new.now = self.now
        new.session_only = self.session_only
        new.field.grid, new.field.contours = self.field.grid, self.field.contours
        new.field.spread = self.field.spread
        new.notify(f"Seed {candidate.recipe.seed} ready · paused")
        lab_field.invalidate()
        lab_overview._traces.cache_clear()
        self.__dict__.update(vars(new))

    def start_failed(self):
        self.review.error = True
        self.review.confirmed = False
        self.focus = "Cancel"

    def notify(self, text):
        if self.focus == "Review" and text != lab_research.READY:
            self.focus = "Dismiss"
        self.notice = text, self.now+5000

    def dismiss_notice(self):
        if self.notice_caller and self.focus in ("Review", "Dismiss"):
            self.restore_focus(self.notice_caller)
        self.notice = self.notice_caller = None

    def poll_research(self):
        result = self.research.accept(self.run_id)
        if result:
            if result != lab_research.IGNORED:
                self.offsets.pop(lab_research.PAGE, None)
            if result in (lab_research.IGNORED, lab_research.READY):
                self.notify(result)
        return result

    def close_research(self):
        self.research.discard(close=True)

    def pause(self):
        self.playing = False
        self.poses.commit()

    def on_step(self, world, *, now_ms=None, single=False):
        if now_ms is not None:
            self.now = now_ms
        old = self.run.frame
        try:
            _, losses = self.run.on_step(world)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, RuntimeError):
            self.failed = True
            self.pause()
            return False
        self.failed = False
        frame = self.run.frame
        self.failures = lab_diagnostics.reconcile(frame)
        if self.failures or not frame.cells or single:
            self.pause()
        if frame.tick == old.tick:
            return True
        self.poses.observe(frame, self.running and not self.reduced, self.now)
        if not self.ripples:
            self.poses.rings.clear()
        if single:
            self.step_at = self.now
            if self.following and self.run.selected in frame.cells:
                c = frame.cells[self.run.selected]
                lab_camera.center(self.camera, c.x, c.y)
        if self.run.selected in losses:
            r = self.run.subject
            cause = r.cause or "Cause unavailable"
            self.notify(f"#{r.id} died · {cause}" + (" · Follow stopped" if self.following else ""))
            self.following = False
        if not frame.cells:
            self.notify("Run ended · no living cells")
        else:
            for key in ("prey", "predators"):
                if old.metrics[key] and not frame.metrics[key]:
                    self.notify(f"{key.title()} extinct")
        if self.cursor is not None and frame.samples and self.cursor < frame.samples[0]["tick"]:
            if self.pinned:
                self.notify("Sample left the chart.")
            self.cursor, self.pinned = None, False
        if old.events != frame.events:
            key = ("Diagnostics", "Deaths")
            offset, expired = lab_diagnostics.anchor_deaths(
                lab_diagnostics.death_rows(old), lab_diagnostics.death_rows(frame), self.offsets.get(key, 0))
            self.offsets[key] = offset
            if expired:
                self.notify("Earlier events expired")
        return True

    def select(self, i, *, recenter=True):
        old = self.run.selected
        if not self.run.select(i):
            return
        if i != old:
            self.following = False
            self.nav.new_subject()
            self.details.clear()
            self.inspect_tab = "Lineage"
            for subtab in ("Lineage", "Network"):
                self.offsets.pop(("Inspect", subtab), None)
        if i is not None:
            if self.hidden:
                lab_settings.set_chrome(self, True)
            self.destination("Inspect")
            c = self.run.last
            if recenter and not self.layout.viewport.contains(self.camera.world_to_screen(c.x, c.y)):
                lab_camera.center(self.camera, c.x, c.y)

    def destination(self, name):
        self.finish_edit()
        if self.hidden:
            lab_settings.set_chrome(self, True)
        if name != self.nav.active:
            self.details.clear()
        self.nav.select(name, self.layout)
        self.focus = "Section" if self.layout.narrow else name

    def open_detail(self, name, value=None):
        self.details.append((name, value, self.focus))
        self.offsets.pop(self.page_key, None)
        self.focus = "Back"

    @property
    def page_key(self):
        if self.details:
            return self.details[-1][:2]
        if self.nav.active == "Inspect":
            return ("Inspect", self.inspect_tab)
        if self.nav.active == "Research":
            return lab_research.PAGE
        return (self.nav.active, self.diagnostic if self.nav.active == "Diagnostics" else "Lineage")

    def dismiss_menu(self):
        self.focus, self.menu = self.menu, None
        self.nav.menu_index = None
        self.pressed = None

    def escape(self):
        if self.guide:
            return self.guide.dismiss(self, "Escape")
        if self.help_open:
            self.help_open = False
            self.restore_focus(self.return_focus)
            self.last_draw = self.pressed = self.scroll = None
            self.targets = {}
        elif self.menu:
            self.dismiss_menu()
        elif self.blocking:
            self.review = None
            self.history_open = False
            self.restore_focus(self.return_focus)
            self.pressed = None
        elif self.edit:
            self.finish_edit(restore=True)
        elif self.focus in ("Review", "Dismiss") and self.notice:
            self.dismiss_notice()
        elif self.cursor is not None:
            self.cursor, self.pinned = None, False
        elif self.hidden:
            lab_settings.set_chrome(self, True)
        elif self.details:
            self.focus = self.details.pop()[2]
        elif self.layout.narrow and self.nav.overlay_open:
            self.focus = self.nav.key("Escape", self.layout)
        elif self.following:
            self.following = False
        elif self.run.selected is not None:
            self.select(None)
        elif self.nav.active != "Overview":
            self.destination("Overview")

    def activate(self, key):
        if self.guide:
            return self.guide.dismiss(self, "Back to run" if key == "Guide back" else key)
        if self.help_open:
            if key == "Done":
                self.escape()
            return
        if self.menu:
            menu = self.menu
            self.dismiss_menu()
            if menu == "strategy":
                if key in lab_recipe.STRATEGIES:
                    self.draft.set_value("strategy", key)
                return
            if key not in TABS:
                return
        if self.review:
            if key == "Cancel":
                self.escape()
            elif key == "Export first":
                return "Export evidence"
            elif key == ("Retry" if self.review.error else "Start paused"):
                try:
                    return self.review.confirm_start()
                except ValueError:
                    self.start_failed()
            return
        if self.history_open:
            return
        if key in TABS:
            self.destination(key)
        elif key == "Review" and self.research.report:
            self.notice = self.notice_caller = None
            self.destination("Research")
        elif key in ("Analyze ecosystem", "Analyze again", "Retry") and self.nav.active == "Research":
            state = self.research
            expected = "Retry" if state.error else "Analyze again" if state.report else "Analyze ecosystem"
            if key != expected or state.pending or state.closed or self.failed:
                return
            if self.notice and self.notice[0] == lab_research.READY:
                self.notice = None
            self.offsets.pop(self.page_key, None)
            self.focus = "Section" if self.layout.narrow else "Research"
            state.begin(self.run_id, self.run.frame, self._evidence, self.now)
        elif key in ("Export evidence", "Retry read"):
            return key
        elif key in ("Guide", "Open guide"):
            Guide.open(self)
        elif key == "Keyboard shortcuts":
            self.return_focus, self.focus = self.hold_focus(), "help:Global"
            self.help_open, self.help_offset = True, 0
            self.targets = {}
            self.scroll = self.pressed = self.drag = self.hover = self.hover_cell = None
        elif key in lab_settings.SCALE_KEYS:
            scale = int(key[:-1])
            if scale in self.layout.allowed_scales:
                self.focus = key
                lab_settings.change_preferences(self, scale=scale)
        elif key == "Reduce motion":
            lab_settings.change_preferences(self, motion="standard" if self.reduced else "reduce")
        elif key == "Birth ripples" and not self.reduced:
            lab_settings.change_preferences(self, ripples=not self.ripples)
        elif key == "Fullscreen":
            lab_settings.set_fullscreen(self)
        elif key in ("Hide interface", "Show interface"):
            lab_settings.set_chrome(self, key == "Show interface")
        elif key in lab_terrain.LAYERS:
            lab_terrain.set_layer(self.field, key)
        elif key == "Rocks":
            self.open_detail(key)
        elif key in ("Lineage", "Network") and self.run.subject:
            self.destination("Inspect")
            self.inspect_tab = key
            self.focus = key
            self.details.clear()
        elif key == lab_network.BROWSE and self.run.subject:
            self.open_detail("Weights")
        elif key.startswith("weight:") and self.run.subject:
            self.open_detail("Weight", int(key.split(":")[1]))
        elif key == "Section":
            self.nav.activate(key, self.layout)
            self.menu, self.focus = key, self.nav.active
        elif key == "Field/Sheet":
            self.nav.activate(key, self.layout)
            self.focus = key if self.nav.overlay_open else "Field"
        elif key == "History":
            self.history_open = True
            self.return_focus, self.focus = self.hold_focus(), "Chart"
        elif key == "Playback" and self.run.frame.cells and not (self.failed or self.failures):
            if self.playing:
                self.pause()
            else:
                self.poses.commit()
                self.playing = True
        elif key == "Step" and not self.playing and self.run.frame.cells and not (self.failed or self.failures):
            return "Step"
        elif key in ("1×", "2×", "4×") and self.run.frame.cells:
            self.rate = int(key[0])
            self.poses.previous = self.poses.current
        elif key in ("Fit", "Zoom in", "Zoom out"):
            self.following = False
            if key == "Fit":
                self.camera.fit()
            else:
                v = self.layout.viewport
                self.camera.zoom_at((v.x+v.w/2, v.y+v.h/2), 1 if key == "Zoom in" else -1)
        elif key == "Follow" and self.run.selected in self.run.frame.cells:
            self.following = not self.following
            if self.following:
                c = self.run.last
                lab_camera.follow(self.camera, (c.x, c.y), 0, engage=True)
        elif key == "Inspect cell":
            if self.run.subject:
                self.destination("Inspect")
            elif self.run.frame.cells:
                self.select(min(self.run.frame.cells))
        elif key in ("Previous cell", "Next cell") and self.run.frame.cells:
            direction = 1 if key == "Next cell" else -1
            self.select(lab_inspect.change_subject(self.run.frame.cells, self.run.selected, direction))
            self.focus = key
        elif key == "View diagnostics":
            self.destination("Diagnostics")
        elif key in lab_diagnostics.TABS:
            self.diagnostic = key
        elif key == "Population means":
            self.open_detail(key)
        elif key == "Back" and self.details:
            self.focus = self.details.pop()[2]
        elif key.startswith(("relative:", "death:")):
            self.open_detail("Relative", int(key.split(":")[1]))
        elif key in ("Family list", "Child group"):
            self.open_detail("Family list", "Children" if key == "Child group" else "Ancestors")
        elif key in ("Ancestors", "Children"):
            name, _, caller = self.details[-1]
            self.details[-1] = name, key, caller
        elif key in ("Select relative", "Follow relative"):
            i = self.details[-1][1]
            if i in self.run.frame.cells:
                self.details.clear()
                self.following = False
                self.select(i)
                if key == "Follow relative":
                    self.activate("Follow")
        elif key in lab_recipe.FIELDS:
            self.set_focus(key)
        elif key == "strategy":
            self.menu, self.focus = key, self.draft.values[key]
        elif key == "Next seed":
            self.draft.increment_seed()
        elif key == "Defaults":
            self.draft = lab_recipe.Draft.from_recipe(Recipe())
        elif key in ("Review draft", "Repeat run", "Review proposal"):
            self.finish_edit()
            active = self.run.frame.recipe
            repeat = key == "Repeat run"
            proposal = key == "Review proposal"
            if proposal and (not self.research.report or self.nav.active != "Research"):
                return
            try:
                draft = self.draft.validate()
            except ValueError:
                draft = None
                if not (repeat or proposal):
                    errors = self.draft.errors(review=True)
                    self.draft.rejected = not errors
                    self.draft.blurred.update(errors)
                    self.set_focus(next(iter(errors), "seed"))
                    return
            if key == "Review draft" and draft == active:
                return
            candidate = self.research.report.recipe if proposal else active if repeat else draft
            self.review = lab_recipe.Review(candidate, repeat, active != draft)
            self.return_focus, self.focus = self.hold_focus(), "Cancel"
        elif key == "Dismiss":
            self.dismiss_notice()

    def set_scroll(self, region):
        if self.guide:
            self.guide.offset = region.offset
        elif self.help_open:
            self.help_offset = region.offset
        elif self.review:
            self.review.offset = region.offset
        else:
            self.offsets[self.page_key] = region.offset
            if not self.details:
                self.nav.offsets[self.nav.active] = region.offset
        self.scroll = region

    @staticmethod
    def panel(p, r):
        p.box((r.x+4, r.y+4, r.w, r.h), "wash", radius=RADII["dialog"])
        p.box(r, "sheet", radius=RADII["dialog"])
        p.box(r, "edge", 1, RADII["dialog"])

    @staticmethod
    def scrollbar(p, region):
        if region.overflow:
            with p.local(-p.x, -p.y):
                p.box(region.track, "wash", radius=2)
                p.box(region.thumb, "edge", radius=3)

    @contextmanager
    def body(self, p, title, end=PINNED_END, *, lineage=False, detail=False, pinned=None):
        """Shared fixed header, clipped/scrollable local body and fixed action row."""
        sheet = self.layout.sheet(self.nav.active, content_end=end, pinned=pinned,
                                  lineage=lineage, offset=self.offsets.get(self.page_key, 0))
        region = sheet.body
        if detail:
            clip = region.clip
            height = clip.h-20
            if title == "Family list":
                height = min(height, 60+8*44)
            region = ScrollRegion.layout(Rect(clip.x, clip.y+20, clip.w, height),
                                         region.content-20, self.offsets.get(self.page_key, 0))
            p.button("Back", (0,20,88,40), "Back")
            p.text(title, 0, 108, "page")
        else:
            r = self.run.frame.recipe
            p.text(f"SEED {r.seed}   /   {r.strategy.upper()}", 0, 38, "kicker", "blue", limit=344)
            p.text(title, 0, 85, "page")
        # Reveal the invoking row before the first paint after a resize or hold.
        if self.reveal_focus and self.reveal_row and not self.blocking:
            region = region.reveal(*self.reveal_row)
        self.scroll = region
        self.offsets[self.page_key] = region.offset
        if not detail:
            self.nav.offsets[self.nav.active] = region.offset
        bounds = region.clip
        # At rest the engraving extends into the clear space right of the title.
        extra = 36 if self.nav.active == "Overview" and not region.offset else 0
        clip = Rect(bounds.x-8, bounds.y-extra, bounds.w+16, bounds.h+extra)
        with p.local(y=-region.offset, clip=clip, region="body"):
            yield
        self.scrollbar(p, region)
        if sheet.footer_rule:
            p.rule(sheet.footer_rule-p.y)
        self.footer = sheet.actions.y-p.y if sheet.actions else None
        p.region = "footer"

    def draw_sheet(self, p):
        sheet = self.layout.sheet(self.nav.active)
        p.box(sheet.bounds, "sheet")
        p.box((sheet.bounds.x, sheet.bounds.y, 1, sheet.bounds.h), "edge")
        with p.local(*sheet.origin, region="header"):
            if self.failed:
                with self.body(p, self.nav.active):
                    p.text("Observation unavailable", 0, 148, "section", "rust")
                    p.button("Retry read", (0,172,344,40), "Retry read")
            elif self.details:
                page, value, _ = self.details[-1]
                if page == "Population means":
                    lab_diagnostics.draw_means(p)
                elif page == "Relative":
                    lab_inspect.draw_relative(p, value)
                elif page == "Rocks":
                    lab_terrain.draw_rocks(p)
                elif page == "Weights":
                    lab_network.draw_weights(p)
                elif page == "Weight":
                    lab_network.draw_weight(p, value)
                else:
                    lab_inspect.draw_family_list(p, value)
            else:
                pages = {"Overview": lab_overview.draw_census, "Inspect": lab_inspect.inspect_cell,
                         "Recipe": lab_recipe.draw_recipe, "Diagnostics": lab_diagnostics.draw_diagnostics,
                         "Terrain": lab_terrain.draw_terrain, "Research": lab_research.draw_research,
                         "Settings": lab_settings.draw_settings}
                pages[self.nav.active](p)

    def draw_menu(self, p):
        if self.menu == "strategy":
            if "strategy" not in p.targets:
                self.dismiss_menu()
                return
            target = p.targets["strategy"].rect
            options = lab_recipe.STRATEGIES
            y = target.bottom if target.bottom+160 <= self.layout.height else target.y-160
            box = Rect(target.x, max(4, y), target.w, 160)
            current = self.draft.values["strategy"]
        else:
            options = TABS
            first = self.nav.menu(self.layout)[TABS[0]]
            box = Rect(first.x, first.y, first.w, len(options)*40)
            current = self.nav.active
        p.targets.clear()
        self.panel(p, box)
        for j, key in enumerate(options):
            r = Rect(box.x, box.y+j*40, box.w, 40)
            p.register(key, r)
            if key in (self.hover, self.focus):
                p.box((r.x+1,r.y+1,r.w-2,38), "hover")
            if key == current:
                p.icon("check", r.right-20, r.y+20, "blue")
            p.text(key.title(), r.x+14, r.y+26, color="blue" if key == current else "ink")
            p.focus(key, r, True)

    def draw_feedback(self, p):
        target = p.targets.get(self.focus if self.keyboard else self.hover)
        hint = target.hint if target and target.visible else ""
        anchor = target.visible if hint else None
        if not self.keyboard and self.hover_cell in self.run.frame.cells:
            c = self.run.frame.cells[self.hover_cell]
            species = "Predator" if c.predator else "Prey"
            hint = f"{species} #{c.id} · G{c.generation} · Energy {c.energy:.2f}"
            anchor = Rect(*self.pointer_at, 1, 1)
        elif (not self.keyboard and self.hover == "Field" and self.hover_rock
              and self.nav.active == "Terrain" and self.nav.sheet_visible(self.layout)):
            hint = self.hover_rock
            anchor = Rect(*self.pointer_at, 1, 1)
        if hint and (self.keyboard or self.now-self.hover_at >= 450):
            lines = p.wrap(hint, 296, "hint")
            h = 24+20*len(lines)
            w = min(320, max(p.measure(line, "hint") for line in lines)+24)
            x = min(max(8, anchor.x), self.layout.width-w-8)
            y = anchor.bottom+8 if anchor.bottom+h+16 <= self.layout.height else max(8,anchor.y-h-8)
            p.box((x,y,w,h), "sheet")
            for i, line in enumerate(lines):
                p.text(line, x+12, y+27+i*20, "hint")
        if self.notice and (self.now < self.notice[1] or self.focus in ("Review", "Dismiss")):
            w = min(416, self.layout.viewport.w-32)
            ready = self.notice[0] == lab_research.READY and self.research.report is not None
            lines = p.wrap(self.notice[0], w-104-(96 if ready else 0))
            h = 64+24*(len(lines)-1)
            y = self.layout.viewport.bottom-16-h
            selected = self.field.marks.get(self.run.selected)
            if selected and selected[1]+selected[2]+7 >= y and selected[0]-selected[2] < w+24:
                y = self.layout.viewport.y+16
            r = (24,y,w,h)
            p.box(r, "sheet")
            p.box(r, "edge", 1)
            p.box((24,y,4,h), "blue")
            p.text("i", 48, y+38, "body_bold", "blue", "center")
            for j, line in enumerate(lines):
                p.text(line, 72, y+38+24*j)
            if ready:
                p.button("Review", (w-120,y+12,88,40), "Review")
            close = (w-24,y+12,40,40)
            p.register("Dismiss", close)
            p.icon("close", w-4, y+32)
            p.focus("Dismiss", close, True)

    def draw(self, target, *, now_ms=None, fraction=1):
        """Paint one frame, returning stable logical targets. No SDL imports for layout-only tests."""
        if now_ms is not None:
            self.now = now_ms
        self.poll_research()
        if target is not None and target.get_size() != self.drawable:
            self.resize(target.get_size(), dpi=self.dpi, ui_scale=self.ui_scale)
        if self.guide:
            p = Canvas(target, self.layout, self, self.measure)
            with p.local(region="modal"):
                self.guide.draw(p)
            return self._finish_draw(p)
        tick = self.run.frame.tick
        layout = Layout.measure(self.drawable, dpi=self.dpi, ui_scale=self.ui_scale,
                                clock_width=self.measure(clock(tick), "clock"),
                                tick_width=self.measure(f"{tick:,} ticks", "data"))
        layout = self._viewport(layout)
        if layout.viewport != self.layout.viewport:
            self.camera.resize(layout.viewport)
        self.layout = replace(layout, visible=self.layout.visible)
        p = Canvas(target, self.layout, self, self.measure)
        elapsed = 0 if self.last_draw is None else max(0, (self.now-self.last_draw)/1000)
        self.last_draw = self.now
        poses = dict(self.poses.interpolate(fraction if self.running else 1))
        if self.following and self.running and self.run.selected in poses:
            lab_camera.follow(self.camera, poses[self.run.selected], elapsed, reduced=self.reduced)
        self.field.prepare(self.camera, poses, self.run.frame.cells)
        if target is not None:
            draw_ground(target, self.layout, self.camera)
        if not self.hidden:
            if target is not None:
                draw_mast(target, self.layout, self.nav, icon, hover=self.hover, pressed=self.pressed,
                          focus=self.focus, underline=1 if self.reduced else (self.now-self.hover_at)/MOTION["short"])
            for key, r in self.layout.mast.items():
                p.register(key, r, hint=key if r.w == 40 else "", group="mast" if key in TABS else None,
                           selected=key == self.nav.active)
            with p.local(region="transport"):
                lab_overview.draw_transport(p)
        with p.local(region="field"):
            rings = self.poses.ripple_batch(self.now) if self.running and self.ripples else ()
            self.field.draw(p, self.camera, self.run.frame, self.run.selected, rings,
                            None if self.hidden else self.hover_cell,
                            spread=lab_terrain.spread_kinds(self), hidden=self.hidden)
            p.register("Field", self.layout.world_rect(self.camera))
            if not self.hidden and self.keyboard and self.focus == "Field":
                p.box(self.layout.viewport, "sheet", 6)
                p.focus("Field", self.layout.viewport, True)
        self.scroll = None
        if self.hidden:
            p.button("Show interface", (16,16,192,40), "Show interface · I")
        else:
            with p.local(region="chart"):
                lab_overview.draw_history(p)
            if self.nav.sheet_visible(self.layout):
                self.draw_sheet(p)
        if self.blocking:
            p.targets.clear()
            with p.local(region="modal"):
                if self.help_open:
                    lab_settings.draw_help(p)
                elif self.review:
                    lab_recipe.draw_comparison(p)
                else:
                    self.scroll = None
                    lab_overview.draw_history(p, modal=True)
        elif self.menu:
            self.draw_menu(p)
        elif not self.hidden:
            with p.local(region="notice"):
                self.draw_feedback(p)
        return self._finish_draw(p)

    def _finish_draw(self, p):
        self.targets = p.targets
        if self.reveal_focus:
            self.reveal_focus = False
            self.reveal_row = None
            if self.focus in self.targets:
                self.layout = self.layout.reveal(self.targets[self.focus].rect)
                r = self.targets[self.focus]
                if self.scroll and r.region == "body":
                    self.set_scroll(self.scroll.reveal(r.rect.y-self.scroll.clip.y+self.scroll.offset, r.rect.h))
        return p.targets

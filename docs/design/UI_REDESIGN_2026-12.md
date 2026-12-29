# GENESIS · Littoral

**Neural ecosystem · Windows · December 2026 · Phase 1 design specification**

Littoral is a working natural history atlas. A measured field occupies the left page. The right page answers one question at a time, from “How many survived?” to “Which trait changed in this family?” Switching sheets preserves the field coordinates. The spiral mark, the paddler’s four limbs and the predator’s forked outline connect the identification key, the living map and the chart legends.

[![Field census at 120 seconds](mockups/01-field-census.svg)](mockups/01-field-census.svg)

| Reference plate | What to reproduce |
|---|---|
| [01 · Field census](mockups/01-field-census.svg) | Running at 1×, entire field, living counts, history and one birth ripple |
| [02 · Lineage and traits](mockups/02-lineage-traits.svg) | Paused, prey #240 centered at 1.728×, compare to #196 |
| [03 · Seed and recipe](mockups/03-seed-recipe.svg) | A focused seed edit for seed 43 while 42 remains active |
| [04 · Diagnostics](mockups/04-diagnostics.svg) | Population reconciliation and causes of death |
| [05 · Onboarding](mockups/05-onboarding.svg) | First launch, illustrative identification key and keyboard focus |
| [06 · Terrain](mockups/06-terrain.svg) | Three spread rings and measured food counts |
| [07 · Settings](mockups/07-settings.svg) | Reduced motion with dependent control locked |
| [08 · Neural network](mockups/08-neural-network.svg) | The same cell and instant as 02, selected weights and real activations |
| [09 · Local research](mockups/09-local-research.svg) | Explicit request, ready state, no generated analysis |
| [10 · Compact validation](mockups/10-compact-validation.svg) | 1040 × 680, focused invalid seed, scrolling form and pinned actions |
| [11 · Prey mark](mockups/11-prey-mark.svg) | Paddler engraving, map radii on water, bay and deep, three poses at six headings and a monochrome comparison with grains and hunter |

Plates 01–09 use a 1440 × 960 client area. Plate 10 shows the compact client. Plate 11 is a 1440 × 960 artwork reference. All eleven are self-contained SVGs. Their printed elements, path geometry, text baselines and draw order are normative at the illustrated sizes. Use the rules below for other sizes, states and live data. Coordinates are logical pixels, top-left origin, positive y down. All UI copy is English. Code names in the implementation map marked **add** are proposals for a later pass. This phase changes documentation only.

## 1 · Scope, evidence and design decisions

### 1.1 Which lab ships this design

`genesis/__main__.py` dispatches normal launches to `genesis.neural_app.main`. The checked-out `Lab` is Tk on a 50 ms callback. **The proposed neural renderer uses pygame 2.6.1 exclusively.** Adopting the dependency already pinned for the earlier desktop is an explicit change for the future graphical preview. Keep pygame imports out of the headless engine, CLI and benchmark. Preserve `--seed` and the bounded `--smoke` route. No design change to simulation rules, time step, RNG, neural inputs, model client, validation, services, credentials or hardware limits.

**Legacy boundary.** Keep `--legacy`, `--release-check`, packaged desktop, installers, real user worlds, preferences, autosaves and exports unchanged. No visual refresh, migration, dependency on legacy state, format-7 support, save/load, recovery prompt, CSVs, season controls or preset gallery here. Use only the independent math in `camera.py` and the surface decorator in `sprite_cache.py` unchanged. `PROJECT_STATUS.md` and `DESKTOP_RELEASE.md` describe earlier releases. Their timings, charts, 300-organism limit and recovery guarantees do not describe this lab. `AGENTS.md`, `NEURAL_DEV.md`, `README.md`, the current entry point and `neural.py` govern the new work.

### 1.2 Inventory and disposition

| Checked-out surface and behavior | Littoral decision and reason |
|---|---|
| `neural_app.Lab.__init__` builds a dark 1400 × 900 window, minimum 1040 × 680, six uniform counters, permanent request/report column above a 120 px network and a wide footer. `draw_chart` draws two series without numeric axes. | Give cells the broadest uninterrupted rectangle. Put transport next to elapsed time. Reserve a stable, opaque sheet for related measurements. Label axes, neighbors, sample age and units so an observation can be reproduced. Give neural inspection a full page and local research its own deliberate action. |
| `Lab.scale/select/draw/draw_brain` fits a 1000 × 680 world, picks within 25 world units, draws colored discs, heading, sense and FOV, and substitutes zeros for unretained inputs. Space toggles and Escape closes. | Distinguish species by silhouette even in monochrome. Pick the visible pose. Show empty sockets for unrecorded channels. Add camera, family navigation, single step and reversible Escape. This reduces accidental exits and false measurements. |
| `Lab.new_seed/restart/apply_report/analyze/poll/export` increments the seed modulo 2³², repeats or immediately replaces a run, polls one optional worker, discards stale replies and exports JSON. | Stage all seven fields, review the exact diff, confirm replacement and preserve the guarded single request. A visible receipt separates evidence export from replay or checkpointing. |
| `app.App` and `floating_ui.FloatingPanel` implement a full-window world, draggable four-tab overlay, six observatory views, speed strip, details card, guide, confirmations and scroll routing. `glass.Glass.draw/button/speed_segments` blur and tint crops and draw rounded controls. | Keep input isolation, focus return and confirmation defaults. Use fixed paper surfaces and dividers. This protects map coordinates, guarantees text contrast and removes periodic blur refreshes. |
| `observatory_ui.ObservatoryPanel` has legacy numerical drafts, CSV export, history, histograms and habitat occupancy. `diagnostics_ui.draw_diagnostics` shows per-species ledgers and recent rates. | Use actual neural recipe limits, a measured history and aggregate counters. The new engine exposes no species energy ledger, overflow or blocked-birth counts. |
| `lineage_ui.LineageView` navigates a retained lineage archive separately from selection. `environment_ui.draw_environment` shows multipliers, droughts and event pages. | Build a bounded session index of observed parent links. Show seeded rocks and food distributions. Distinguish unobserved relatives from documented deaths. No simulated seasons or habitat modifiers exist in `neural.World`. |
| `camera.Camera` supports fit, conversions, anchored zoom, bounded pan and follow. `visuals.VisualState/EcosystemRenderer` handle interpolation, event effects and clipped rendering. `sprite_cache.surface_cache` limits count and bytes. | Reuse the two generic utilities. Rebuild poses and marks for `Cell`, `Food` and the neural death tuples. The old renderer expects a different world and event model. |
| `desktop.main` initializes legacy per-user paths and logging. `launch_options.parse_options` builds old ecology settings. `recovery.find_recovery/Recovery` rotate two checkpoints. `file_dialogs.WorldFilePicker` is a blocking, multi-format modal. | Keep these entry points isolated. The neural UI needs one evidence destination and a small, separate display preference record. Keep dialogs in the pygame event loop. |

### 1.3 Why this visual language

- Pale mineral water and warm, uncoated paper separate moving data from the controls without a bright frame around each number. Rules divide groups. A strong blue marks user intent, so it never implies a beneficial mutation.
- Engraved organisms make the high-magnification key recognizable at map scale. The prey borrows its rounded shell and four splayed paddles from a freshwater turtle seen from above. Rust hunters have a pointed nose and a cleft. Ochre grains use three silhouettes. Scale-dependent exaggeration is confined to the marks. Sensing and coordinates use true world units.
- Concentric irregular lines borrow the visual rhythm of survey plates. They identify reference centers and imply no topography or measured density. Only the explicit dashed spread ring has a statistical meaning.
- A serif names the subject, a sans face explains choices and fixed-width figures keep changing values still. Left edges and right-aligned quantities replace a grid of equally prominent tiles. Counts answer first, explanations follow. No score, win color or adaptive fitness claim is inferred from survival.
- A run can end. Keeping the last field, accounting and export available makes extinction as inspectable as growth.

### 1.4 Data contract

Read `World.recipe`, `tick`, `cells`, `food`, `obstacles`, `samples`, `events` and `metrics()` from the same completed step. Never step, consume RNG or invoke inference to populate a view. Keep mutable cells on the UI thread. Store detached observer records only. The engine is deterministic for equal recipes and step counts on the same runtime.

| Quantity | Display contract |
|---|---|
| Time | `DT=0.05` s, 20 ticks per simulated second. Compute integer centiseconds as `tick × 5`. Format `MM:SS.cc`, then `H:MM:SS.cc` after one hour. Clock and tick number are exact. Day overflow uses `Dd HH:MM:SS` with full centiseconds on focus. |
| Counts | Decimal integers, thousands grouped with a comma. Seeds, IDs and genome strings never grouped or abbreviated in fields or exports. “Prey” and “Predators” are living counts. Food counts existing grains. Births, deaths, catches and collisions are cumulative. Founders are the two starting counts added together. |
| Means | Use model rounding first. Energy and physical means use two decimals except longevity with three. `mean_speed` averages inherited speed. The last movement is recorded separately on each cell. `mean_fov` is a half-angle in radians. `mean_grouping` is mean nearest-prey distance in any direction, capped at 150 u. One prey yields 150.00. No prey yields an em dash in the UI. |
| Identity | Highest generation is the maximum among **living** cells and can fall. Founders are G0. Distinct brains counts unique weight tuples. The ten-character lowercase genome fingerprint includes physical traits and is a different measure. |
| Missing values | Use “—” with the reason on focus. Empty population has 0 living and 0 distinct brains, undefined generation and means. Preserve the raw model values in JSON. A true measured zero prints 0 at the stated precision. |
| Units | `u` is one world unit, `u/s` is units per simulated second, `s` is simulated seconds, `rad` is radians, `×` is a multiplier. Use a true minus sign for displayed negatives, ASCII input, leading zero, no negative zero. Round differences after subtracting raw values, using Python fixed-point formatting. |
| Sampling | `sample()` writes tick 0 and every 20 ticks and retains at most 3,600 rows. Death tuples `(tick, id, cause)` retain the last 200. The tuple is stamped before the step increments. No interpolation, resampling, synthetic final sample or invented lineage in evidence. |

## 2 · Design tokens

### 2.1 Color

Opaque sRGB, 8 bits per channel. Names below are the only paint tokens. No gradients, dynamic tint, opacity-based disabled text, glow, glass or cast shadow. Full pairwise calculations and text permissions are in section 15.

| Token | Hex | Use and boundary |
|---|---|---|
| paper | #F6F3E9 | Application ground, mast, transport, chart and keyboard help ground |
| sheet | #FFFCF4 | Right sheet, inputs, legend labels, menus, dialogs, inverse type |
| wash | #E9E7DB | Letterbox, disabled fill, track, rock body |
| hover | #E4ECF8 | Hover and information surface |
| active | #D5E2F6 | Selected segment, active row, selected text ground |
| alert | #FBE6DF | Invalid field fill, error notice and predator engraving |
| ink | #182D36 | Headings, body and values |
| muted | #485C62 | Secondary text, disabled labels, fine rock outline |
| blue | #2547A0 | Focus, current destination, primary control, selected cell, changes |
| down | #193374 | Pressed primary fill |
| prey | #006160 | Prey, positive weight and verified match |
| rust | #A2361D | Predator, negative weight, destructive choice and error with explicit labels |
| gold | #80500D | Food, pause and caution with explicit labels |
| edge | #687977 | Control outline, meaningful dividers, map ticks and scroll thumb |
| rule | #CFD2C8 | Decorative rules only |
| water | #E7F0EA | Field base and key caption bands |
| bay | #DCECE5 | Outer contour field |
| deep | #CEE4DD | Inner contour field, accounting result and engraved shell rim |
| tide | #B3D1C8 | Decorative guide lines and registration dots only |
| jade | #83C4B0 | Prey interior, always enclosed by prey outline |
| clay | #EA9B70 | Predator interior, always enclosed by rust outline |
| grain | #EABB5B | Seed interior, always enclosed by gold outline |

### 2.2 Type

Resolve an installed Windows face by actual family and weight. Prefer the statically named face over a variable substitute. Match a whole run on each line before falling back per missing glyph.

| Style | Families in priority order | Size / line height in px | Weight and purpose |
|---|---|---|---|
| Display | Georgia, Times New Roman, Liberation Serif, serif | 68 / 74 | 400 roman first line and italic second line of guide |
| Count | Same serif | 56 / 64 | 400 living total |
| Page | Same serif | 36 / 44 | 400 page title |
| Mark | Same serif | 26 / 32 | 700 GENESIS, +1.5 px tracking |
| Section | Same serif | 23 / 30 | 400 headings, italic illustrated captions |
| Lead | Segoe UI, Arial, Liberation Sans, sans-serif | 18 / 28 | 400 opening copy and 700 instructions |
| Body | Same sans | 16 / 24 | 400 descriptions and labels, 700 actions and selected destinations |
| Small | Same sans | 15 / 22 or 14 / 20 | 15 inline validation, 14 graph labels and secondary hints only |
| Readout | Consolas, Courier New, Liberation Mono, monospace | 26 / 32, 20 / 26, 18 / 24 | 26 regular totals, 20 bold clock and census counts, 18 input text or bold legend counts |
| Data | Same mono | 16 / 22, 14 / 20 | 16 values, 14 axis labels, genome, hints and diagram. Kicker uses 14 bold uppercase and +1 px tracking. |

Use native faces at logical **pixel** size, no point-to-pixel multiplier. Use pygame.freetype at 72 dpi, antialias and kerning on, align by baseline. Control label baseline is center +5.5, rounded once at device scale. Titles use exact baselines. Regular rows wrap by measuring whole words, then code points for a single long string. Preserve explicit line breaks. No shrink-to-fit below 14. Drop artificial tracking first if fallback runs grow. Measure the glyphs for `× − → · — …`. Missing glyphs fall back to Segoe UI Symbol then `x - -> . -- ...`. English UI, Unicode export paths and report text. Missing non-Latin report glyphs use installed language fallback (Yu Gothic UI, Microsoft YaHei UI, Malgun Gothic, then a visible replacement box). Never change the exported text.

### 2.3 Geometry, elevation and time

- Base grid 4. Spacing tokens 2 optical inset, 4 coupled, 8 related actions, 12 toolbar margin, 16 control padding, 20 small gap, 24 page margin, 32 subsection, 40 control, 48 large action, 56 setting pitch, 64 major separation. Rules are 1 px, chart strokes 2.4, focus 2. Use half-pixel centers for odd-width rules. Snap once after transform. Square map and sheet edges echo the ruled chart.
- Corners 0 field and bars, 4 inset selection/tag, 5 input, 6 button, 8 dialog or focus surround, 14 switch. Circles are reserved for organisms, diagram nodes, the mark and circular toggles. Elevation via occlusion and rules keeps contrast constant. Z0 paper, Z1 map, Z2 marks and traces, Z3 selection, Z4 sheet and chrome, Z5 hint, Z6 toast, Z7 popover, Z8 blocking sheet, Z9 modal focus. Z7–8 use a 1 px edge and a solid 4 px down-right wash offset. Cover previous focus indicators.
- Durations are wall ms. `instant` 0 input, active color, tab switch, pause and step. `short` 90 hover underline, `enter` 160 notice or menu, `exit` 120 removal, `ripple` 240. `out(t)=1−(1−t)³` on entry, `in(t)=t³` on exit and `linear(t)=t` on underlines, poses and ripples. Clamp t to [0,1]. No metric tween, animated digit, pulsing brand or auto-advancing guide. Follow and reduced motion are specified in sections 11–12.

### 2.4 Assets and rights

All linework is original procedural geometry. The SVG paths in `genesis-mark`, `paddler`, `hunter`, `grain-a/b/c`, `rock`, `engraving` and `predator-detail` define the drawing masters. Transcribe their coordinates into pygame primitives during implementation. Flatten curves by recursive midpoint subdivision until control points are within 0.25 device px of a segment. Cache at target size. The mark is eight 45° rotations around one rust nucleus, joining the radial key to the identity. Reproduce utility glyphs by the matching transport, book, export, follow, repeat, chevron, check, plus, minus and key paths, 1.8 px stroke with round ends, 20 × 20 slot. Draw close as two diagonals from (±5,±5) in that slot. No third-party icon font or SVG renderer. No new packaged icon, raster texture, sound or legacy art.

**Prey master (`paddler`).** A blunt head points along local +x. On each side of the jade shell, a notch of open water separates a long front paddle from a short rear paddle. Four fine ribs meet at the dark nucleus just behind center. At inspection scale, look for the pale crescent on the shell and the curved cut in each front paddle.

Use a 1.6 px prey outline at nominal radius, with round caps and joins. Only the paddle paths change between glide (`paddler`), reach (`paddler-reach`) and sweep (`paddler-sweep`). The `engraving` in plates 01, 05 and 11 enlarges the glide pose with a stippled rim and hatched paddles. Plate 11 shows the same field marks in ink on sheet for the monochrome check.

**No bundled fonts or icon packs are required.** Segoe UI, Segoe UI Symbol, Georgia, Consolas, Arial, Times New Roman, Courier New and regional fallbacks are proprietary installed system faces, used under the user's OS/font license. Do not redistribute. Liberation families (SIL OFL 1.1) are compatibility names only. If none match, use pygame's installed default face with measured layout, flag “Fallback type” in Settings and fail visual certification for that machine. The existing pygame dependency is LGPL 2.1 or later. Retain its existing notices in any future package. All new vector work stays with the project, with no separate third-party asset license or assumed change to the project's license.

## 3 · Frame and responsive layout

The layout is a two-column instrument, with a single sheet at the right. Use half-open rectangles `(x,y,w,h)`. Values after “baseline” give absolute y unless the section defines an origin. Fix target client at 1440 × 960 when it fits the work area. Use the largest fitting rectangle up to that size otherwise, centered. Preserve a manually resized window through fullscreen round trips. Keep the engine's field at 1000 × 680 u at every size.

### 3.1 Full frame at 100%

| Region | Rectangle or anchor | Children |
|---|---|---|
| Mast | 0,0,1440,72 | Mark centered 44,36. Wordmark 76 baseline 45. Bottom edge y71.5. Tabs start x232 and fill height. Widths 112,96,96,128,92,112,104 in order Overview, Inspect, Recipe, Diagnostics, Terrain, Research, Settings. Labels centered baseline 42. Selected rule y68 h4 inset 10. Guide at 1116,16,104,40. Export evidence at 1232,16,184,40. |
| Transport | 24,84,1000,40 | Play/Pause w112, Step x144 w80, speed x240 w132, rule x392 y88–120, state icon center x416, text x432, clock x524, tick x644. Centerline y104. Zoom out x788 w40, readout centered x866, zoom in x904 w40, Fit x952 w72. |
| Field | 24,136,1000,680 | Fitted scale 1 px/u. Opaque water, 1 px edge. Clip everything to the field. No chrome floats over organisms except inspect marks. |
| History | 24,816,1000,144 | Title baseline 856, live keys y891 and 923. Plot x272–1012 y840–920. Labels y944. |
| Sheet | 1048,72,392,888 | Edge x1048.5. Local origin **1072,72**. Width 344, bottom padding 24. Kicker at (0,38), page title (0,85). Sheet positions in sections 5–10 below are **local**. |
| Pinned actions | local 0,824,344,40 | Use the bottom 80 on Overview, both Inspect tabs, Recipe and Diagnostics. Other pages scroll to their last item. The row stays a full 24 above the window edge. |

All destination kickers show the **active** `SEED {decimal}   /   {STRATEGY}`, blue. They do not follow a draft. A tab changes only sheet content and the active line. Selection, zoom, clock, draft and history survive switching tabs. Each view remembers its scroll during this run. Opening a new subject resets its scrolling. Use title case only where printed. No top-level close/back affordance in the wide layout.

### 3.2 Size algorithm

1. Use SDL drawable pixels, process per-monitor DPI changes once. Logical scale is Windows DPI / 96 multiplied by the chosen UI scale. Compute `W,H=floor(drawable/scale)`. Avoid an additional SDL stretch. Convert input by the same ratio. Reflow and recache on resize, scale, monitor or fullscreen change, preserving camera center and focused control. Apply bottom/right rounding remainder to the ground. Nominal minimum client at 100% is 1040 × 680. For constrained work areas allow a single column down to 600 × 400 logical. Disable scale choices that would cross that floor and explain “A larger window is needed.” If a display change forces it, take the largest fitting choice up to the requested size. At the 100% floor use scrollable 600 × 400 logical content, auto-scroll focus into view.
2. For `W≥1040` and `H≥560` reserve exactly 392 on the right. Set `L=W−440`, left edge 24, right edge `R=24+L`. Sheet origin `(W−368,72)`. At `W≥1300` mast actions track the right edge at `W−324` and `W−208`. From 1040 to 1299 use the mark only, start tabs at x84 and replace Guide and Export by 40 px icons at `W−112,W−64` with full hover/focus names.
3. Right-align the zoom cluster at `R−236`. For `L≥984` keep one transport row. Otherwise shift the state, clock and ticks by (−384,+40), hide the vertical rule and set field top to 168. With one row the top is 136. If time or tick text would reach the next group minus 12, use two rows too. On that second row position ticks at max(260, clock end +16). Use an ellipsis for overflowing ticks with the full number in a focus hint. In compact forms keep the same button widths down to L=600. For L<600 use icon-only Play/Pause and Step at x24 and x72, each w40, and move speed to x128. Keep the state line on the second row. Field bottom is `H−144`. Plot x272 to `R−12`, y`H−120` to `H−40`. Fit within the viewport, center the world and fill outside with wash. Ruler and map edge hug the actual projected world at Fit.
4. Sheet height `S=H−72`. Keep its first 104 fixed. Clip the body to `[104,S−80)` with pinned actions at `S−64`. Without pinned actions clip to `[104,S)`. A body is at least its content height, with 24 px trailing padding on free-scrolling sheets. Default pinned content ends at 808 plus added validation/wrap height. Lineage extends to 816 to include the fingerprint. At S=888 let its last line descend into the footer padding by 8, with no rule or scroll, unless additional rows require scrolling. If overflow, draw a 4 px wash track at local x356. Thumb x355 w6 h`max(24,round(visible²/content))`, position proportional to offset. Give it a 24 px hit strip. Drag, click track for one page, wheel 48 per notch, Page Up/Down visible minus 24. Clip hit regions too. Suppress a partial control row with less than 24 px visible, including its label. Focus scrolls the entire row into view with 8 px margin. Add a rule above pinned actions only on overflow.
5. At 1040 × 680 the viewport is (24,168,600,368), world x53.41 to 594.59, scale 368/680, sheet origin (672,72), body 424, action y616 global. The validation plate shows 36 px added after Seed. Scroll thumb height 243. This is the compact acceptance case.
6. Below the two-column breakpoint use a single viewport of width `W−48`, with a 392 px opaque sheet overlay anchored right. A sheet never re-fits the field. Replace the tab row with a section selector (80,16,176,40) labeled with the current view, then a Field/Sheet button (264,16,104,40) for visibility. Use the two icon actions. Open the selector as a vertical menu in the same order. Choosing a section shows the sheet. Field or Escape hides it, restoring field focus. For `H<560` collapse history to 48 px with Population, live counts and a History button at `R−104` w104. It opens the same 144 px chart in a centered `W−48` wide modal. Use `H−48` as field bottom. Keep the entire field operable when the sheet is closed. Fullscreen and hidden UI are independent.

## 4 · Interaction system, field and telemetry

### 4.1 Component states

This table applies to every view, including every button, option, chip, list row and sheet action specified below. Each page then defines its empty, disabled and error triggers. Controls activate on primary release inside the original target. Moving out clears press. Pointer focus survives release. A disabled or occluded target consumes the pointer without invoking a command. No click-through to the field.

| Component | Idle | Hover | Pressed or selected | Disabled | Error |
|---|---|---|---|---|---|
| Primary action | blue, sheet type and glyph | ink fill, sheet type | down fill, sheet type, content y+1 only during press | wash, dashed muted 4/3 outline, muted type | keep retry action, alert strip with rust “!” and specific text |
| Secondary, icon or row | sheet, edge outline for button, ink. Flat actions use ground | hover fill, blue text | active fill, blue text and outline | same dashed treatment for button, muted with reason for row | rust border, alert fill and reason below |
| Destination and segments | muted label, sheet segment container | hover ground plus 2 px blue underline grows from center | blue bold and 4 px baseline on destination. Segment uses active inset 2, blue 20 × 2 underline 5 above bottom | muted with small dash in place of underline | leading rust “!” plus message in page |
| Text entry / select | sheet, edge 1, ink, 14 px horizontal pad | blue 1 border | blue border and 1.5 px caret, selected characters ink on active | wash, muted with lock reason on focus | rust 2 border and text on alert, separate “!” line beneath. Focus stays blue outside |
| Switch | sheet, edge 1.5, muted 10-radius knob at 14,14 | hover off, ink on | blue fill, sheet check left and sheet knob at 38,14 for On, down during press | wash, muted knob and adjacent “Off” | revert, visible “Couldn’t change setting” and Retry |
| Field mark / relative / chart sample | species outline or labeled line | ink hairline with 2 px sheet moat, hint after dwell | blue ring or row and explicit ID / sampled time | unavailable relative gets slashed hollow mark, reason and no follow | remove invalid marker, retain last valid data with reason |

Precedence from highest to lowest is modal capture, disabled, error, pressed, selected, hover, idle. The focus outline is independent, a 2 px blue stroke centered 4 px outside with a 3 px gap painted in the supporting surface. Use an inset outline on full-width tabs and boundary items. For focus over the map use sheet under blue. No programmatic focus jumps on telemetry changes. Icon-only buttons are 40 × 40. Text buttons h40, minimum w72. Icon center x22 relative to button, text center x=w/2+12 with icon and w/2 without. Paper switches 52 × 28 sit inside 56 px high clickable rows. Labeled segments use equal widths with 1 px rules inset 8.

### 4.2 Draw the field

One transform for drawing and hit testing. Follow this painter's order.

1. Water. At each `NICHES[k]` in order A, B, C, draw eight concentric polygons at factors 1.60, 1.38, 1.16, 1, .84, .68, .52, .36. For j=0…71 take `a=jπ/36` and `r=140f(1+.073 sin(3a+3k)+.048 cos(5a+k)+.016 sin(9a+k))`. Connect `(r cos a,r sin a)` about the center. Fill first bay, fourth deep, others open. Tide lines 0.9 u, fourth 1.4, zero-based even indices dashed 3/4. Center cross ±8 with dashed radius 11, edge. Decorative contours are static and toggle together.
2. Registration dots tide r1 at interior 50 u intersections, replacing every 100 × 100 with a plus ±4, thickness 1.5. Vertical and horizontal marginal ticks every 20 u are 4 px long, 9 at multiples of 100, edge. Hide dots and ticks with Reference grid. Keep the map frame. The axes start top left. Project marks from world multiples even when panned.
3. Each actual `(x,y,r)` obstacle gets the clipped 24-unit hatched rock master scaled by r/24. A rock blocks line of sight to food and an opponent and affects motion. Food may exist over that footprint. Terrain spread overlay goes here. No filled impassable zones beyond the real circles.
4. Draw all food in ID order. At 100% use gold outline around grain fill, r2.3 disc A, diamond B with radii 3.2/3.6, r3.5 disc with gold core r1.4 C. Scale shapes by max(0.8, camera scale). Above them draw the selection's base sense radius, blue dashed 4/5, width 1.35, and open sector from heading−fov to heading+fov in 64 segments, blue 1.6. These are nominal bounds. They do not predict actual detection, peripheral motion, neighbor extension or occlusion.
5. Birth ripples behind cells. Draw prey, then predators, each ascending ID, selected cell last. Use the exact paths in plate 01 at nominal radii 5 and 7. Screen radius `max(5 if prey else 7, round(1.25 × genome.size × scale))`. For prey, take the cell ID modulo 3. Use glide for 0, reach for 1 and sweep for 2. Keep that paddle pose for the cell’s lifetime, including its Inspect and lineage icons. Use glide in legends. This variation is decorative and consumes no RNG. Rotate local +x into heading, quantized to nearest 7.5°. Preserve the gaps between paddles, the prey nucleus and the hunter’s cleft. Display radius improves small-target legibility. It never changes collision distance.
6. Selection ring radius displayed radius +7, 5 px sheet below 2.5 px blue. Attach 30-high blue ID label with sheet 16 bold mono, width max(62, text width +20). Try NE, NW, SE, SW. Nearest corner begins at (r+11,r+10) along quadrant signs. Join from (0.7r,0.7r), 1.8 blue. Take first box inside map clear of glyph bounds plus 4 and rocks. Stick with it until invalid. If all blocked, suppress label and retain ring and sheet ID. Plate 02 uses SW. Paint marginal ticks, then edge. No ID printed on moving water without a backplate.

### 4.3 Transport, history and census

The state line prints Running with a prey-colored double circle (r7/3.5), Paused with gold twin bars, or Ended with rust square, plus exact simulation time and tick. Primary names the next action. Step is enabled only when paused and cells remain. Speeds are exclusive 1×, 2×, 4× and selectable while paused. At zoom limits disable the corresponding zoom action. Fit remains available to cancel follow.

History uses the most recent **120 simulated seconds**, inclusive, up to 121 one-second samples. Let `end=max(120,last.seconds)`, `start=end−120`, x proportional to seconds in window, y proportional to population 0–220. No future extrapolation. Draw guides at 0,110,220. Time labels at five evenly spaced 30 s intervals with units. Keep a single dot or triangle at origin with one sample. Connect prey with solid prey stroke and disc endpoint r4, predators with dashed 7/4 rust stroke and triangle endpoint r5. Last point is the last sample, legend counts are live. Hover or focus snaps to closest recorded second, earlier on tie. Draw a 1 px ink cursor and opaque 216 × 72 hint with elapsed time, prey, predators and food. At edges flip the hint within plot. Left/right move one sample, Home/End jump, Escape clears cursor. Clicking pins the reading, clicking again releases. Never seek or rewind the engine. Release pinned samples leaving the window with “Sample left the chart.”

Overview local y baselines and actions follow. Keep the transparent areas of the engraving clear of text.

| Position | Content |
|---|---|
| 85, 163, 193 | Field census. Sum of living cells, “/ 220” at x104 for three digits or 78 for fewer, then Living cells. `engraving` centered (272,146), scale 1.04, rotation −24°. |
| 218 | 344 × 10 occupancy bar. Prey then predator widths `344 × count / CAP`, 2 px sheet separator at shared edge, wash unused. No fake minimum fills. |
| 270,310,350 | Species/grain icon x13, label x38, count at right. Prey, Predators, Food grains. Dividers y376,522,742. |
| 418,456,494 | Since the start. Births, Deaths, Catches columns at x0,120,240. Catches already count toward deaths. |
| 564,606,642,678,714 | Living traits. Highest generation, Distinct brains, Mean energy, Mean prey spacing with u. Focus a row for its definition in section 1.4. |
| 776,800,824 | “Choose a cell on the map to trace its / lineage and inspect its neural activity.” Inspect first cell chooses lowest living ID. With selection use “Inspect {species} #{id}”. After extinction use “No living cells remain. / Review the final counts or repeat the run.” and Repeat run. |

A zero founding predator count reads “Predators · none seeded”. For a species going extinct mark its row “· extinct”, keep 0 and notify once. When both are zero stop scheduling ticks exactly there, disable playback, step and rate, leave navigation, draft, research and export available. If an observation cannot be read hold the last coherent frame, pause and show “Observation unavailable” with Retry read. Never fill unknown data with zeros.

## 5 · Inspect

### 5.1 Selection, lineage and traits

Open via map, Overview action, Inspect tab or shortcut. With no selection show “Choose a cell”, engraved key centered (228,220) at scale 1.4, “Select a living cell or use [ and ] to browse.” at 328 and Inspect first cell pinned. If none remain, show “No living cells” and View diagnostics. Never silently jump to a new target after death.

For plate 02 follow these local anchors.

| Local position | Values and behavior |
|---|---|
| y85 and y54 | “Prey #240” or “Predator #{id}”. Follow at x228 w116. On overflow move Follow to a full line y104 and shift later content by 56. Active label Unfollow, blue selected treatment. |
| 124,148 | Living or Died, generation, age in s at right with two decimals. Lineage and Network segmented tabs. Switching keeps the subject. |
| 228,244,284 | Energy to .01 / 170, 6 px fraction bar, meals integer, signed memory to .01. With a retained death, label “Last energy”, “Last age” and “Last memory” as last observed values. |
| 306,348,382 | Divider, Inherited traits, headings TRAIT, #{id} and VS #{parent}. Values right-aligned x224,344. |
| 414 through 542, pitch 32 | Speed u/s, sense u, radius u, half-angle rad, longevity ×. Use two decimals for the first four and three for longevity. Compare unrounded inherited values with parent. Explicit signed change, no desirability color. Founder or missing parent prints “—” with reason. |
| 568,610,656,691 | Divider, Direct line, generation span at right. Six 48 × 72 stops at x24+59i, y631. Connect in ancestry order. Slashed hollow dead, species glyph living, dashed hollow unknown. Active fill and blue border. Display the ID at 691. |
| 734,758,782,809 | Relative status summary, rule, fingerprint left and GENOME right. Default for 02 is “#14 died. Parent #196 and one child, / #287, are alive.” |
| 824 | Previous cell w164, Next cell x176 w168. Ascending living ID, wrap at ends. Disabled with fewer than two live choices when the subject is live. |

The engine stores a parent's ID on each cell and evicts dead cells. **Add an observer index for this run only.** Index founders at tick 0. After each completed step diff living IDs. Record ID, species, generation, parent ID, birth observation tick, genome fingerprint on demand, immutable genome reference and five birth traits. Cache last seen age, energy, meals, memory, cooldown, previous speed, hidden and output for the currently selected living cell. Record missing IDs as dead, joining the corresponding `World.events` by ID and pre-step tick if present. A death can be observed without a cause. An organism born and lost inside one tick has no observable pose or genome. Never reconstruct its history. At tick 0 treat every initial ID as a founder. Missing ancestors terminate traversal. A parent ID of 0 explicitly means founder. Label such links “Unobserved”, with no false ancestor or values.

Limit to 4,096 records. Keep living IDs, evict oldest death observation first (ID tie-break), remove reverse links and count evictions. Clear on replacement. No writes into `World`. Build direct path backward from subject to first founder or gap, reverse, append direct observed children sorted by ID **as siblings**. Only draw horizontal lines for direct parent links. For multiple children, draw a fork from (−8,−6) through (−8,0) to (8,0) with two end stems to (8,±6), ink 1.5, centered at y656. Print the child count with a plus suffix in the ID slot. Its name is “{n} observed children”. Activate to open the list. If more than six nodes, show subject with up to four predecessors and the child slot, fill unused slots from older ancestors. Add a “Family list” button (0,778,344,40) before the fingerprint if truncated, branched or pruned, pushing the rule and genome down 56. ID overflow uses last three digits prefixed “…” in the stop with full ID on focus. When a subject has one living child, a living parent and exactly one deceased ancestor use plate 02's sentence with substituted IDs. Summary template for other subjects is “Parent {#id/status or founder} · {n} observed children” then “{n} living · {n} dead · {n} records pruned” using child counts and session prune count. A gap reads “Earlier records unavailable.” Wrap and increase body height.

Click a stop to preview the relative in a detail sheet over Inspect, keeping map selection. Header “Relative #{id}”, rows Species, Generation, Parent, First seen, Died, Cause, five inherited values in the same order, then Select and Follow. Unknown values use the missing-value convention. Family list uses the same detail sheet, tabs Ancestors and Children, nearest first for ancestors, at most eight visible rows with ID, generation and status. Scroll before the parent sheet. Enter previews, Back restores the list and offset. Select a living relative to change subject and stop follow. Follow also selects and engages camera. Disable both for deceased or missing entries. On selected death clear ring and follow, retain the last readout and family with “Died · {cause} · {event time}” under title. An absent cause reads “Cause unavailable”. No death-time activation is implied. Clear this detached record on reselection, deselect or replacement.

### 5.2 Neural activity

Plate 08 shares the first 188 px with Lineage. “Neural activity” baseline 230, “14 → 6 → 3” right. Column headings at 267. The column positions below refer to node centers.

| Column | Geometry | Exact order |
|---|---|---|
| Input | x40, y296+20i, hollow r5. Codes x0 | `fa fp` food bearing sine and proximity, `ea ep` opposite-species bearing sine and proximity, `wa` wall response, `oa op` rock direction and proximity, `en` energy / 170, `vs` previous speed / 75, `me` previous memory, `ph` phase sine, `fl` species flag (predator +1, prey −1), `sa sp` same-species direction and proximity |
| Hidden | x146, y301+50j, r10 | H0–H5, signed values at x163, output lines resume at x208 |
| Output | x268, y326+100j, r10 | Turn, Effort, Memory, labels above at x344, signed values x285 |

Open input sockets show channel identity only. Inputs are transient in `World.step`. For retained values draw an ink outline and an internal dot of radius `max(1,8 × abs(value))`, prey positive, rust negative, no dot for zero, number signed to two places. Empty tuple at birth shows hollow nodes and “—”, with “Awaiting first activation”. Avoid a spurious zero. Displayed values are the last completed activation.

Draw only non-bias edges with `abs(w)>0.60`. Index `j×15+i` for input→hidden, `90+j×7+i` for hidden→output. Cubic Bézier controls 30 px inward from the respective endpoints horizontally. Thickness 1.5, or 2.4 if `abs(w)>1.5`. Positive solid prey, negative 5/4 dashed rust. Labels mask the lines. Legend baseline 601. Controller heading 668 below rule 626. Genome at 711, Weights with biases at 745, two-line input caveat 784 and 806. Browse 111 weights at 824 opens a scrollable table in index order, columns index, source, target, signed weight to four decimals. Last input per block is Bias. Selecting a row shows the full `repr` value, channel name and end units. A binding between cells never persists after switching. A malformed tuple yields “Activation unavailable”, diagram omitted, controls for known genome values remain.

## 6 · Recipe and seed

Plate 03 shows a focused draft. “Next experiment” and the line at 124 keep the active run visible. Start with a detached copy of the **active** recipe. Keep the draft while changing tabs. Display controls use the following order. The engine's `Recipe.parse` remains the authority.

| Label | Key | Inclusive domain | Default | Arrow step |
|---|---|---|---|---|
| Seed | `seed` | integer 0–4294967295 | 42 | 1 |
| Starting prey | `prey` | integer 20–160 | 90 | 1 |
| Predators | `predators` | integer 0–24 | 8 | 1 |
| Food attempts / s | `food_rate` | integer 8–45 | 22 | 1 |
| Mutation | `mutation` | finite decimal 0.02–0.30 | 0.12 | 0.01 |
| Metabolism | `pressure` | finite decimal 0.60–1.50 | 1.00 | 0.01 |
| Founder strategy | `strategy` | balanced, cautious, exploratory, efficient | Balanced | next option |

- Numeric rows at `y=157+68i`. Bold label baseline y+14, range y+36 mono 14, right-aligned input (196,y,148,40), divider y+53. Strategy label 590, selector at (0,607,344,40). Menu four 40-high rows in table order, title case, current tick. Place below or flip up. Escape restores the previous value. A zero predator count is valid. Food rate funds attempts subject to per-kind caps. Mutation is the noise scale, never a percent. Pressure scales upkeep. Explain these on hover and keyboard focus.
- On initial field focus select all, pointer click places caret, double click selects all. Preserve the exact source numbers for untouched fields, including model-supplied precision. Use at least two places for decimal display, expanding to the shortest round-trip string where needed. Horizontal input scroll follows caret. Accept 32 characters, trim outer spaces, decimal point only, optional leading sign. Require ASCII digits for integer and digits with at most one point for decimal. No exponent, thousands separators, booleans, NaN, infinities or implicit rounding. Blank is temporarily editable. Validate on change after first blur, immediately for invalid completed values, and on review. Up/down nudges valid fields using decimal arithmetic clamped at the bound. A typed out-of-range value stays visible. Do not clamp typed data.
- At invalid input add 36 after that row, move the divider down 36 and show rust “! Enter a whole number from {min} to {max}.” or “! Enter a number from {min} to {max}.” baseline y+73. Wrap adds 22 per extra line. See plate 10. An unmatched selector reads “! Choose one founder strategy.” On schema rejection show “Recipe rejected. Check all seven values.” Focus first invalid, disable Review draft, leave Repeat run and Defaults usable.
- Next seed at (0,666,164,40) increments the **draft** seed mod 2³². At the ceiling show “Next seed wraps to 0” on focus. With invalid seed disable this button. Defaults (176,666,168,40) replaces the draft with `Recipe()`. Both leave the world untouched. At y726 h52 show “No changes” or “1 change” with first changed field and old → new at right. For multiple use “{n} changes” and “Review all”. If a pair exceeds 204 px use “Review value” and the full pair on the review page. Highlight via a 4 px blue leading rule.
- Repeat run (0,824,144,40) reviews **active** values even with a dirty draft. Review draft (156,824,188,40) requires a valid change. Both open the blocking comparison defined below. Pressing Enter inside a field commits only that edit. Escape while editing restores the pre-focus string. Tab commits and focuses the next control. No keystroke starts a run from a text field.

### 6.1 Single replacement flow

Use one dialog for draft, repeat and research proposals. Title “Start seed {seed}?” or “Repeat seed {seed}?”. Print “Starting replaces this run and its history. Evidence cannot restore it.” Include “The current draft will also be cleared.” if applicable. Show seven rows Field / Current / Next, preserve exact values, blue leading bar and “Changed” on differing rows. Break long values into stacked labeled lines. If identical say “Same recipe · replay from tick 0”. Actions Cancel (initial focus), Export first and Start paused. Export returns here on success or cancellation. Clicking outside never commits. Reparse **only** the seven typed fields on confirm. Build a candidate World before swapping references. On failure keep the original, with “Couldn’t start this recipe” and Cancel / Retry. Never accept an unknown field.

On success increment run ID, set tick 0, 1× paused, clear debt, poses, selection, follow, pinned sample, family, report, draft, stale notices and per-view scroll. Release per-run caches and fit. Open Overview with “Seed {seed} ready · paused”. Preserve display choices. An outstanding request remains owned by its originating run until drained. No automatic request, restart, retry, seed search or respawn.

## 7 · Diagnostics

Plate 04. Heading “Diagnostics” and “Measured at tick {n}” at 124. Totals, Recent rates, Deaths segmented at y148. Default Totals. Every counter here is global to one run. Never sum catches and deaths together.

| Local y | Totals |
|---|---|
| 234,251,284,318,352 | Population balance, divider, Founders, signed Births and negative Deaths. |
| 372 h48 | Check, “Living cells” and sum at x328. Compare `founders+births−deaths` with `len(cells)`, cap 220, food total ≤420, each kind ≤140, and the sum of cause counts with deaths. If invalid, replace with alert, “! Count mismatch”, pause, and expand a row per failed check with observed and expected. Keep export and review. Never correct the counters. |
| 470,492,542,578,614 | Cause of death, total right, 12 px proportional strip in Caught / Starved / Age order with 2 px sheet separators. Row icons triangle, diamond, circle. Counts at x222 and percentages at x344 to 0.1% from unrounded fractions. Empty uses wash and “—” for fractions. |
| 644,688,731,767,803 | Divider, Activity and elapsed s. Predator catches, Rock collisions and Mean energy. |
| 824 | Population means opens detail sheet, paired columns “Founders” and “Living”. Capture `metrics()` once at tick 0 even after sample rollover. Rows Energy, Inherited speed u/s, Sense u, Radius u, Half-angle rad, Longevity ×, Prey spacing u, Distinct brains and Highest generation. Label comparison “Population composition can change as cells die.” |

**Recent rates.** Use the current counter snapshot and the earliest retained sample at or after `max(0,tick−1200)`. Actual interval `D=(tick−sample.tick)/20`. Heading at 234 “Last {D:.2f} s”, then columns Metric, Change and / s at x0,216,344 baseline 278. Rows every 44 from 322 for Births, Deaths, Catches, Collisions, Net living, Food change. Show signed difference, then difference / D to three decimals. At 120 s on plate 04, 123 births, 118 deaths, 44 catches and 1,416 collisions in the last 60 s. If D=0 show “Waiting for simulation time” with dashes. Pausing holds both endpoints. No wall-time rates.

**Deaths.** At 234 show “{retained} of {total} deaths” and at 270 “Event time · newest first”. Reverse event insertion order. Virtual rows x0 y292 w344 h44, columns time with .05 s resolution, ID and Caught / Starved / Age. Event time is the tuple tick × DT, one step earlier than the first post-removal display. Keep first visible event anchored when new events arrive unless already at top. Unavailable records have a slashed marker. Enter opens retained family detail when available. Empty reads “No deaths recorded.” For an evicted anchor move to oldest retained row with “Earlier events expired”. Both secondary views retain the Population means footer.

## 8 · Terrain and environment

Plate 06 is read-only with three display toggles. Active seed generates **both** rock placement and food draws in sequence. No separate map seed or regeneration button. Rocks, markers and food are never draggable. Use all data even if the corresponding guide is hidden.

- Title Terrain. Baseline 124 “1,000 × 680 u · {n} seeded rocks”, spell out `len(obstacles)` from Zero to Five and use singular for One. Divider 150. Food niches y193 with total / 420 at x344. Headers y234, kind x0, center x206, grains x344. Rows y277,321,365 for A (220,210), B (770,250), C (530,520), mapped to `Food.kind=0,1,2`. Count by kind regardless of where a grain landed. At tick 2400 these are 37,39,42. Show zero counts explicitly.
- Spawn attempts 413 and Limit per kind 449. Each kind has capacity 140. Gaussian scatter has σ=140 u per axis before clamping to the 8 u margin. Copy at 492,515,538 in plate 06. The dashed radius is a reference length only. Each kind has a corresponding food size response. Never label the rings as a boundary, movement penalty, safe region, or a measured probability.
- Rule 564, Map layers 608. Switches at (292,637+56i) for Niche contours (on), Centers and spread (off), Reference grid (on). Toggles are session-only, survive replacement. Plate 06 has spread enabled. If off, focus or hover a kind row to preview its ring only, clear on leave. If on, all rings appear. On unavailable data disable that layer with “No centers recorded”. Rocks and grains always remain visible.
- Spread circles gold 1.5 dashed 6/6 at radius 140 u. Label A/B/C in 32 px sheet circle with gold border. First try 112 u north and place inward leader to within 12 u of origin. Search 24 angles clockwise in 15° increments for a free 32 px disc plus 2 px inset. Use the same clearance logic as selection. Omit colliding labels. With the sheet open, hovering a rock shows “Rock {placement index} · ({x}, {y}) · r {r} u”, two decimals. Cells have hit priority. Focus the rock key (rule 804, icon x14 y840, text baseline 846) and press Enter to open a keyboard list in placement order with those values and “Blocks food and opponent sight”. Empty reads “No rocks in this field”.

## 9 · Research and evidence

### 9.1 A deliberate local request

Keep `research_ai.Client.analyze` and `parse_reply` untouched. No connection on startup, hover, tab entry, export, step or retry timer. All application controls and world rendering continue during inference. Never send UI text, paths, display preferences, family index or digest to the model.

| State | Exact presentation and actions |
|---|---|
| Ready, plate 09 | “Local research”, then “Qwen · On request” at 124. Rule 150. Current snapshot at 194, elapsed, living, sampled brains, history rows at 238+36i. Explain the four components of `World.evidence()` at 395. Analyze ecosystem full width at y476. Rule 552, What comes back 596, explanation 638 and offline note (0,732,344,116). Ready indicates availability of the command only. |
| Pending | On activate, capture detached `evidence()`, run ID, tick, request serial and wall start once between steps. Freeze the four readings and title “Snapshot · tick {tick}”. Disable request. Text “Analyzing · {elapsed}s” once a second, then “Simulation continues locally.” One daemon worker and queue, no UI calls on worker. An older request still in flight reads “Finishing previous request”. |
| Valid | Replace content below heading with “Proposal · seed {s} · tick {n}” at 124. Observation at 180, wrapped plain text y216, Hypothesis 40 below its last baseline, text 36 lower, then “Next recipe” and all seven proposed values in recipe order. Use 24 px line pitch and 40 px rows. Mark changed fields. Pin Review proposal w200 and Analyze again w132 with gap 12. Review opens 6.1, never overwrites the draft just by reading. Reanalysis clears the prior report after deliberate activation. |
| Unavailable / invalid | Show alert at 150, “Local model unavailable” or “Response could not be validated”, followed by “The simulation is still available.” Retry requires a fresh click. Show no raw exception, headers, payload or paths. Disable proposal actions. |
| Stale / closed | Discard mismatched run or request serial before touching the current report. Release busy flag when the sole worker drains. “Previous response ignored” once. Closing the window never waits for inference or lets a result start a run. |

Evidence keys are `recipe`, `current`, `history=world.samples[-60::5]` (up to 12, **not** the chart) and `brain_samples` (first eight living cells in iteration order with id, generation, species, genome fingerprint, meals). Proposal text is untrusted plain text, 1–700 characters each as validated by the client. Preserve the existing one-request timeout and validation path. A valid response is a hypothesis to evaluate, never a success criterion.

### 9.2 Export evidence

Export evidence or Ctrl+E pauses stepping under a modal hold, retains the previous running state and captures one snapshot and digest at the same completed tick. Preserve the current desktop JSON shape, UTF-8, indent 2. Use the four evidence keys above plus `digest` and optional `research=asdict(valid_report)` only when from this run and available at capture. No schema additions, selected-cell dump, benchmark history, credentials or file paths. Do not present it as resumable.

Use a small pygame destination dialog to avoid a blocking native picker, legacy paths and Tk. Width min(560,W−48), height min(408,H−48), centered, common dialog shell from section 12. Title “Export evidence”. Rows at local y88 “Folder”, y112 input, y172 “Filename”, y196 input. Content inset 24. Blank folder initially with hint “Enter an existing folder”, default filename `genesis-seed-{seed}.json`. Next use remembers the last successful folder in memory only. Helper y270 “Snapshot only. This file cannot resume a run.” Cancel and Export, initial focus Folder, footer fixed. Scroll when short. Support direct keyboard entry and explicit paste. Never enumerate other directories. Path fields accept 4096 characters, trim outer whitespace, scroll horizontally. Require an existing absolute local folder, a single filename without a separator, traversal, Windows reserved name or illegal character. Append .json if suffix absent, reject other suffixes. Reject paths inside the packaged application directory. Respect OS write permissions. Existing files yield “File exists. Choose a new name.” Never overwrite.

Do file validation, serialization and exclusive creation off the render thread with one pending job. Hold the snapshot immutable. While writing disable submit, label “Exporting…”, defer close until completion. No retry loop. For invalid destination say “Choose an existing writable folder.” For write failure keep fields, “Export failed. Choose a new filename or folder.” Do not claim success for partial writes. On success return to invoking context and show “Evidence exported · tick {n}”. Cancel before submit writes nothing and restores the prior state. If launched from a comparison, retain that comparison's hold. Export of an extinct run is valid.

## 10 · Settings and first run

### 10.1 Settings

Plate 07. “Settings”, then “Display preferences for this lab.” at 124. Divider 150. Accessibility at 192. Interface scale 232 and segmented choice 100%, 125%, 150% at 252, default 100%. Apply immediately and keep selector focused. Reduce motion switch (292,323), label 342. Helper at 379 and 403 reads “Turns off ripples and camera easing. / The simulation clock stays unchanged.” Start on if Windows client-area animation is disabled, otherwise off. Fall back to off if unavailable. An explicit in-app choice wins.

Divider 433. View y476 with three 56 px rows centered at y520,574,628. Birth ripples default on, Fullscreen and Hide interface default off. Reduced motion forces effective ripples off, label Off, disabled, retaining the manual switch. Show F11 and I at x260 for the other two. Hide removes **all** chrome including the map tag, leaves ring, restores full-window camera bounds without changing center/zoom more than clamping requires. Show a persistent “Show interface · I” button (16,16,192,40) so the user can get back. Restore previous view and camera on return, retaining any pan while hidden. A field selection while hidden restores Inspect. F11 returns to previous size and monitor. On failure keep prior window and display “Fullscreen unavailable”.

Divider 672, Help 716. Keyboard shortcuts button at y748, Open guide at y804. Both are modal holds. Keyboard shortcuts uses a scrollable two-column list with headings in section 11 order, navigable by Tab through groups and closed with Escape or Done. Reveal the same guide as first run without resetting or charging elapsed time.

For the later implementation, isolate display preferences in `GENESIS/NeuralLab/display-v1.json` under Windows local application data. Store object `guide_seen` (false), `scale` (100), `motion` (“system”, “reduce”, “standard”), `ripples` (true). Validate types and choices, ignore unknowns, use defaults on missing or malformed data, no real writes in tests. Atomically replace only this preference record after an explicit change or first-run choice. A failure leaves choices active in memory, “Display choices apply this session only”. No telemetry, user world, path history, last recipe, model credentials or automatic world recovery in preferences. Smoke always uses in-memory preferences.

### 10.2 Onboarding

Plate 05 is an identification key, deliberately enlarged and labeled “Illustration · not to scale”. Enter on first interactive launch before the first tick. Render the actual launch recipe in the starting counts. No timed dismissal. Guide focus is trapped. The first Tab stop and initial outline are Explore paused. Start running is the visually primary choice, never the default Enter target. Skip guide and Escape enter paused. All three set guide seen. Reopening via Guide or F1 shows **Back to run** in place of the two start buttons, with the current seed, living counts and time. Escape and the top action return to prior focus and exact playback state.

| Reference geometry | Content |
|---|---|
| Mast h72 | Same mark. QUICK GUIDE baseline 41 at x252. Skip guide at (1240,16,176,40). No background navigation is reachable. |
| Key plate (24,96,728,840) | 1 px edge, water bands y0–64 and 786–840 locally. Use the `folio-art` geometry, radial registration marks, engraved prey at (318,316) ×2.9 rotated −26°, predator at (481,561) ×1.3 rotated −151°, six grains, leaders, and names as drawn. Plate captions are live text. |
| Text block x824 w536 | NEURAL ECOSYSTEM 173. “From one cell” at 258, italic blue “to the next.” 332. Two lead lines at 389/417. Three steps with rules at 454/550/646, numbers 01/02/03, titles Read the field, Slow down, Trace a family at 490/586/682 and explanations +29, inset 52. Use plate copy verbatim. |
| Decision | Rule 742, active recipe baseline 782, action row y812 h48. Widths 250 and 270, gap 16. Text overrun wraps before counts. If initialization fails stay on this page with “Couldn’t prepare the experiment”, disable starts and offer Retry and Close. |

For W≥1200 maintain 24 outer inset, key width `W−712` and height `H−120`. Clip art centered at uniform contain scale inside its caption bands. Redraw leaders and names at full text size. Keep prose x`W−616`, translate baselines by `(H−960)/2` when H≥880. For shorter windows keep typography, place copy in a scroll column starting y96 with up to 48 px top cushion and pin decisions 48 px above bottom, ensuring the sample line scrolls clear. Below 1200 replace large art with one 80-high horizontal key of the three labeled glyphs after the mast. Use one centered 536-wide text column. At heights below 720 reduce display to 36/44, lead to 16/24, 24 gap before steps. Pin actions 24 above bottom. Same keyboard and visibility rules as sheets.

## 11 · Camera, focus and complete keyboard map

### 11.1 Pointing and inspection

Use `Camera(1000,680)` with viewport from section 3. Base scale `b=min(viewport.w/1000,viewport.h/680)`. Center at (500,340), fit zoom 1. Zoom multiplier `1.2^wheel_steps`, steps clamped ±30, lower bound 1, upper `max(1,min(6,8/b))`. Percentage is round(100 × zoom). Wheel anchors world under pointer, plus/minus controls use viewport center. After resize or navigation clamp each axis if visible world span is smaller than world, otherwise center that axis. A fitted letterbox is inert to selection. Fit cancels follow. Pan by middle- or secondary-button drag subtracts pixel displacement divided by scale from camera center. Capture until matching release or focus loss, even over the sheet. Ignore motion below 4 px. No inertia.

Primary click within 4 px of down position tests the displayed pose in screen coordinates. Candidate radius max(12, rendered body radius+3). Nearest center wins, then lower ID. Repeated click within 4 px and 500 ms cycles the still-live original candidates in distance order, skipping losses. Hover 450 ms for opaque species, ID, generation and energy hint. Empty field click clears selection and follow, keeps destination. Outside field and chart consume no map gesture. A selected live cell opens Inspect / Lineage. Same subject keeps its subtab. Do not pause, zoom or pan just for a click. Keyboard or relative selection outside the viewport recenters once without changing zoom. A double click is two picks, never a run command.

Follow targets the selected live ID. At fit, engage zoom min(1.728,max_zoom) and center so motion is visible. Then use `Camera.follow` with factor `1−exp(−8 × real_seconds)` on the interpolated pose while running. Pause freezes follow at the committed pose, explicit Step recenters once. With reduced motion use a central 60% safe rectangle and snap to center only on leaving it. No continuous easing. Pan, manual zoom, Fit, new subject, death or replacement releases follow. Changing sheets alone does not. Disabled Follow explains “Select a living cell first”.

### 11.2 Routing and shortcuts

Priority is OS close/resize, blocking modal, open menu, focused editor, focused list/chart or button, global shortcuts, field. Only the top recipient handles an event. Wheel routes to the region under pointer, never bubbles from a panel at its scroll limit. Release captures on focus loss. Tab order follows visible reading order, mast → playback → field → chart → sheet header, body and pinned actions → visible toast → mast. F6 jumps regions, Shift reverses. Roving groups have one stop, arrow moves within, Home/End reach ends. Skip disabled controls, keep explanatory copy accessible by focusing the group. Set initial focus on field when entering an experiment. Restore the invoking control after menus, dialogs and hide. A disappearing target sends focus to its section heading.

| Context | Key | Action |
|---|---|---|
| Global | Space | Toggle playback unless a focused action consumes Space. P always toggles outside editors and modals. |
| Global | Period `.` | One tick only while paused. Ignore key repeat. |
| Global | 1, 2, 4 | Choose 1×, 2×, 4×. Number row or keypad. |
| Global | Alt+1 through Alt+7 | Overview, Inspect, Recipe, Diagnostics, Terrain, Research, Settings, respectively. Restore chrome if hidden. |
| Global | N, R | Open Recipe and increment draft seed once, or review repeat of current run. N never submits. |
| Global | Ctrl+E | Export evidence. No Ctrl+S or Ctrl+L binding. |
| Global | F1, Shift+/, F11, I | Guide, keyboard help, fullscreen, hide/restore interface. |
| Global | F, Home, + or =, − | Toggle follow, Fit, zoom in, zoom out. Also keypad plus/minus. Physical minus key. |
| Global | [ and ] | Previous and next living ID, wrap. With no selection choose last and first respectively. |
| Field focus | Arrows, Shift+Arrows | Pan viewport toward arrow by 48 px per press, 144 with Shift. Repeat after 300 ms at 12 Hz. At fit no-op. |
| Field focus | Enter | Open current selection or inspect first cell. |
| UI | Tab / Shift+Tab, F6 / Shift+F6 | Next/previous control or region. Menus and blocking dialogs trap focus. |
| Controls | Enter or keypad Enter, Space | Activate focused button, switch, tab or row. Enter selects a list item. Space on a field or chart toggles play. |
| Groups and lists | Arrows, Home, End | Move within options, relatives, rows or chart. Segments apply instantly. Dropdown and relative list wait for Enter. |
| Body focus | Page Up, Page Down, Ctrl+Home, Ctrl+End | Scroll one page, beginning, end. Keep focused control visible or move focus to first fully visible item. |
| Text editing | Left/Right, Home/End, Shift extension, Ctrl+A/C/X/V | Move, extend selection, select all, copy, cut, plain text paste. Use SDL text input, never process both text and keypress as digits. |
| Text editing | Backspace/Delete, Up/Down, Tab, Enter, Escape | Delete, nudge numeric fields, commit and advance, commit and leave, revert and leave. Consume every other printable key locally. |
| Toast | Ctrl+Shift+M, Enter, Escape | Focus current notice, activate focused action, dismiss. |
| Dismiss | Escape | In order cancel top modal or popover, revert edit, dismiss focused toast or chart pin, restore hidden interface, hide narrow sheet, stop follow, clear selection, return to Overview. At rest do nothing. |
| Window | Alt+F4 or window close | At tick 0 without draft or report close directly. Otherwise “Close this experiment?” with Cancel focused, Export first and Close. Close discards in-memory results. A second close request focuses the dialog. |

In guide and confirmations Escape uses the specified safe route. Only OS close interrupts an editor. Action shortcuts ignore repeats. All experiment commands have visible equivalents. The field supports arrow keys as an alternative to dragging. No shortcut submits inference, confirms a replacement implicitly, or changes a draft without showing it. Unlisted keys have no action.

## 12 · Time, feedback and overlays

### 12.1 Simulation states

Keep three clocks separate. Use monotonic wall time for interface durations. Charge only foreground running time to the fixed-step accumulator. Use completed tick count for all scientific labels and records. UI holds freeze stepping and preserve prior play/pause and rate. Clear the wall delta on exit from a hold. Do not silently charge readers for time in a modal.

| State or transition | Steps, rendering and feedback |
|---|---|
| Running | Accumulate `elapsed × rate`, process complete 50 ms steps in order. Maintain previous and current observed poses. Linear position interpolation by residual / DT, shortest signed angle across ±π. Newborns use their first actual pose, deaths leave immediately. Update counters without tween. HUD always describes the most recent completed tick, map may lag by less than one tick. |
| Birth | For each newly observed child show a 1.4 px unfilled species ring, radius 8→20 px linearly over 240 ms of running presentation time, centered on first observed pose. Cap at 48 rings, evict oldest by birth tick then ID. No particle RNG or speculative eating, reward or death effects. No global flash. |
| Pause | Stop before another tick. Present the committed pose immediately, clear decorative ripples, freeze history and the tick. Change Pause to Play and double ring to twin bars in the same frame. Step enables. Inspect, settings, zoom, hover and asynchronous responses still work. |
| Step | One release or non-repeated period while paused calls the complete observer path exactly once. Stay paused. Present current pose with no interpolation or ripple. Add 0.05 s regardless of chosen rate. Update history only on a real sample boundary. Show a 2 px blue rule under the tick for 240 ms and “+1 tick” beside it for 600 ms if room. The tick itself is the receipt when space is limited. Repeated intentional steps restart that single receipt. |
| Play / rate | Set previous pose to current to prevent rewind. Resume from preserved sub-tick remainder. Changing rate affects future elapsed time only. Selected segment and tick advance communicate rate. |
| Overload | Process at most four ticks per event-pump slice. Retain funded, incomplete work. If behind by ≥250 ms simulated, show “Catching up” in state position, cap additional wall accrual while in backlog hold and report “Wall pacing suspended”. Continue draining existing funded ticks. Return to normal below one step. An explicit pause freezes any pending debt, resumed only on Play. Never drop a funded tick or change DT to chase frame rate. |
| Hidden / minimized | Hidden chrome leaves time running. Window minimization or focus loss holds at the committed pose and releases pointer capture. On return remain paused if previously playing, with “Paused while away”. An ordinary internal sheet change never holds. |
| Reduced motion | Every interaction duration becomes 0, same final colors and text. Disable ripples, easing, sliding, underline animation and decorative movement. User-controlled zoom is direct. Keep essential cell motion while running, allow pause or stepping. Static step receipt lasts 600 ms. No blink or repeated flash. |

### 12.2 Feedback hierarchy

The sheet always contains the actionable failure. Notices summarize events without moving keyboard focus. No audio, background model-status pulse, routine per-birth notifications or celebratory score. The default success state is simply the new value.

- **Hint** after 450 ms hover or immediately on keyboard focus for icon, units, clipped value or unavailable reason. Sheet fill, ink 14/20, 12 pad, max 320 wide. Anchor below control +8, flip above, clamp to client with 8 inset. Pointer may enter it, dismiss on focus exit, 100 ms after leaving both or Escape. Never the sole explanation of an error.
- **Notice** at x24 with bottom 16 above the field's bottom, width min(416,field width−32), h64 minimum. Sheet, 1 px edge, 4 px leading rule, symbol center x24, text x48 in 16/24, end padding 56, 40 px close target at right. Add 24 per wrapped line up to three, then Details action to read full text. Move the notice to top +16 if it would cover selection. No transparency. Info uses blue “i”, success prey check, caution gold “!”, error rust “!” on alert. Text and symbol encode severity separately.
- Slide in from 8 px below over 160 ms out, exit down 8 over 120 ms in. Keep one visible and three queued. Same run and key coalesce with newest count. Errors preempt info, then FIFO within priority. Drop oldest queued info before warning. Every error also persists inline until resolved. Success/info 5 s, caution 8 s, error remains until dismissed or resolved. Use wall time even on pause, suspend while hovered, focused, behind a modal or hidden. Keep relevant failures visible when chrome returns. Escape on focused notice restores prior focus.
- Death of selection gives “#{id} died · {cause}” with optional “Follow stopped”. Species loss gives “{species} extinct”. Both lost replaces these by “Run ended · no living cells”. No duplicate species message for zero seeded predators. Research completion gives “Proposal ready” and Review opens Research. File, preference, validation and camera outcomes use their own section's text.

### 12.3 Shared overlay geometry

All secondary detail sheets replace the local body, with Back at (0,20,88,40), title baseline 108, headings y152, content beginning y172 with 44-high rows and 16 px type. Inset 0 within existing 344. Two-column values right at 344, wrap to a second line if the gap would be under 12. Tables split available width equally after a 112 label column unless specified. Weight table uses x0,56,148,344 (last right-aligned). Reserve the same 80 footer when actions exist. Back restores scroll and focus. Such details are nonblocking, except measurements in an explicitly held modal.

Confirmation dialogs center in the client, width min(560,W−48), height min(576,H−48), sheet, 8 radius, edge plus offset from section 2. Underlying controls stay visible and inert, no scrim behind type. Dialog heading 23 baseline 44 inset 24. Explanation at 80, scroll body to bottom−88. Comparison table labels occupy 156, remaining columns split equally. Pin 40-high buttons at bottom−64 in listed order in equal columns separated by 12. Destructive action rust with sheet text, ink on hover, down on press. Cancel initial focus. Escape cancels. Keep Enter scoped to focused action. In nested holds restore the outer dialog and focus before resuming. A popover closes on outside click and consumes that click. Help width min(720,W−48) height min(720,H−48). All overlays share clipping, scroll routing and visible focus rules.

## 13 · Pygame performance contract

**Proposed acceptance budget.** At 1440 × 960, 100% UI, Fit, 1×, 220 visible cells, 420 grains, five rocks, guides on, 48 bounded birth rings and an open sheet, target sustained **60 displayed FPS** with 20 completed ticks per simulated second. On Windows software display, p95 active frame work ≤16.67 ms including event handling and flip, excluding intentional limiter sleep. No claim at 4×, at higher DPI, on other hardware or for the present Tk code.

| Active cost envelope on a tick frame | ms |
|---|---:|
| Input, routing and bounded response poll | 0.45 |
| One `World.step` including any mandatory engine sample | 9.00 |
| Pose diff, family index and readouts | 1.15 |
| Clear and prepared field blit | 0.75 |
| Food, cell sprites, ring effects and sense overlay | 2.35 |
| Cached chrome, plot, typography and active sheet | 1.40 |
| Display present | 0.95 |
| Reserve | 0.62 |
| **Total** | **16.67** |

- Single pygame window and display thread. Fixed time independent from rendering, no Tk, embedded browser, GPU shaders, runtime SVG parsing, inference on a tick or recursive redraw. Render dirty paused frames only, pump events and replies at least 30 Hz while idle. Resume at 60 Hz on input. Batch visible sprite blits, avoid viewport copies for ordinary overlays. No per-frame full-world scan for every individual.
- Reuse `surface_cache` LRU on final converted alpha surfaces, keyed by immutable values. Cell pool 1,024 entries / 16 MiB combined. Key (species, paddle pose 0…2 or 0 for hunters, snapped display radius, heading index 0…47, device scale bucket). Integer radius to 20, then nearest even, at most 90 logical at max scale. Grain/rock pool 128 / 4 MiB keyed by kind or rock, radius, scale. Small text and icons 1,536 / 8 MiB keyed by face, size, weight, text, foreground and device scale. Skip caching arbitrary report lines beyond the visible page. Plate artwork 8 / 8 MiB. Charge actual pitch × height, bypass individual oversize surfaces. Build at 2× and downsample once on a miss. Use exact scale IDs per resize generation, clear DPI-specific caches on a DPI change.
- Static contours and hatch masters cached independently of poses. Background and last viewport composite together ≤20 MiB at reference. Crop before scaling, never allocate a zoomed world. On larger screens use clipped 512 × 512 tiles under the same budget. Plot and sheet backing surfaces ≤8 MiB. Total persistent visual caches ≤64 MiB excluding display, model and transient work. Iterate visible items only for blits. Reuse one clip-local overlay, no full-frame blur. Invalidate map only on viewport or camera transform, new world, changed layer or scale. Rebuild chart by last sample tick and visible time range. On history rollover invalidate even when row count is unchanged.
- Count births and losses on **every** step, including 4× catch-up. Reuse `samples[-1]` at its tick. Cache remaining `metrics()` reads once per needed tick, compute only visible aggregates between samples, and refresh exact reads on pause, step, research or export. No digest, genome hashing for every cell, network edge construction for unselected cells, file I/O or model work per frame. Cache diagram edge topology by genome until subject changes. Validate that observer actions preserve equal-tick digests.
- If p95 misses, first suppress new ripples, then omit decorative minor contour strokes during pan. Restore after 120 consecutive under-budget frames. Show “Reduced effects · frame time” once per episode. Never suppress food, cells, values, selection, pending events or steps. **An adaptive fallback run does not pass the full-effects budget.** Report simulation and draw bottlenecks separately.
- Future measurement on Windows: log CPU, display size, monitor scale, refresh, Windows build, Python, pygame, SDL and revision. Use a deterministic in-memory render fixture with 220 cells and 140 grains of each kind, all in view, plus synthetic observer rings. Exercise actual step timings independently from a fixed near-cap recipe state, resetting only outside timed intervals. For a combined pass replay measured full-cap one-step states, feed the same frame inputs to both builds, include input handling and flip, and separately report the cost of restoring the fixture outside the measured interval. Also run natural 1× and 4× continuously with counts logged, no artificial refill. For each of Overview and Network do 120 warm frames then 1,800 measured frames, three repetitions. Record elapsed, effective FPS, missed presents, p50/p95/p99 by phase, peak cache bytes, hit rate, steps due/completed, debt, effects fallback and final equal-tick digest. Count a reference pass only if all three runs average ≥59.5 FPS, meet the p95 budget with no fallback, and accrue no sustained lag. An uncapped drawing loop, legacy benchmark or headless speed cannot certify this.

## 14 · Implementation map for the next phase

Keep imports relative under `genesis/`. All filenames below are relative to that directory unless prefixed `tests/`. **Change** replaces the named implementation in place. **Add** means a new module, function or method. **Use** preserves the existing implementation. Keep one `Lab` controller owning run identity, focus, view state and the event loop. Sheets return commands, never a mutated world. All changes below are for the implementation phase.

| Specification and plate | Exact code destination | Acceptance owner |
|---|---|---|
| 1.1–1.2 launch and separation | **Change** `neural_app.main`, `Lab.__init__` and `Lab.close` for pygame startup, resizable display, clean quit and five-step smoke. **Use** `__main__.py` dispatch and `neural_cli.main` as-is. Defer graphical imports until needed. | `tests/test_neural_shell.py` |
| 1.3–1.4 detached values | **Add** `lab_observer.py: RunView.capture, RunView.on_step, RunView.at_tick, RunView.founders`. **Use** `neural.World.metrics`, `World.sample`, `World.evidence` and `World.digest`, `Recipe.parse` and `Genome.fingerprint` unchanged. | `tests/test_lab_observer.py` |
| 2.1–2.3, 15 tokens and accessibility | **Add** `lab_style.py: COLORS, TYPE, SPACE, RADII, MOTION, resolve_face, draw_text, wrap_lines, contrast_ratio, focus_rect`. Replace Tk globals in `neural_app.py`. | `tests/test_lab_style.py` |
| 2.4 artwork, 05 and 11 | **Add** `lab_art.py: flatten_curve, mark, glyph, engraving, predator_detail, key_plate`. Translate the named path groups once. No distribution of reference SVGs in the app. | `tests/test_lab_render.py` |
| 3.1–3.2 geometry, 01 and 10 | **Add** `lab_layout.py: Layout.measure, Layout.sheet, Layout.place_overlay, ScrollRegion.layout, ScrollRegion.reveal, ScrollRegion.hit`. **Change** `Lab.scale` to delegate to `Camera.scale`. | `tests/test_lab_layout.py` |
| 4.1 common input and controls | Replace `Lab.title` and `Lab.button` with **added** `lab_controls.py: button, segments, switch, text_field, menu, detail_rows, control_state` and `lab_input.py: Focus.route, Focus.move, EditBuffer.handle`. | `tests/test_lab_input.py` |
| 4.2 field, 01,02,06 | **Change** `Lab.draw` to compose **added** `lab_field.py: FieldPainter.prepare, draw_water, draw_rocks, draw_food, draw_cells, draw_sense, draw_selection, place_tag, draw_rulers`. **Use** `camera.Camera`, no legacy renderer. | `tests/test_lab_render.py` |
| 4.3 HUD and history, 01 | **Change** `Lab.draw_chart` to call **added** `lab_overview.py: draw_mast, draw_transport, draw_census, plot_samples, draw_history, history_cursor, terminal_state`. | `tests/test_lab_telemetry.py` |
| 5.1 family and traits, 02 | **Add** `lab_family.py: FamilyIndex.seed, observe, prune, ancestry, children, deltas` plus `lab_inspect.py: inspect_cell, draw_lineage, draw_relative, draw_family_list, change_subject`. | `tests/test_lab_family.py` |
| 5.2 activations, 08 | **Change** `Lab.draw_brain` to call **added** `lab_network.py: weight_rows, visible_edges, draw_network, draw_weights, channel_label`. **Use** `Genome.activate` ordering without invoking it for display. | `tests/test_lab_network.py` |
| 6 draft and 6.1 confirmation, 03 and 10 | **Change** `Lab.new_seed` to edit only, `Lab.apply_report` to stage a review and `Lab.restart` to perform a validated swap. **Add** `lab_recipe.py: Draft.from_recipe, set_value, increment_seed, validate, diff, draw_recipe, draw_comparison, confirm_start`. | `tests/test_lab_recipe.py` |
| 7 diagnosis, 04 | **Add** `lab_diagnostics.py: reconcile, recent_rates, death_rows, draw_totals, draw_rates, draw_deaths, draw_means`. | `tests/test_lab_diagnostics.py` |
| 8 environment, 06 | **Add** `lab_terrain.py: grain_counts, draw_terrain, draw_spread, rock_rows, set_layer`. **Use** `neural.NICHES` and actual `World.obstacles`. | `tests/test_lab_terrain.py` |
| 9.1 request and report, 09 | **Change** `Lab.analyze, Lab.poll, Lab.show_report`. **Add** `lab_research.py: RequestState.begin, accept, discard, draw_research, draw_proposal, safe_error`. **Use** existing `research_ai.Client.analyze` and `research_ai.parse_reply`. | `tests/test_lab_research.py` |
| 9.2 export | **Change** `Lab.export`. **Add** `lab_export.py: capture_evidence, validate_destination, draw_export, write_exclusive, poll_export`. Use current neural JSON shape only. | `tests/test_lab_export.py` |
| 10.1 preferences and help, 07 | **Add** `lab_settings.py: DisplayPrefs.load, save, apply, draw_settings, draw_help, set_fullscreen, set_chrome` and `lab_style.py: system_motion`. | `tests/test_lab_settings.py` |
| 10.2 guide, 05 | **Add** `lab_guide.py: Guide.open, layout, draw, dismiss`. Call once before first interactive step and from Guide. | `tests/test_lab_guide.py` |
| 11.1 camera and picks | **Change** `Lab.select`. **Add** `lab_camera.py: pick_pose, cycle_hits, zoom, pan, fit, follow, release_target` wrapping **unchanged** `Camera.resize/world_to_screen/screen_to_world/zoom_at/pan/fit/follow`. | `tests/test_lab_camera.py` |
| 11.2 keyboard | **Add** `lab_input.py: COMMANDS, dispatch, escape, move_region, route_wheel, draw_shortcuts`. Feed the same command table to help and event dispatch. | `tests/test_lab_input.py` |
| 12.1 fixed-step loop | **Change** `Lab.render_loop, Lab.toggle, Lab.set_rate`. **Add** `lab_clock.py: Playback.advance, step_once, hold, release, set_rate` and `lab_field.py: PoseBuffer.observe, interpolate, ripple_batch`. Call `World.step` exactly once per funded step. | `tests/test_lab_clock.py` |
| 12.2–12.3 feedback | **Add** `lab_overlays.py: Notices.push, update, draw, Hint.place, ModalStack.push, pop, draw_dialog, restore_focus`. | `tests/test_lab_overlays.py` |
| 13 budgets | **Use** `sprite_cache.surface_cache` unchanged. **Add** `lab_field.py: cell_surface, food_surface, rock_surface, visible_blits, invalidate`, `lab_style.py: label_surface` and `tools/benchmark_neural_ui.py: fixture, run_frames, report`. | `tests/test_lab_cache.py` plus Windows timing run |
| 16 acceptance | **Add** `tests/lab_fixtures.py: world_at, input_event, fake_report, render_plate` and plate/contract cases below. Keep `tools/neural_benchmark.py` and `tests/test_neural.py` unchanged as independent controls. | Neural test discovery and matched benchmark |

Build sequence for a bounded implementation is shell + time + read-only field, then interaction + inspector, then trials + evidence, then guide + accessibility + certification. Run isolation and replay checks after each slice. No step in this map requires changing legacy desktop files, the neural simulation or the AI service.

## 15 · Accessibility and contrast audit

### 15.1 Reading and operating

Target WCAG 2.2 AA criteria applicable to the rendered interface. Native assistive technology still needs separate testing. Minimum 14 logical px for every text element, default 16, no tiny chart annotations. Do not scale text by map zoom. Use scale options and reflow from section 3. Keep 24 × 24 minimum targets including the chart band, list items and switches, default 40 or more. Small cells share a spatial canvas. Provide 12 px pick radius, overlap cycling and a complete living-ID keyboard sequence so precision pointing is unnecessary. Give every gesture a keyboard equivalent. No time-limited choice.

- Identify prey by the blunt head and four paddles in every pose. Keep the circular plot endpoint and solid line. Predators use cleft arrowhead, triangular endpoint and broken line. Grains A/B/C use disc, diamond and ring. Check these shapes at map scale in monochrome against plate 11. Use explicit text keys and quantities. Separate adjacent bar segments with a sheet line and repeat the numbers. Do not infer values from adjacent hues.
- Encode weight sign with dash pattern and signed numbers, magnitude with width and table values. Support viewing the plot numerically. Status words accompany check, warning, playback and failure icons. Active destinations and speed have a spatial underline. Mutations have signs with no “good” or “bad” class. Use a visible focus gap even on the primary fill. Retain these distinctions in monochrome, protanopia, deuteranopia and tritanopia checks.
- Honor reduced motion before onboarding. No flicker, flashing alert, moving focus target, automatic scrolling to new data against a reader's position or reliance on animation/sound. All historic observations, help and errors stay readable while paused. Avoid using decorative map lines as the only indicator of a dimension.
- Match controls to stable IDs, roles, labels, values, checked and disabled states in the focus model. List text equivalents for observations, including channel names and numeric weights. A pygame surface alone exposes no automatic Windows UI Automation tree. Keyboard parity, Narrator behavior and OS contrast themes need separate native verification before making an accessibility claim. No unsupported screen-reader assurance.

### 15.2 Allowed paint pairs

WCAG relative luminance from sRGB channel `c=byte/255` is `q(c)=c/12.92` when `c≤0.04045`, otherwise `((c+0.055)/1.055)^2.4`. Then `L=0.2126q(R)+0.7152q(G)+0.0722q(B)`. Compute `(max(L1,L2)+0.05)/(min(L1,L2)+0.05)` before rounding. Entries below are ratios to 1, rounded to two decimals for display. Compare unrounded results to 4.5 for all text, including large type and disabled copy, 3 for visual control boundaries and informative marks. Flat opaque pairings are intentional. Antialias fringe pixels are not foreground paint tokens.

| Class | Explicit permissions |
|---|---|
| Ordinary type and icons | ink, muted, blue, prey, rust or gold on paper, sheet, wash, hover, active, alert, water, bay or deep. Weakest permitted text is rust on deep at 5.12. No text directly over tide marks, texture, decorative glyphs or uncontrolled pixels. |
| Inverse type | sheet on blue (8.23), ink (13.96), down (11.59) or rust (6.65) only. Selection gets an opaque plate. |
| Meaningful outlines | edge on paper 4.12, sheet 4.46, wash 3.69, hover 3.85, active 3.49, alert 3.81, water 3.93, bay 3.74 and deep 3.43. Over a decorative line use muted for required contrast. Blue focus on the same grounds is at least 6.34. |
| Biological marks | prey on jade 3.64, rust on clay 3.06, gold on grain 3.83. On water, bay, deep and tide these outlines all exceed 4.1. Plate 11 uses ink on sheet (13.96) for the monochrome check. Direction is conveyed by body shape and contrast outline. Sheet glints, minor stipple and internal detailing are decorative. |
| Prohibited or incidental | All other pairs below are reference values, **not** permission to render text. Edge on sheet is below 4.5. Rule, tide, decorative hatch, tints, bar interiors and cast offsets must carry no information alone. Do not use lightened text on colored fills. |

### 15.3 Complete sRGB pair matrix

All 22 foregrounds × 22 backgrounds are included, even unused and failing combinations. The three tables partition the **background** columns. Rows are foreground. A diagonal 1.00 is intentional.

| Foreground ↓ / Ground → | paper | sheet | wash | hover | active | alert |
|---|---:|---:|---:|---:|---:|---:|
| paper | 1.00 | 1.08 | 1.12 | 1.07 | 1.18 | 1.08 |
| sheet | 1.08 | 1.00 | 1.21 | 1.16 | 1.28 | 1.17 |
| wash | 1.12 | 1.21 | 1.00 | 1.04 | 1.05 | 1.03 |
| hover | 1.07 | 1.16 | 1.04 | 1.00 | 1.10 | 1.01 |
| active | 1.18 | 1.28 | 1.05 | 1.10 | 1.00 | 1.09 |
| alert | 1.08 | 1.17 | 1.03 | 1.01 | 1.09 | 1.00 |
| ink | 12.89 | 13.96 | 11.53 | 12.03 | 10.93 | 11.92 |
| muted | 6.34 | 6.87 | 5.67 | 5.92 | 5.38 | 5.86 |
| blue | 7.60 | 8.23 | 6.80 | 7.10 | 6.45 | 7.03 |
| down | 10.70 | 11.59 | 9.57 | 9.99 | 9.08 | 9.90 |
| prey | 6.57 | 7.11 | 5.88 | 6.13 | 5.57 | 6.07 |
| rust | 6.14 | 6.65 | 5.49 | 5.73 | 5.20 | 5.67 |
| gold | 6.16 | 6.67 | 5.51 | 5.75 | 5.22 | 5.69 |
| edge | 4.12 | 4.46 | 3.69 | 3.85 | 3.49 | 3.81 |
| rule | 1.38 | 1.49 | 1.23 | 1.29 | 1.17 | 1.28 |
| water | 1.05 | 1.13 | 1.07 | 1.02 | 1.13 | 1.03 |
| bay | 1.10 | 1.19 | 1.02 | 1.03 | 1.07 | 1.02 |
| deep | 1.20 | 1.30 | 1.07 | 1.12 | 1.02 | 1.11 |
| tide | 1.47 | 1.59 | 1.31 | 1.37 | 1.25 | 1.36 |
| jade | 1.80 | 1.95 | 1.61 | 1.68 | 1.53 | 1.67 |
| clay | 2.01 | 2.17 | 1.80 | 1.87 | 1.70 | 1.86 |
| grain | 1.61 | 1.74 | 1.44 | 1.50 | 1.36 | 1.49 |

| Foreground ↓ / Ground → | ink | muted | blue | down | prey | rust | gold | edge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| paper | 12.89 | 6.34 | 7.60 | 10.70 | 6.57 | 6.14 | 6.16 | 4.12 |
| sheet | 13.96 | 6.87 | 8.23 | 11.59 | 7.11 | 6.65 | 6.67 | 4.46 |
| wash | 11.53 | 5.67 | 6.80 | 9.57 | 5.88 | 5.49 | 5.51 | 3.69 |
| hover | 12.03 | 5.92 | 7.10 | 9.99 | 6.13 | 5.73 | 5.75 | 3.85 |
| active | 10.93 | 5.38 | 6.45 | 9.08 | 5.57 | 5.20 | 5.22 | 3.49 |
| alert | 11.92 | 5.86 | 7.03 | 9.90 | 6.07 | 5.67 | 5.69 | 3.81 |
| ink | 1.00 | 2.03 | 1.70 | 1.20 | 1.96 | 2.10 | 2.09 | 3.13 |
| muted | 2.03 | 1.00 | 1.20 | 1.69 | 1.04 | 1.03 | 1.03 | 1.54 |
| blue | 1.70 | 1.20 | 1.00 | 1.41 | 1.16 | 1.24 | 1.23 | 1.85 |
| down | 1.20 | 1.69 | 1.41 | 1.00 | 1.63 | 1.74 | 1.74 | 2.60 |
| prey | 1.96 | 1.04 | 1.16 | 1.63 | 1.00 | 1.07 | 1.07 | 1.59 |
| rust | 2.10 | 1.03 | 1.24 | 1.74 | 1.07 | 1.00 | 1.00 | 1.49 |
| gold | 2.09 | 1.03 | 1.23 | 1.74 | 1.07 | 1.00 | 1.00 | 1.49 |
| edge | 3.13 | 1.54 | 1.85 | 2.60 | 1.59 | 1.49 | 1.49 | 1.00 |
| rule | 9.34 | 4.59 | 5.51 | 7.76 | 4.76 | 4.45 | 4.46 | 2.99 |
| water | 12.30 | 6.05 | 7.26 | 10.21 | 6.27 | 5.86 | 5.88 | 3.93 |
| bay | 11.70 | 5.76 | 6.90 | 9.72 | 5.97 | 5.57 | 5.59 | 3.74 |
| deep | 10.74 | 5.29 | 6.34 | 8.92 | 5.48 | 5.12 | 5.13 | 3.43 |
| tide | 8.77 | 4.32 | 5.17 | 7.28 | 4.47 | 4.18 | 4.19 | 2.80 |
| jade | 7.15 | 3.52 | 4.22 | 5.94 | 3.64 | 3.40 | 3.42 | 2.28 |
| clay | 6.42 | 3.16 | 3.79 | 5.33 | 3.27 | 3.06 | 3.07 | 2.05 |
| grain | 8.01 | 3.94 | 4.73 | 6.65 | 4.08 | 3.82 | 3.83 | 2.56 |

| Foreground ↓ / Ground → | rule | water | bay | deep | tide | jade | clay | grain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| paper | 1.38 | 1.05 | 1.10 | 1.20 | 1.47 | 1.80 | 2.01 | 1.61 |
| sheet | 1.49 | 1.13 | 1.19 | 1.30 | 1.59 | 1.95 | 2.17 | 1.74 |
| wash | 1.23 | 1.07 | 1.02 | 1.07 | 1.31 | 1.61 | 1.80 | 1.44 |
| hover | 1.29 | 1.02 | 1.03 | 1.12 | 1.37 | 1.68 | 1.87 | 1.50 |
| active | 1.17 | 1.13 | 1.07 | 1.02 | 1.25 | 1.53 | 1.70 | 1.36 |
| alert | 1.28 | 1.03 | 1.02 | 1.11 | 1.36 | 1.67 | 1.86 | 1.49 |
| ink | 9.34 | 12.30 | 11.70 | 10.74 | 8.77 | 7.15 | 6.42 | 8.01 |
| muted | 4.59 | 6.05 | 5.76 | 5.29 | 4.32 | 3.52 | 3.16 | 3.94 |
| blue | 5.51 | 7.26 | 6.90 | 6.34 | 5.17 | 4.22 | 3.79 | 4.73 |
| down | 7.76 | 10.21 | 9.72 | 8.92 | 7.28 | 5.94 | 5.33 | 6.65 |
| prey | 4.76 | 6.27 | 5.97 | 5.48 | 4.47 | 3.64 | 3.27 | 4.08 |
| rust | 4.45 | 5.86 | 5.57 | 5.12 | 4.18 | 3.40 | 3.06 | 3.82 |
| gold | 4.46 | 5.88 | 5.59 | 5.13 | 4.19 | 3.42 | 3.07 | 3.83 |
| edge | 2.99 | 3.93 | 3.74 | 3.43 | 2.80 | 2.28 | 2.05 | 2.56 |
| rule | 1.00 | 1.32 | 1.25 | 1.15 | 1.06 | 1.31 | 1.45 | 1.17 |
| water | 1.32 | 1.00 | 1.05 | 1.14 | 1.40 | 1.72 | 1.92 | 1.54 |
| bay | 1.25 | 1.05 | 1.00 | 1.09 | 1.33 | 1.64 | 1.82 | 1.46 |
| deep | 1.15 | 1.14 | 1.09 | 1.00 | 1.22 | 1.50 | 1.67 | 1.34 |
| tide | 1.06 | 1.40 | 1.33 | 1.22 | 1.00 | 1.23 | 1.37 | 1.09 |
| jade | 1.31 | 1.72 | 1.64 | 1.50 | 1.23 | 1.00 | 1.11 | 1.12 |
| clay | 1.45 | 1.92 | 1.82 | 1.67 | 1.37 | 1.11 | 1.00 | 1.25 |
| grain | 1.17 | 1.54 | 1.46 | 1.34 | 1.09 | 1.12 | 1.25 | 1.00 |

## 16 · Verification and handoff

### 16.1 Measured evidence in this design pass

Local checkout HEAD `483eb1810725fba7c520a6baaf58a96511af22b5`, already dirty. Python 3.13.5 via `python3 -B`, no bytecode writes. Two matching invocations of `tools.neural_benchmark.main` with `--seeds 42 43 44 --seconds 120` and default recipe. The output writer was intercepted in memory so the checkout's existing artifacts were left alone. No changes to stepping, metrics or digest. Both passes had 2,400 ticks per seed, 90 prey, 8 predators, 22 attempts/s, mutation 0.12, pressure 1.00, balanced. Elapsed seconds measure only the headless benchmark.

| Seed | Wall s A / B | Prey / predators | Grains | Births / deaths | Caught / starved / age | Collisions | G max | Mean energy | Spacing u | Distinct brains |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|
| 42 | 18.800 / 16.274 | 174 / 8 | 118 | 260 / 176 | 94 / 39 / 43 | 1,791 | 6 | 85.02 | 21.75 | 182 |
| 43 | 16.062 / 15.493 | 152 / 14 | 230 | 252 / 184 | 117 / 47 / 20 | 976 | 6 | 81.75 | 25.32 | 166 |
| 44 | 15.955 / 15.316 | 139 / 12 | 145 | 239 / 186 | 112 / 40 / 34 | 336 | 6 | 85.55 | 23.10 | 151 |

| Seed | Identical A and B final digest |
|---|---|
| 42 | `a46a42cdb71cc2f068929259218262b395855bea4326e2252f7fd9ac66903090` |
| 43 | `846546d9ca840c1d2bb174619af65322d6b59575f100ed5fbfa2d3070b2d0518` |
| 44 | `4b541709d46f1e2d15b450f5685d25b8053653b12678a5b639b131bb8be204ba` |

Neither species had a first-empty second in any of the six measured runs. Seed 42’s 121 plotted samples also matched. Additional read-only replays at the same tick count supply the following checkpoints (prey / predator) and the observed family, poses and weights. A single endpoint hides a changing trajectory.

| Seed | 0 s | 30 s | 60 s | 90 s | 120 s |
|---|---|---|---|---|---|
| 42 | 90 / 8 | 123 / 14 | 166 / 11 | 192 / 9 | 174 / 8 |
| 43 | 90 / 8 | 125 / 13 | 153 / 13 | 166 / 15 | 152 / 14 |
| 44 | 90 / 8 | 129 / 15 | 152 / 12 | 167 / 12 | 139 / 12 |

At tick 2400, 98 + 260 − 176 = 182. Food counts 37 + 39 + 42 = 118. Prey #240 is at (321.43,355.04), born at tick 1255. Observed sequence #14 → #125 → #158 → #196 → #240 → #287. Fingerprint `76a1fb231e`. The map coordinates, history, death fractions and hidden/output values in the plates are replay data rounded for drawing. #240’s half-angle 2.5681 rad is **half** its full cone. Seed 43 in plate 03 is a draft. The guide is an illustration. There was no research request. These runs support repeatability at this budget. They establish neither long-term balance nor causation, learning or a speed improvement.

- `python3 -B -m unittest discover -s tests -p test_neural.py -v` passed 16/16 in 18.341 s.
- `python3 -B -m genesis --smoke` failed before window initialization with `ModuleNotFoundError: No module named 'tkinter'`. This environment also lacks pygame. No package installation, native rendering, native font or Windows input/performance certification in Phase 1.
- All nine simulation plates matched the replay’s 182 cells, 118 grains, five rocks and 121 samples per species. Independent recomputation matched all 484 contrast values.
- The prey mark revision checked all eleven SVGs locally. Each parsed with unique IDs, local references, palette-only fills and strokes, and text of at least 14 px. Plates 01–10 retained all 2,785 original `use` transforms and all data values. Each field has 51 prey in glide, 57 in reach and 66 in sweep. A local silhouette check covered all three poses at radii 5, 7 and 10 px across 48 headings. The layout proof used approximate lettering. Validate Windows glyph shaping with the actual faces before accepting implementation.

### 16.2 UI regression plan

There is **no existing neural UI test suite to rewrite in place**. `tests/test_neural.py` covers the engine and report parsing. The older UI suites instantiate the legacy app and must keep guarding it. Rewrite the following *scenarios as separate neural fixtures*, retaining their original files and skipping expectations that depend on the old engine. All new names in section 14 are prospective.

| Existing case or file under `tests/` | Rewrite for the neural lab |
|---|---|
| `test_app.py`, especially `test_default_world_fills_window_and_panel_never_resizes_or_pauses_it`, `test_panel_drag_resize_minimize_restore_and_session_position` and `test_all_tabs_scroll_and_controls_are_clipped_inside_panel` | Replace free placement assertions in the new shell/layout fixtures with stable viewport on tab change, scroll bounds, fixed footer, scaled/narrow behavior, no hit outside visible controls and correct stashed focus. Preserve pause/confirmation and pointer isolation cases. |
| `test_app.py` glass/guide cases, `test_desktop.py` preferences and `test_refinement.py` focus tests | Check opaque surfaces and cache bounds. Verify first-run hold, late opening and Escape, corrupt preferences, temporary destinations, scaling, focus on resize, reduced motion and tab order. No real user data. |
| `test_camera.py`, `test_visuals.py` and `test_sprite_cache.py` | Port mathematical round trips and anchor exceptions, overlapping picks, follow lifecycle and zoom churn. Test neural headings crossing π, pose endpoints, no stale trails, authentic births only, cache hits, byte eviction and identical cached/uncached pixels. No old trait colors. |
| `test_launch_options.py`, `test_observatory.py` and `test_refinement.py` | Retain CLI flag ownership. Test all seven bounds, invalid draft isolation, seed wrap, defaults, field text handling, repeat and explicit proposal confirmation. Replace 30 Hz history, old percentages and CSV expectations with tick 0, every 20th tick, 3,600 retention and evidence slice. |
| `test_lineage_ui.py` and `test_lineage.py` | Port virtual scrolling, selection distinct from browsing, follow, missing parent and pruning. Add same-step gaps, zero-generation parent, dead selection and unavailable values. No legacy snapshot import. |
| `test_diagnostics_ui.py` and `test_diagnostics.py` | Rewrite `test_tabs_scrolling_export_and_input_isolation` for totals, true elapsed rates, cause fractions, paused D=0, 200-event turnover, snapshot export and accounting error. |
| `test_environment_ui.py` and `test_environment.py` | Rewrite chip/events navigation as layers and rock list. Confirm actual coordinates, counts by kind including displaced grains, centered labels, hit priority and no impact on RNG. Drop season/drought drafts in new tests. |
| `test_file_dialogs.py`, `test_desktop.py` and `test_recovery.py` | Port modal routing, Unicode, long paths, cancel, exclusive writes, success/failure and close while busy to isolated mocks. Assert no save, legacy preferences, pending recovery, load or autosave path is touched. Keep legacy recovery tests separate. |

### 16.3 New gates before implementation sign-off

1. **Shell and graphics.** Run new tests with SDL dummy video/audio and a fake monotonic clock in addition to native Windows. Assert normal dispatch, no legacy import, existing smoke JSON keys, five ticks, no dialogs or preference writes. Compare the interface states in plates 01–10 at 100%, plus 1366 × 768, 1920 × 1080, 3440 × 1440, 125% and 150% scale and the 600 × 400 logical floor. Check the three paddle poses against plate 11 at the same heading and radius. Fixate run, time, selected ID, zoom, draft and focus. Force a single committed pose with interpolation disabled for reference captures. Verify anchors and boxes within 1 logical px, every solid interior token exactly, no clipping of text or focus, and chart ordinates within 1 px. Allow antialiasing differences only on glyph and curve edges. Validate all numeric strings against replay.
2. **Observer isolation.** Same recipe and tick count, no UI versus a scripted mix of tabs, edits, dialogs, guide, selection, report stubs, camera, effects and export. Compare full `digest()`, RNG state, metrics and samples at equal ticks for all three seeds and speeds. Verify play/pause/step accounting, no overshoot on extinction, debt retention, no extra sample on pause, absent input channels and correct threshold, sign, bias and all 111 table entries. Check empty, no-predator and one-prey fixtures plus cap pressure. Use timeouts and bounded loops.
3. **Concurrency and errors.** Fake client only. A pending response never blocks stepping. Reject stale, malformed, oversized and non-schema replies without leaking contents. No startup, export, retry timer or prompt-triggered requests. Proposal acceptance replaces once, after confirmation only. Check report provenance and unmodified evidence shape. Use in-memory preference and export doubles, denied writes, duplicate names, missing fonts, interrupted resize, modal quit and cancel. No model or external service test.
4. **Interaction and inclusion.** Traverse every action by keyboard only and mouse only. Assert modal focus containment, no editor shortcuts escaping, numeric range feedback, no hidden focus, no destructive default, chart keyboard readout, toast coalescing and timer suspension, stable focus when a relative disappears, monochrome legend/weight readability and reduced-motion behavior. Recalculate every allowed paint pair from the implemented tokens. Perform actual Windows scaling, font, high-contrast and assistive-technology checks and record limitations separately.
5. **Budget and evidence.** Use section 13's full-cap measurement, then repeat the three seed budgets using the same interpreter and checkout baseline as the implementation. Record exceptions, degraded runs and regressions. Acceptance requires correct behavior as well as pixel agreement. A rendered frame or a successful request is never the simulation test.

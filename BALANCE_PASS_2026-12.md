# GENESIS neural balance pass · December 2026

All five default worlds retained both species for 120 simulated seconds before and after the change. **The improvement was less crowding and smaller population swings.** All five primary seeds had a narrower prey range. Predator ranges narrowed on four seeds and stayed equal on seed 44. The worlds went from 132 one-second observations at the 220-cell limit to zero.

## Diagnosis and results

Each range is the highest minus the lowest one-second population count within one run. It includes the initial expansion. The 60–120 s ranges measure later variation separately. Means below give each seed equal weight unless marked as totals.

| Seeds 42–46, 120 s | Before | After |
| --- | ---: | ---: |
| Seeds with an extinction | 0/5 | 0/5 |
| Seeds reaching the cell limit at a sample | 4/5 | 0/5 |
| Prey range | 125.6 | 101.4 |
| Predator range | 9.4 | 7.0 |
| Prey range, 60–120 s | 33.2 | 29.0 |
| Predator range, 60–120 s | 4.4 | 3.6 |
| Final prey / predators | 198.6 / 14.8 | 158.6 / 11.2 |
| Minimum food count | 131.8 | 144.0 |
| Final food count | 154.0 | 185.0 |
| Final mean energy | 73.10 | 83.49 |
| Births / deaths | 317.4 / 202.0 | 249.4 / 177.6 |
| Catches / starvation deaths / age deaths | 128.2 / 45.4 / 28.4 | 109.4 / 38.8 / 29.4 |
| Highest living generation at 120 s | 6.0 | 6.0 |
| Final mean nearest-prey distance, pixels | 19.27 | 22.45 |
| Wall seconds, total | 96.539 | 82.517 |

- **Food and crowding.** The baseline averaged 173.6 prey at 60 s and 200 at 100 s. Food fell from 207.8 to 138.6 over that interval. Cumulative starvation deaths rose from 6.8 at 60 s to 45.4 at 120 s. Food remained available globally, so this points to competition and uneven access. The benchmark cannot separate those causes.
- **Hunting and survival.** Baseline prey never fell below 75. There was no evidence of a prey collapse or systematic extinction to correct. The patch reduced catches and left more space below the cap. Pooled starvation deaths fell from 227 to 194. Allowing for smaller populations, the rate fell from 2.16 to 2.06 per 1,000 cell-seconds, using trapezoids between one-second counts of both species.
- **Traits.** Every living cell had distinct neural weights at the sampled times. Mean inherited speed moved from 40.10 to 42.90 before and to 42.13 after. Mean size moved from 5.22 to 5.71 and 5.51 respectively. These mixed-species averages and continued births show turnover. They cannot establish adaptation or rule out stagnation within a lineage. Mutation and the neural controller were left unchanged.
- **Tradeoffs.** Seed 43 had 47 starvation deaths after versus 42 before. Later prey ranges increased on seeds 42 and 46, and later predator ranges increased on 42 and 45. With fewer predators, their mean relative variability in the last 60 s rose from 8.45% to 10.39% (population standard deviation divided by mean within each run). Absolute ranges in the table tell only part of the story.

## What changed

The spatial grid previously counted entire buckets for vigilance and catch dilution, including distant prey and already removed cells. Both now use live members of the same species within the stated 70-pixel radius, excluding the focal cell.

- For each nearby prey, up to five, a prey parent spends 6 extra energy units and recovers for 3 extra seconds. The parent pays 70–100 energy only on birth, keeps at least 68 and recovers for 14–29 seconds. The child still receives 64. Predator birth costs and recovery are unchanged.
- Nearby hunters compete. A catch's energy after herd dilution is divided by `1 + 0.4 × nearby rivals`. A predator waits five seconds after a catch, up from four, before hunting or breeding again.
- The new rules depend only on local conditions. The default recipe, capacity, finite food supply, seeded random generator, tick rate and CPU-only inference path are unchanged. There are no population targets, replacement animals or seed-specific rules.

## Population trajectories

Counts are prey/predators, starting at 90/8. Minima, maxima and counts at the shared cap use all one-second samples including time zero. Time columns show selected samples.

### Primary runs · 2,400 ticks each

| Seed | Run | 30 s | 60 s | 90 s | 120 s | Prey min–max | Predator min–max | At cap | Food min |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | Before | 129/15 | 181/14 | 207/13 | 208/12 | 77–208 | 8–16 | 43 | 121 |
| 42 | After | 123/14 | 166/11 | 192/9 | 174/8 | 80–202 | 7–14 | 0 | 102 |
| 43 | Before | 131/13 | 146/16 | 162/15 | 188/20 | 81–188 | 8–22 | 0 | 190 |
| 43 | After | 125/13 | 153/13 | 166/15 | 152/14 | 80–167 | 8–15 | 0 | 189 |
| 44 | Before | 150/16 | 180/10 | 207/13 | 186/13 | 77–208 | 8–16 | 13 | 89 |
| 44 | After | 129/15 | 152/12 | 167/12 | 139/12 | 80–169 | 8–16 | 0 | 145 |
| 45 | Before | 134/15 | 179/15 | 204/16 | 206/14 | 81–206 | 8–17 | 36 | 137 |
| 45 | After | 124/13 | 153/12 | 177/12 | 164/12 | 81–180 | 8–15 | 0 | 170 |
| 46 | Before | 135/15 | 182/10 | 207/13 | 205/15 | 75–209 | 8–16 | 40 | 122 |
| 46 | After | 124/14 | 151/8 | 181/9 | 164/10 | 77–187 | 8–14 | 0 | 114 |

### Longer checks · 6,000 ticks each

| Seed | Run | 60 s | 120 s | 180 s | 240 s | 300 s | Prey min–max | Predator min–max | At cap | Food min |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 47 | Before | 167/12 | 159/19 | 202/13 | 201/10 | 207/8 | 78–212 | 7–20 | 38 | 124 |
| 47 | After | 155/10 | 178/11 | 170/9 | 155/14 | 165/10 | 78–185 | 7–15 | 0 | 138 |
| 48 | Before | 184/13 | 195/13 | 197/12 | 206/10 | 208/4 | 77–215 | 4–16 | 31 | 78 |
| 48 | After | 157/10 | 163/16 | 163/10 | 176/8 | 151/12 | 78–182 | 6–16 | 0 | 99 |
| 49 | Before | 163/16 | 162/19 | 164/21 | 146/28 | 134/23 | 79–187 | 8–28 | 0 | 132 |
| 49 | After | 137/11 | 152/11 | 163/11 | 182/9 | 177/8 | 79–191 | 7–15 | 0 | 100 |

Both species survived all three 300-second runs in both versions. Mean prey range fell from 126.7 to 107.7 and mean predator range from 15.0 to 8.7. Counts at the cap fell from 69 to zero. Seed 48 ended with 12 predators versus four. The three runs took 140.280 wall seconds before and 128.157 after.

There were costs. Seed 49's full prey range rose from 108 to 112 and its minimum food fell from 132 to 100. Seed 47 recorded 25,636 rock collisions versus 18,832 before. The mean highest living generation across these longer runs fell from 14.3 to 11.0 as reproduction slowed.

### Per-seed outcomes

Arrows run from baseline to final. Deaths are split into catches, starvation and age. Generation is the maximum among survivors and energy is the final population mean. Wall time is in seconds.

| Seed | Births | Catches | Starved | Age | Generation | Energy | Wall s | Digest prefixes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 42 | 317 → 260 | 117 → 94 | 44 → 39 | 34 → 43 | 6 → 6 | 71.01 → 85.02 | 19.008 → 17.273 | `ba54df0e2b58` → `a46a42cdb71c` |
| 43 | 312 → 252 | 147 → 117 | 42 → 47 | 13 → 20 | 6 → 6 | 72.07 → 81.75 | 16.637 → 16.124 | `13e5c70180dc` → `846546d9ca84` |
| 44 | 298 → 239 | 108 → 112 | 44 → 40 | 45 → 34 | 6 → 6 | 71.11 → 85.55 | 21.077 → 15.976 | `5242511a6029` → `4b541709d46f` |
| 45 | 325 → 239 | 131 → 104 | 48 → 35 | 24 → 22 | 6 → 7 | 75.65 → 82.22 | 20.763 → 16.684 | `ac4f243044f1` → `dbad0b400a0d` |
| 46 | 335 → 257 | 138 → 120 | 49 → 33 | 26 → 28 | 6 → 5 | 75.67 → 82.93 | 19.054 → 16.460 | `2f32010f3b02` → `a7bca04a5a99` |
| 47 | 812 → 640 | 309 → 242 | 189 → 135 | 197 → 186 | 14 → 11 | 74.36 → 82.63 | 50.180 → 46.070 | `5e08a5385b27` → `dddd0e002068` |
| 48 | 817 → 636 | 262 → 261 | 209 → 112 | 232 → 198 | 13 → 10 | 77.79 → 79.73 | 48.527 → 42.171 | `1c3bfa42b519` → `ac0bcee2a6ba` |
| 49 | 812 → 630 | 451 → 235 | 173 → 106 | 129 → 202 | 16 → 12 | 70.45 → 83.12 | 41.573 → 39.916 | `2a1ae15f6c3a` → `801e7b3a8503` |

## Trial selection

All eight trials used the same 120-second runs on seeds 42–46. The last four are alternatives based on the recovery trial. Figures are mean within-run ranges and mean starvation counts. The local files are named `artifacts/trial-<name>.json`.

| Trial | Change from preceding rule set unless indicated | Prey range | Predator range | Starved |
| --- | --- | ---: | ---: | ---: |
| reserve | Correct radius and require extra prey reserves without spending them | 98.2 | 22.0 | 40.0 |
| rivals | Add competition at a catch | 112.0 | 9.0 | 33.8 |
| rearing | Spend the extra energy on rearing | 98.6 | 8.8 | 34.4 |
| recovery | Extend parent recovery in crowded patches | 75.2 | 10.4 | 30.0 |
| digestion | Recovery plus a minimum 4 s wait, handling 8 energy/s | 95.8 | 7.6 | 41.0 |
| parent | Recovery with 75 energy reserved by predator parents | 82.2 | 9.6 | 34.2 |
| **handling** | **Recovery with a fixed 5 s wait after a catch** | **101.4** | **7.0** | **38.8** |
| digestion-fast | Recovery plus a minimum 4 s wait, handling 10 energy/s | 94.6 | 8.2 | 40.2 |

Recovery alone gave the smallest prey range but increased predator swings. The slower digestion rule left just three predators on seed 47 after 300 s. The fixed five-second wait had the smallest mean predator range, narrowed prey ranges on all five primary seeds and kept both species present in the longer checks. The 300-second runs informed selection, so they are exploratory evidence. Longer runs and unseen recipes could behave differently.

## Reproduction and tests

All runs used Python 3.13.5 in the same checkout with pre-existing changes at `8b7e0877f013e4903e618804aeb1e30c5771b30e`. The original engine, benchmark and neural tests differed from HEAD only in line endings. The default balanced recipe used 90 prey, 8 predators, 240 initial food items, 22 food attempts/s, mutation 0.12 and pressure 1.0. Each simulated second is 20 ticks. All runs used the unchanged headless benchmark, with no model service calls.

```sh
python3 tools/neural_benchmark.py --seeds 42 43 44 45 46 --seconds 120 --output artifacts/after-balance-pass.json
python3 tools/neural_benchmark.py --seeds 47 48 49 --seconds 300 --output artifacts/after-balance-long.json
python3 -m genesis.neural_cli --seed 42 --seconds 120 --output artifacts/balance-pass-replay-42.json
TMPDIR="$PWD/artifacts" python3 -m unittest discover -s tests
TMPDIR="$PWD/artifacts" python3 -m unittest discover -s tests -p test_neural.py -v
python3 -m genesis --smoke
```

The baseline used the same benchmark commands with `baseline-` in place of `after-`. The four JSON files in the ignored `artifacts/` directory retain the full histories and digests. Timings are summed per-seed elapsed times. Some jobs ran concurrently and the number of live cells changed, so these figures do not measure per-cell speed.

All eight final histories, first-empty records and state digests exactly matched the selected trial on replay. Seed 42 also matched the separate CLI replay. At every saved observation, living count equaled founders plus births minus deaths, food and population stayed within limits, and both species were present.

| Check | Baseline | Final |
| --- | --- | --- |
| Neural suite | 12 passed in 19.171 s | 16 passed in 18.087 s |
| Full discovery | 176 entries, 152 passed in 127.740 s | 180 entries, 156 passed in 123.012 s |
| Failures / errors / skips in full discovery | 2 / 14 / 8 | 2 / 14 / 8 |

Four new tests cover live neighbors at the radius boundary, a deferred birth, bounded parent-funded reproduction and recovery, and a single catch with a nearby rival.

**Full discovery still fails.** The same two legacy exact replay assertions failed both times. A separate comparison found matching food, RNG state, counts and counters. Only position and heading differed. The largest absolute differences were 2.28 × 10⁻¹³ or less for `test_predators.PredatorTests.test_real_v1_save_migrates_and_continues_on_original_trajectory` and 9.65 × 10⁻¹¹ or less for `test_habitats.HabitatTests.test_real_v2_migration_continues_phase4_trajectory`. Legacy code, fixtures and assertions were left intact.

**Unavailable GUI checks**

- Missing Pygame caused eight explicit skips. In `test_file_dialogs.FilePickerTests` these were `test_navigation_filter_scroll_and_minimum_layout`, `test_save_extension_replace_confirmation_and_cancel_do_not_write` and `test_real_modal_loop_accepts_text_input_and_load_choice`. In `test_visuals.VisualTests` they were `test_body_colors_span_full_trait_domain`, `test_effects_observe_real_events_only`, `test_interpolation_endpoints_midpoint_and_heading_wrap`, `test_enabled_disabled_and_toggled_effects_cannot_change_simulation` and `test_effect_trail_and_sprite_caches_are_bounded`.
- Seven modules failed to import Pygame during discovery. These were `test_app`, `test_camera`, `test_diagnostics_ui`, `test_environment_ui`, `test_lineage_ui`, `test_refinement` and `test_sprite_cache`. Discovery counted one error per module.
- Seven more tests raised Pygame import errors at runtime.
  - `test_desktop.DesktopAppTests` had errors in `test_csv_picker_and_cancel`, `test_preferences_and_guide_do_not_change_world` and `test_save_success_remembers_directory_but_failure_does_not`.
  - `test_ecology.EcologyTests` had errors in `test_body_color_range_and_rendering_rng_isolation` and `test_ecology_presentation_cannot_change_world_or_rng`.
  - The remaining cases were `test_predators.PredatorTests.test_predator_effects_and_sprite_cache_do_not_touch_model_or_rng` and `test_recovery.RecoveryUITests.test_startup_choices_manual_load_toggle_and_new_experiment`.
- The neural desktop smoke check stopped at import because Tkinter was unavailable.

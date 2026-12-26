# GENESIS AI-first development

The new desktop is a clean-slate research lab. The previous Pygame simulator is
retained as reference rather than as the new engine. Its lessons (energy-funded
births, finite food, multiple niches, seeded experiments, no respawns) inform the
new implementation. The new CPU-only recurrent controller makes every creature's
movement dependent on inherited neural weights and local observations. The model
evolves across generations through selection, not backpropagation or claims of
consciousness. No Qwen request happens on a simulation tick.

## Run

Use Python 3.11+ with Tk installed. No additional dependency is needed for the new
app. From the repository root:

```powershell
python -m genesis
python -m genesis.neural_cli --seed 42 --seconds 60 --output artifacts/seed42.json
python -m genesis.neural_cli --seed 42 --seconds 60 --ai --output artifacts/seed42-ai.json
python -m unittest discover -s tests -p test_neural.py -v
python -m genesis.neural_app --smoke
```

The AI layer uses a single explicit asynchronous request to the existing Basalt
loopback endpoint at port 8090, model qwen4-35b-a3b. It uses the existing Lenovo
key file or GENESIS_AI_KEY_FILE / GENESIS_AI_KEY. GENESIS_AI_URL can override the
loopback endpoint; non-loopback destinations and HTTP redirects are refused.
Never add keys, environment dumps, personal data or external providers to the
repository. The desktop can analyze a snapshot and start the proposed bounded
recipe when you click Run proposed experiment. The simulation continues offline.
The new lab exports evidence, not resumable saves; identical recipes and tick
counts replay deterministically on the same runtime. New-format checkpoints
and a polished release installer are future work.

## Hermes coding workflow

Start in the repository, not in desktop computer-use automation. Inspect
genesis/neural.py, genesis/neural_app.py, genesis/research_ai.py and the headless
runner. Use the original source and BALANCE_REVISION.md as reference; don't blindly
port its controls or legacy checkpoint format. Do not change Basalt settings,
model memory limits, credentials, or unrelated homelab services.

1. Record a baseline for at least seeds 42, 43 and 44 with identical recipes and
   budgets. Use headless output and digest, not screenshots alone. Record the
   exact revision, Python version, seed, simulated time and actual elapsed time.
2. Make one small auditable change in a branch. Add a regression test first when
   fixing a bug. Preserve accounting (initial population + births - deaths),
   finite resources, bounded neural weights, determinism and nonblocking GUI.
3. Compare the same seeds and budgets. Report population trajectories, births,
   extinction, generations, energy and behavioral evidence. A single surviving
   run is not proof of balance or adaptation. Never secretly force coexistence.
4. Run the neural unit suite and desktop smoke. Inspect a real rendered UI after
   intentional visual changes. Use the existing classic suite for legacy files.
5. Reject a regression or ambiguous result; record the failure and move on.
   Keep modifications in source, don't modify active user worlds, and don't
   push/publish or install changes automatically without the owner's instructions.
6. For research experiments, Qwen output is a bounded recipe, never executable
   code. Save it, validate it, and compare controls. It must not change the current
   experiment mid-run. Use --ai only when the user wants local inference; use
   deterministic experiments to iterate rapidly even when Qwen is busy.

The first milestone is an instrumented environment Hermes can improve. Later
work: learned policies with richer sensory inputs, lineage visualization,
persisted replay/checkpoints, calibrated benchmarks, and a release installer.

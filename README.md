# GENESIS / Neural Ecosystem

**AI-first development preview.** GENESIS is being reimagined as an evolving
artificial-life research environment, where the organisms' brains are the
experiment rather than a layer of AI-generated commentary.

- Each organism has a small inherited recurrent neural network that converts
  local food, opponent, wall, energy and memory signals into movement.
- Births pass on mutated weights and physical traits. Death and reproduction
  emerge from finite resources and energy costs, with no respawning.
- The desktop research lab visualizes a living ecosystem, population history,
  generations, network weights and the selected creature's activations.
- Local Qwen interprets real experiment snapshots and proposes validated
  next-run recipes. The live world continues during the asynchronous request.
- A deterministic headless CLI and multi-seed benchmark make the project
  practical for Hermes/OpenCode coding iterations.

## Development preview

Use Python 3.11 or newer with Tk installed. The new neural lab needs no external
Python packages. From the repository root:

```powershell
python -m genesis
python -m genesis --smoke
python -m unittest discover -s tests -p test_neural.py -v
python -m genesis.neural_cli --seed 42 --seconds 60 --output artifacts/run.json
python tools/neural_benchmark.py --seeds 42 43 44 --seconds 120 --output artifacts/baseline.json
```

Click a creature to inspect its network, then **Analyze ecosystem** for a local
Qwen research response. Review the suggested recipe and click **Run proposed
experiment** to start a separate trial. The model never alters the active
world. See [development, local AI configuration and Hermes workflow](NEURAL_DEV.md).

The new mode is an experimental source preview, not a finished installer.
Its evolution uses mutation and natural selection, not within-lifetime
training or consciousness. Extended ecological balance and polished UX
remain development targets. Current exports are evidence, not resumable saves.

## Original GENESIS

The previous v0.13.0 Pygame implementation and historical documentation
remain available for reference. See [original README](LEGACY_README.md) for
legacy installation and releases. The old desktop can be launched from
source with `python -m genesis --legacy` after installing requirements.
Existing legacy installations and files are left alone.

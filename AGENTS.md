# GENESIS development

GENESIS is now AI-first. Work in the neural lab, not the legacy desktop.
Read NEURAL_DEV.md before coding, and BALANCE_REVISION.md only as historical
reference. Use the headless runner and multi-seed benchmark for repeatable
evidence. Implement/test a bounded increment, compare with the same baseline,
record honest results; do not equate a successful call to Qwen with a
successful simulation. The existing local model is shared with other apps.
Do not change Basalt, Qwen, credentials, hardware guards or other services.
Never expose secrets, alter real user files, launch an unbounded agent loop,
or publish without the user's authorization.

```powershell
python -m unittest discover -s tests -p test_neural.py -v
python -m genesis --smoke
python tools/neural_benchmark.py --seeds 42 43 44 --seconds 120 --output artifacts/baseline.json
```

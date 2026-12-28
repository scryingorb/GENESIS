import json, sys

runs = json.load(open(sys.argv[1]))['runs']
if isinstance(runs, dict):
    runs = list(runs.values())

def trend(v):
    n = len(v); h = max(1, n // 3)
    a = sum(v[:h]) / h; b = sum(v[-h:]) / h
    if b < a * 0.65: return 'falling'
    if b > a * 1.35: return 'rising'
    return 'stable'

for r in runs:
    s = r['recipe']['seed']; f = r['final']; hist = r.get('history') or []
    prey = [x['prey'] for x in hist]; pred = [x['predators'] for x in hist]
    alive = f['prey'] > 0 and f['predators'] > 0
    g0 = hist[0]['mean_grouping'] if hist else 0
    print(s, 'ALIVE' if alive else 'DEAD',
          'prey=%d pred=%d minPrey=%d pkPred=%d catch=%d grp=%.1f->%.1f long=%.3f trend=%s' % (
              f['prey'], f['predators'], min(prey) if prey else -1,
              max(pred) if pred else -1, f['catches'], g0, f['mean_grouping'],
              f.get('mean_longevity', 0), trend(pred) if pred else '?'))
    print('   predTraj tail:', pred[-40:])
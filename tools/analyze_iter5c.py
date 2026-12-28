import json

new = json.load(open('artifacts/iter5c_360s.json'))['runs']
old = json.load(open('artifacts/iter4d_360s.json'))['runs']
if isinstance(new, dict):
    new = list(new.values()); old = list(old.values())
new = {str(r['recipe']['seed']): r for r in new}
old = {str(r['recipe']['seed']): r for r in old}

def trend(v):
    n = len(v); h = n // 3
    a = sum(v[:h]) / h; b = sum(v[-h:]) / h
    if b < a * 0.65: return 'falling'
    if b > a * 1.35: return 'rising'
    return 'stable'

for s in sorted(new, key=int):
    r = new[s]; f = r['final']; hist = r.get('history') or []
    prey = [x['prey'] for x in hist]; pred = [x['predators'] for x in hist]
    alive = f['prey'] > 0 and f['predators'] > 0
    g0 = hist[0]['mean_grouping'] if hist else 0
    print(s, 'ALIVE' if alive else 'DEAD',
          'prey=%d pred=%d minPrey=%d pkPred=%d catch=%d grp=%.1f->%.1f long=%.3f trend=%s' % (
              f['prey'], f['predators'], min(prey) if prey else -1,
              max(pred) if pred else -1, f['catches'], g0, f['mean_grouping'],
              f.get('mean_longevity', 0), trend(pred) if pred else '?'))
    print('   predTraj:', pred)

print()
for s in sorted(old, key=int):
    f = old[s]['final']
    print('iter4d', s, 'prey=%d pred=%d catch=%d grp=%.1f' % (
        f['prey'], f['predators'], f['catches'], f['mean_grouping']))
"""Repeatable multi-seed baseline for agent-driven development."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from genesis.neural import World,Recipe,CAP,FOOD_CAP
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--seeds",nargs="+",type=int,default=[42,43,44])
    p.add_argument("--seconds",type=int,default=120)
    p.add_argument("--recipe",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if not 1<=len(a.seeds)<=10 or not 1<=a.seconds<=600:p.error("1–10 seeds and 1–600 seconds per seed")
    base=Recipe.parse(json.loads(a.recipe.read_text(encoding="utf-8"))) if a.recipe else Recipe()
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
        dirty=bool(subprocess.check_output(["git","status","--porcelain"],text=True).strip())
    except (OSError,subprocess.SubprocessError):rev="unknown";dirty=None
    results=[]
    for seed in a.seeds:
        recipe=replace(base,seed=seed);w=World(recipe);start=time.perf_counter()
        first_empty={"prey":None,"predators":None}
        for _ in range(a.seconds*20):
            w.step()
            if w.tick%20==0:
                m=w.metrics()
                for k in first_empty:
                    if m[k]==0 and first_empty[k] is None:first_empty[k]=w.seconds
                assert len(w.cells)==recipe.prey+recipe.predators+w.births-sum(w.deaths.values())
                assert len(w.cells)<=CAP and len(w.food)<=FOOD_CAP
        elapsed=time.perf_counter()-start
        row={"recipe":asdict(recipe),"final":w.metrics(),"first_empty_seconds":first_empty,
             "wall_seconds":round(elapsed,3),"sim_seconds_per_wall_second":round(a.seconds/elapsed,2),
             "digest":w.digest(),"history":w.samples}
        results.append(row);print(json.dumps({k:v for k,v in row.items() if k!="history"}),flush=True)
    result={"schema":"genesis-neural-benchmark/v1","baseline_commit":rev,"working_tree_dirty":dirty,
            "python":platform.python_version(),"seconds_per_seed":a.seconds,"runs":results}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()

"""Headless experiment entry point for Hermes and repeatable comparisons."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path
from .neural import Recipe,World
from .research_ai import Client

def main(argv=None):
    p=argparse.ArgumentParser(description="GENESIS neural ecosystem experiment runner")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--seconds",type=int,default=60)
    p.add_argument("--recipe",type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--ai",action="store_true",help="Request one local Qwen experiment recommendation")
    a=p.parse_args(argv)
    if not 1<=a.seconds<=3600:p.error("seconds must be 1–3600")
    recipe=Recipe.parse(json.loads(a.recipe.read_text(encoding="utf-8"))) if a.recipe else Recipe(seed=a.seed)
    w=World(recipe)
    for _ in range(a.seconds*20):w.step()
    result={"schema":"genesis-neural-run/v1","recipe":asdict(recipe),"metrics":w.metrics(),
            "digest":w.digest(),"history":w.samples}
    if a.ai:
        try:result["research"]=asdict(Client().analyze(w.evidence()))
        except (RuntimeError,ValueError,KeyError,OSError) as error:result["research_error"]=str(error)
    text=json.dumps(result,indent=2)
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(text+"\n",encoding="utf-8")
    else:print(text)
    return 0

if __name__=="__main__":raise SystemExit(main())

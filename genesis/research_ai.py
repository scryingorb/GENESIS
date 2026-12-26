"""Local Qwen research interface. Read-only observation; validated next-run recipes.

No shell, automation, cloud fallback or connection to the desktop agent. The
API key remains in the existing credential file or environment.
"""
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import urllib.request
import urllib.error
from urllib.parse import urlsplit
from .neural import Recipe

DEFAULT_URL="http://127.0.0.1:8090/v1"
DEFAULT_MODEL="qwen4-35b-a3b"
MAX_REPLY=64*1024
SYSTEM="""You are GENESIS's local artificial-life research scientist. Analyze only the supplied
measurements. Distinguish observations from hypotheses, don't invent evidence or treat
population survival as proof of adaptation. Propose exactly one next experiment, never
edit or intervene in the live ecosystem. Return a single compact JSON object:
{"observation":"one or two sentences","hypothesis":"testable prediction","recipe":{"seed":42,
"prey":90,"predators":8,"food_rate":22,"mutation":0.12,"pressure":1.0,"strategy":"balanced"}}.
Recipe ranges: seed 0..4294967295; prey 20..160; predators 0..24; food_rate 8..45;
mutation 0.02..0.30; pressure 0.6..1.5; strategy balanced, cautious, exploratory, or efficient.
Prefer one variable change with same seed; note that multiple seeds are needed for conclusions.
No Markdown, executable instructions, files, or claims of causation."""

@dataclass(frozen=True)
class Report:
    observation: str
    hypothesis: str
    recipe: Recipe

def parse_reply(text):
    if not isinstance(text,str) or len(text)>MAX_REPLY: raise ValueError("Invalid research response")
    text=text.strip()
    if text.startswith("```json") and text.endswith("```"): text=text[7:-3].strip()
    value=json.loads(text)
    if not isinstance(value,dict) or set(value)!={"observation","hypothesis","recipe"}:
        raise ValueError("Unexpected research response fields")
    for key in ("observation","hypothesis"):
        if not isinstance(value[key],str) or not 1<=len(value[key])<=700:
            raise ValueError("Research text must be 1–700 characters")
    return Report(value["observation"],value["hypothesis"],Recipe.parse(value["recipe"]))

class Client:
    def __init__(self,url=None,model=None,key=None,timeout=45):
        self.url=(url or os.getenv("GENESIS_AI_URL",DEFAULT_URL)).rstrip("/")
        parts=urlsplit(self.url)
        if parts.scheme!="http" or parts.hostname not in ("127.0.0.1","localhost","::1") or parts.username or parts.password or parts.query or parts.fragment:
            raise ValueError("GENESIS only sends observations to a loopback HTTP AI endpoint")
        self.model=model or os.getenv("GENESIS_AI_MODEL",DEFAULT_MODEL)
        if key is None:
            key=os.getenv("GENESIS_AI_KEY")
            if key is None:
                path=Path(os.getenv("GENESIS_AI_KEY_FILE",r"C:\AI\local-ai\secrets\basalt_api_key.txt"))
                key=path.read_text(encoding="utf-8").strip() if path.is_file() else ""
        self.key=key
        self.timeout=timeout

    def analyze(self,evidence):
        body=json.dumps({"model":self.model,"messages":[{"role":"system","content":SYSTEM},
               {"role":"user","content":json.dumps(evidence,separators=(",",":"))}],
               "temperature":0.2,"max_tokens":1100,"stream":False}).encode()
        headers={"Content-Type":"application/json"}
        if self.key:headers["Authorization"]="Bearer "+self.key
        req=urllib.request.Request(self.url+"/chat/completions",data=body,headers=headers,method="POST")
        # Reject redirects: never forward an authorization header to another host.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with opener.open(req,timeout=self.timeout) as response:
                raw=response.read(MAX_REPLY+1)
            if len(raw)>MAX_REPLY:raise ValueError("Response too large")
            response=json.loads(raw)
            content=response["choices"][0]["message"]["content"]
            return parse_reply(content)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"Local model returned HTTP {error.code}; check Basalt and RAM headroom") from None
        except (TimeoutError,urllib.error.URLError):
            raise RuntimeError("Local model unavailable or busy; simulation continues offline") from None

"""GENESIS AI research lab: interactive native desktop with a headless model."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from .neural import World, Recipe, WIDTH, HEIGHT, CAP, N_INPUT, N_HIDDEN, N_OUTPUT, NICHES
from .research_ai import Client

BG="#090e18"; PANEL="#101a29"; GRID="#19283b"; TEXT="#ebf3fc"
MUTED="#9aafc6"; TEAL="#62eed0"; RED="#ff917d"; GOLD="#ecc676"

class Lab:
    def __init__(self, root, recipe=Recipe(), smoke=False):
        self.root=root; self.world=World(recipe); self.selected=None
        self.running=True; self.paused=False; self.rate=1
        self.run_id=0; self.pending=False; self.report=None; self.responses=queue.Queue()
        root.title("GENESIS / Neural Ecosystem")
        root.configure(bg=BG); root.geometry("1400x900");root.minsize(1040,680)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.header=tk.Frame(root,bg=BG,padx=24,pady=15); self.header.pack(fill="x")
        tk.Label(self.header,text="GENESIS",font=("Segoe UI",25,"bold"),fg=TEXT,bg=BG).pack(side="left")
        tk.Label(self.header,text="NEURAL ECOSYSTEM  /  RESEARCH LAB",font=("Segoe UI",10,"bold"),fg=TEAL,bg=BG,padx=20).pack(side="left")
        self.time=tk.Label(self.header,text="",font=("Consolas",12),fg=MUTED,bg=BG);self.time.pack(side="right")
        body=tk.Frame(root,bg=BG,padx=20);body.pack(fill="both",expand=True)
        self.left=tk.Frame(body,bg=BG);self.left.pack(side="left",fill="both",expand=True,padx=(0,12))
        self.side=tk.Frame(body,bg=PANEL,width=335,padx=16,pady=14);self.side.pack(side="right",fill="y"); self.side.pack_propagate(False)
        self.metrics=tk.Frame(self.left,bg=PANEL,padx=12,pady=10); self.metrics.pack(fill="x",pady=(0,8))
        self.stat={}
        for key,label,color in (("prey","PREY",TEAL),("predators","PREDATORS",RED),("births","BIRTHS",TEXT),
                                ("generation","GENERATION",GOLD),("distinct_brains","UNIQUE BRAINS",TEAL),
                                ("mean_grouping","HERDING",GOLD)):
            card=tk.Frame(self.metrics,bg=PANEL);card.pack(side="left",fill="x",expand=True)
            tk.Label(card,text=label,bg=PANEL,fg=MUTED,font=("Segoe UI",9,"bold")).pack(anchor="w")
            self.stat[key]=tk.Label(card,text="0",bg=PANEL,fg=color,font=("Segoe UI",23,"bold"));self.stat[key].pack(anchor="w")
        self.canvas=tk.Canvas(self.left,bg="#0a1421",highlightthickness=1,highlightbackground=GRID)
        self.canvas.pack(fill="both",expand=True);self.canvas.bind("<Button-1>",self.select)
        self.chart=tk.Canvas(self.left,height=112,bg=PANEL,highlightthickness=0);self.chart.pack(fill="x",pady=(8,0))
        self.title("01  /  LOCAL INTELLIGENCE")
        self.status=tk.Label(self.side,text="Qwen4  •  Ready to request",bg=PANEL,fg=TEAL,anchor="w",wraplength=300,justify="left")
        self.status.pack(fill="x",pady=(5,8))
        self.button(self.side,"Analyze ecosystem",self.analyze,TEAL).pack(fill="x")
        self.report_text=tk.Text(self.side,height=12,wrap="word",font=("Segoe UI",10),bg="#0b1421",fg=TEXT,
                                 insertbackground=TEXT,relief="flat",padx=10,pady=10)
        self.report_text.pack(fill="both",expand=True,pady=8)
        self.show_report("Qwen receives real population, energy, lineage and brain telemetry. It proposes a controlled next experiment; it cannot rewrite the living world. Neural brains continue evolving when the model is offline.")
        self.apply_btn=self.button(self.side,"Run proposed experiment",self.apply_report,GOLD);self.apply_btn.pack(fill="x")
        self.apply_btn.configure(state="disabled")
        self.title("02  /  SELECTED BRAIN")
        self.inspector=tk.Label(self.side,text="Click a creature to inspect its brain.",bg=PANEL,fg=MUTED,anchor="w",justify="left",wraplength=300)
        self.inspector.pack(fill="x",pady=4)
        self.brain=tk.Canvas(self.side,height=120,bg="#0b1421",highlightthickness=0);self.brain.pack(fill="x")
        footer=tk.Frame(root,bg=BG,padx=20,pady=12);footer.pack(fill="x")
        self.play=self.button(footer,"Pause",self.toggle,TEAL);self.play.pack(side="left",padx=(0,8))
        for speed in (1,2,4):
            self.button(footer,f"{speed}x",lambda s=speed:self.set_rate(s),TEXT).pack(side="left",padx=3)
        self.button(footer,"New seed",self.new_seed,TEXT).pack(side="left",padx=12)
        self.button(footer,"Repeat recipe",lambda:self.restart(self.world.recipe),TEXT).pack(side="left",padx=3)
        self.button(footer,"Export evidence",self.export,TEXT).pack(side="left",padx=12)
        tk.Label(footer,text="20 Hz fixed steps   •   inherited recurrent brains   •   no respawns",
                 bg=BG,fg=MUTED,font=("Segoe UI",10)).pack(side="right")
        root.bind("<space>",lambda e:self.toggle());root.bind("<Escape>",lambda e:self.close())
        self.smoke=smoke
        if not smoke:self.render_loop()

    def title(self,text):
        tk.Label(self.side,text=text,bg=PANEL,fg=MUTED,font=("Segoe UI",10,"bold"),anchor="w").pack(fill="x",pady=(12,3))

    def button(self,parent,text,command,color):
        return tk.Button(parent,text=text,command=command,bg=GRID,fg=color,activebackground="#29405b",
                         activeforeground=TEXT,relief="flat",bd=0,padx=12,pady=8,font=("Segoe UI",10,"bold"),cursor="hand2")

    def show_report(self,text):
        self.report_text.configure(state="normal")
        self.report_text.delete("1.0","end");self.report_text.insert("1.0",text);self.report_text.configure(state="disabled")

    def toggle(self):
        self.paused=not self.paused;self.play.configure(text="Play" if self.paused else "Pause")

    def set_rate(self,rate):self.rate=rate
    def close(self):
        self.running=False;self.root.destroy()

    def restart(self,recipe):
        self.world=World(recipe);self.selected=None;self.run_id+=1;self.report=None
        self.apply_btn.configure(state="disabled")
        self.show_report("New experiment started. Analyze the evolving population when ready.")
        if not self.pending:self.status.configure(text="Qwen4  •  Ready to request",fg=TEAL)

    def new_seed(self):
        recipe=asdict(self.world.recipe);recipe["seed"]=(recipe["seed"]+1)%2**32
        self.restart(Recipe.parse(recipe))

    def apply_report(self):
        if self.report is not None:
            self.restart(self.report.recipe)

    def analyze(self):
        if self.pending:return
        self.pending=True;self.report=None;self.apply_btn.configure(state="disabled")
        run=self.run_id;evidence=self.world.evidence()
        self.status.configure(text="Qwen4  •  Analyzing snapshot…",fg=GOLD)
        def task():
            try:self.responses.put((run,Client().analyze(evidence),None))
            except Exception as error:
                # No raw request/headers or model secrets in the UI.
                error_msg=str(error) if isinstance(error,(RuntimeError,ValueError)) else "Local model response could not be validated."
                self.responses.put((run,None,error_msg))
        threading.Thread(target=task,daemon=True).start()

    def poll(self):
        try:run,report,error=self.responses.get_nowait()
        except queue.Empty:return
        self.pending=False
        if run!=self.run_id:
            self.status.configure(text="Previous run response ignored",fg=MUTED);return
        if error:
            self.status.configure(text="Offline / retry available",fg=RED);self.show_report(error);return
        self.report=report;self.status.configure(text="Qwen4  •  Experiment proposed",fg=TEAL)
        r=report.recipe
        self.show_report(f"OBSERVATION\n{report.observation}\n\nHYPOTHESIS\n{report.hypothesis}\n\nNEXT EXPERIMENT\nSeed {r.seed} · {r.prey} prey · {r.predators} predators\nFood {r.food_rate}/s · mutation {r.mutation:.2f}\nMetabolism {r.pressure:.2f} · {r.strategy}")
        self.apply_btn.configure(state="normal")

    def export(self):
        from tkinter import filedialog
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")],
                                         initialfile=f"genesis-seed-{self.world.recipe.seed}.json")
        if not path:return
        data=self.world.evidence();data["digest"]=self.world.digest()
        if self.report:data["research"]=asdict(self.report)
        try:Path(path).write_text(json.dumps(data,indent=2),encoding="utf-8")
        except OSError:messagebox.showerror("Export failed","Choose another writable destination.")

    def scale(self):
        w=max(1,self.canvas.winfo_width());h=max(1,self.canvas.winfo_height())
        s=min(w/WIDTH,h/HEIGHT)
        return s,(w-WIDTH*s)/2,(h-HEIGHT*s)/2

    def select(self,event):
        s,ox,oy=self.scale(); x=(event.x-ox)/s;y=(event.y-oy)/s
        cell=min(self.world.cells.values(),key=lambda c:(c.x-x)**2+(c.y-y)**2,default=None)
        self.selected=cell.id if cell and (cell.x-x)**2+(cell.y-y)**2<25**2 else None

    def draw(self):
        canvas=self.canvas;canvas.delete("all");s,ox,oy=self.scale()
        def xy(x,y):return ox+x*s,oy+y*s
        for x in range(0,int(WIDTH)+1,80):
            x1,y1=xy(x,0);x2,y2=xy(x,HEIGHT);canvas.create_line(x1,y1,x2,y2,fill="#132033")
        for y in range(0,int(HEIGHT)+1,80):
            x1,y1=xy(0,y);x2,y2=xy(WIDTH,y);canvas.create_line(x1,y1,x2,y2,fill="#132033")
        for ox,oy,orad in self.world.obstacles:
            x,y=xy(ox,oy);rr=orad*s;canvas.create_oval(x-rr,y-rr,x+rr,y+rr,fill="#1c2a3a",outline="#31465c")
        for x,y in NICHES:
            x,y=xy(x,y);rr=110*s;canvas.create_oval(x-rr,y-rr,x+rr,y+rr,outline="#222e3b",dash=(3,6))
        for f in self.world.food.values():
            x,y=xy(f.x,f.y);r=max(1,(1.2+f.kind*.8)*s);canvas.create_oval(x-r,y-r,x+r,y+r,fill=GOLD,outline="")
        from math import cos,sin
        for c in self.world.cells.values():
            x,y=xy(c.x,c.y);r=max(3,c.genome.size*s);color=RED if c.predator else TEAL
            if c.id==self.selected:
                canvas.create_oval(x-c.genome.sense*s,y-c.genome.sense*s,x+c.genome.sense*s,y+c.genome.sense*s,outline="#294960",dash=(4,5))
                rr=c.genome.sense*s;pts=[x,y]
                for k in range(13):
                    a=c.heading-c.genome.fov+2*c.genome.fov*k/12
                    pts.extend((x+cos(a)*rr,y+sin(a)*rr))
                canvas.create_polygon(*pts,fill="",outline="#294960")
                canvas.create_oval(x-r-5,y-r-5,x+r+5,y+r+5,outline=TEXT,width=1)
            canvas.create_oval(x-r-2,y-r-2,x+r+2,y+r+2,outline="#3b343c" if c.predator else "#173b3b")
            canvas.create_oval(x-r,y-r,x+r,y+r,fill="#813d43" if c.predator else "#226860",outline=color,width=1)
            canvas.create_line(x,y,x+cos(c.heading)*(r+2),y+sin(c.heading)*(r+2),fill=color,width=2)
        self.draw_chart();self.draw_brain()
        m=self.world.metrics()
        for key,label in self.stat.items():label.configure(text=str(m[key]))
        self.time.configure(text=f"SEED {self.world.recipe.seed:05}  /  T+{self.world.seconds:06.1f}s  /  {self.rate}x")

    def draw_chart(self):
        chart=self.chart;chart.delete("all");w=max(1,chart.winfo_width());h=max(1,chart.winfo_height())
        chart.create_text(12,9,text="POPULATION HISTORY   ●  PREY     ●  PREDATORS",fill=MUTED,anchor="nw",font=("Segoe UI",9,"bold"))
        rows=self.world.samples[-120:]
        if len(rows)<2:return
        for key,color in (("prey",TEAL),("predators",RED)):
            points=[]
            for i,r in enumerate(rows):points.extend((12+i*(w-24)/(len(rows)-1),h-10-r[key]*(h-35)/CAP))
            chart.create_line(*points,fill=color,width=2)

    def draw_brain(self):
        self.brain.delete("all");c=self.world.cells.get(self.selected)
        if c is None:
            self.inspector.configure(text="Click a living creature to inspect its brain.");return
        self.inspector.configure(text=f"#{c.id}  {'Predator' if c.predator else 'Prey'}   /   Gen {c.generation}\nEnergy {c.energy:.0f}   ·   Meals {c.meals}   ·   Parent {c.parent or 'founder'}\nGenome {c.genome.fingerprint}   ·   Memory {c.memory:+.2f}")
        gap=min(11,124//max(1,N_INPUT))
        cols=[[(20,10+gap*i) for i in range(N_INPUT)],[(140,14+18*i) for i in range(N_HIDDEN)],[(258,22+36*i) for i in range(N_OUTPUT)]]
        for layer in range(2):
            start=0 if layer==0 else N_HIDDEN*(N_INPUT+1);size=len(cols[layer])+1
            for j,(x2,y2) in enumerate(cols[layer+1]):
                for i,(x1,y1) in enumerate(cols[layer]):
                    v=c.genome.weights[start+j*size+i]
                    if abs(v)>.6:self.brain.create_line(x1,y1,x2,y2,fill="#316e70" if v>0 else "#6c3f52",width=1)
        for layer,nodes in enumerate(cols):
            vals=([0]*N_INPUT,c.hidden or [0]*N_HIDDEN,c.output or [0]*N_OUTPUT)[layer]
            for i,(x,y) in enumerate(nodes):
                self.brain.create_oval(x-4,y-4,x+4,y+4,fill=TEAL if vals[i]>.25 else RED if vals[i]<-.25 else GRID,outline=MUTED)

    def render_loop(self):
        if not self.running:return
        self.poll()
        if not self.paused and self.world.cells:
            for _ in range(self.rate):self.world.step()
        self.draw()
        self.root.after(50,self.render_loop)

def main(argv=None):
    parser=argparse.ArgumentParser(description="GENESIS neural ecosystem")
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--smoke",action="store_true",help="Noninteractive native desktop smoke check")
    args=parser.parse_args(argv)
    root=tk.Tk()
    if args.smoke:root.withdraw()
    lab=Lab(root,Recipe(seed=args.seed),smoke=args.smoke)
    if args.smoke:
        for _ in range(5):lab.world.step()
        root.update_idletasks();lab.draw();root.update()
        print(json.dumps({"ui":"ok","tick":lab.world.tick,"cells":len(lab.world.cells)}))
        lab.close();return
    root.mainloop()

if __name__=="__main__":main()

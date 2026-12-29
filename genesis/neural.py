"""AI-first artificial life. CPU-only, seeded, bounded and headless-testable.

Brains are inherited recurrent neural controllers, not LLM calls. Selection
comes exclusively from survival and energy-funded reproduction.
"""
from dataclasses import dataclass, asdict
from collections import Counter
from math import atan2, cos, sin, tanh, hypot, pi, tau
import random
import hashlib
import json

WIDTH, HEIGHT, DT = 1000, 680, 1 / 20
N_INPUT, N_HIDDEN, N_OUTPUT = 14, 6, 3
WEIGHTS = N_HIDDEN * (N_INPUT + 1) + N_OUTPUT * (N_HIDDEN + 1)
CAP, FOOD_CAP = 220, 420
N_OBSTACLES, OBSTACLE_RANGE = 5, 85.
# Field of view: half-angle of the forward foraging cone. Threats outside the
# cone are faintly detectable (peripheral motion channel) within fov+PERIPH;
# beyond that they are blind. Wider cones cost energy.
PERIPH, PERIPH_SCALE = 1.0, .3
# Sociality: conspecifics within DILUTION_RADIUS feed the "many eyes" effect that
# widens a grouped prey's threat detection; the sa/sp inputs carry the nearest
# conspecific seen inside the foraging cone. DILUTION is the selfish-herd effect:
# a prey inside a dense group is less profitable to catch (confusion), giving
# herding a survival benefit that balances the risk of concentrating prey.
DILUTION_RADIUS, MANY_EYES, DILUTION = 70., .12, .4
# The same five neighbors that improve vigilance also compete for food.
MAX_NEIGHBORS = 5
REARING_ENERGY_PER_NEIGHBOR, RECOVERY_SECONDS_PER_NEIGHBOR = 6, 3
HUNTER_INTERFERENCE = .4
NICHES = ((220,210),(770,250),(530,520))

@dataclass(frozen=True)
class Recipe:
    seed: int = 42
    prey: int = 90
    predators: int = 8
    food_rate: int = 22
    mutation: float = .12
    pressure: float = 1.0
    strategy: str = "balanced"

    def __post_init__(self):
        for name, lo, hi in (("seed",0,2**32-1),("prey",20,160),
                             ("predators",0,24),("food_rate",8,45)):
            v = getattr(self, name)
            if type(v) is not int or not lo <= v <= hi:
                raise ValueError(f"{name} outside {lo}–{hi}")
        for name,lo,hi in (("mutation",.02,.30),("pressure",.6,1.5)):
            v = getattr(self,name)
            if type(v) not in (int,float) or not lo <= v <= hi:
                raise ValueError(f"{name} outside {lo}–{hi}")
        if self.strategy not in ("balanced","cautious","exploratory","efficient"):
            raise ValueError("Unknown founder strategy")

    @classmethod
    def parse(cls, value):
        if not isinstance(value,dict) or set(value) != set(cls.__dataclass_fields__):
            raise ValueError("Recipe has missing or unknown fields")
        return cls(**value)

def clamp(x, a, b): return max(a,min(b,x))

@dataclass(frozen=True)
class Genome:
    weights: tuple[float,...]
    speed: float
    sense: float
    size: float
    fov: float
    # Heritable lifespan multiplier. Selection must balance living longer
    # against the rising senescence cost (see step()); it confers no free
    # survival or escape advantage to either species.
    longevity: float=1.

    @classmethod
    def founder(cls,rng,predator,strategy):
        # Seed useful instincts without hard-coding movement at runtime.
        # H0 food/target direction, H1 opponent, H2 wall+obstacle avoidance,
        # H3 food proximity, H4 energy/speed, H5 memory/exploration.
        # Inputs: fa fp ea ep wa oa op energy speed memory phase flag sa sp.
        # The sa/sp conspecific channel carries zero founder weight: herding must
        # be evolved from the many-eyes benefit, never scripted into the founder.
        # Mutation can change every synapse.
        blocks = [[0.]*(N_INPUT+1) for _ in range(N_HIDDEN)]
        blocks[0][0]=2.3
        blocks[1][2]=2.4 if predator else -2.6
        blocks[2][4]=2.0; blocks[2][5]=-1.2
        blocks[3][1]=1.3; blocks[3][3]=-.5 if not predator else 1.0
        blocks[4][7]=.8; blocks[4][8]=.6
        blocks[5][9]=1.1; blocks[5][10]=.5; blocks[5][11]=.5
        out = [[0.]*(N_HIDDEN+1) for _ in range(N_OUTPUT)]
        out[0][:]=[1.7,2.0,1.6,0,0,.45,0]
        out[1][:]=[0,0,0,-.6,-.25,.15,.55]
        out[2][:]=[0,.3,0,0,0,.7,0]
        if strategy=="cautious": out[0][1]*=1.45
        if strategy=="efficient": out[1][-1]=.15
        if strategy=="exploratory": out[0][5]=1.2
        weights=tuple(v+rng.uniform(-.18,.18) for block in blocks+out for v in block)
        return cls(weights,rng.uniform(42,63) if predator else rng.uniform(30,49),
                   rng.uniform(90,155),rng.uniform(6,8) if predator else rng.uniform(3.5,6.5),
                   rng.uniform(1.6,2.0) if predator else rng.uniform(2.5,2.9),
                   rng.uniform(.8,1.2))

    def child(self,rng,mutation):
        w=tuple(clamp(v+rng.gauss(0,mutation),-4,4) if rng.random()<.22 else v for v in self.weights)
        return Genome(w,clamp(self.speed+rng.gauss(0,mutation*12),20,75),
                      clamp(self.sense+rng.gauss(0,mutation*16),50,170),
                      clamp(self.size+rng.gauss(0,mutation*2),3,9),
                      clamp(self.fov+rng.gauss(0,mutation*1.2),.8,2.9),
                      clamp(self.longevity+rng.gauss(0,mutation*.3),.55,1.6))

    def activate(self,inputs):
        def layer(values,offset,count):
            size=len(values)+1
            return tuple(tanh(sum(self.weights[offset+i*size+j]*v for j,v in enumerate(values))
                              +self.weights[offset+i*size+size-1]) for i in range(count))
        hidden=layer(inputs,0,N_HIDDEN)
        return hidden,layer(hidden,N_HIDDEN*(N_INPUT+1),N_OUTPUT)

    @property
    def fingerprint(self):
        return hashlib.sha256(json.dumps(asdict(self),sort_keys=True).encode()).hexdigest()[:10]

@dataclass
class Cell:
    id: int
    x: float
    y: float
    heading: float
    predator: bool
    genome: Genome
    energy: float=92.
    age: float=0.
    generation: int=0
    parent: int=0
    cooldown: float=0.
    memory: float=0.
    hidden: tuple=()
    output: tuple=()
    previous_speed: float=0.
    meals: int=0

@dataclass
class Food:
    id: int
    x: float
    y: float
    kind: int

class World:
    def __init__(self,recipe=Recipe()):
        self.recipe=recipe; self.rng=random.Random(recipe.seed)
        self.cells={}; self.food={}; self.next_id=0; self.food_id=0
        self.tick=0; self.births=0; self.deaths=Counter(); self.catches=0
        self.credit=0.; self.samples=[]; self.events=[]; self.collisions=0
        for predator,count in ((False,recipe.prey),(True,recipe.predators)):
            for _ in range(count):
                self.add(predator)
        self.obstacles=self._place_obstacles()
        for _ in range(240): self.spawn_food()
        self.sample()

    @property
    def seconds(self): return self.tick*DT

    def add(self,predator,parent=None):
        self.next_id+=1
        g=parent.genome.child(self.rng,self.recipe.mutation) if parent else Genome.founder(self.rng,predator,self.recipe.strategy)
        x=clamp(parent.x+self.rng.uniform(-18,18),10,WIDTH-10) if parent else self.rng.uniform(20,WIDTH-20)
        y=clamp(parent.y+self.rng.uniform(-18,18),10,HEIGHT-10) if parent else self.rng.uniform(20,HEIGHT-20)
        c=Cell(self.next_id,x,y,self.rng.uniform(-pi,pi),predator,g,energy=64. if parent else 92.,
               generation=parent.generation+1 if parent else 0,parent=parent.id if parent else 0,
               cooldown=14. if parent else 0.)
        self.cells[c.id]=c
        return c

    def spawn_food(self):
        self.food_id+=1
        kind=self.food_id%3
        if sum(f.kind==kind for f in self.food.values())>=FOOD_CAP//3: return
        # Three spatial food niches; no artificial species targets.
        cx,cy=NICHES[kind]
        x=clamp(self.rng.gauss(cx,140),8,WIDTH-8); y=clamp(self.rng.gauss(cy,140),8,HEIGHT-8)
        self.food[self.food_id]=Food(self.food_id,x,y,kind)

    def _place_obstacles(self):
        # Seeded static rock fields: navigation challenges and physical refuges.
        obstacles=[]
        for _ in range(N_OBSTACLES):
            for _ in range(300):
                radius=self.rng.uniform(14,30)
                x=self.rng.uniform(radius+50,WIDTH-radius-50)
                y=self.rng.uniform(radius+50,HEIGHT-radius-50)
                if any(hypot(x-cx,y-cy)<radius+70 for cx,cy in NICHES):continue
                if any(hypot(x-ox,y-oy)<radius+orad+34 for ox,oy,orad in obstacles):continue
                obstacles.append((x,y,radius));break
        return obstacles

    @staticmethod
    def grid(items):
        result={}
        for v in items: result.setdefault((int(v.x//80),int(v.y//80)),[]).append(v)
        return result

    @staticmethod
    def nearby(grid,c,radius=None):
        radius=c.genome.sense if radius is None else radius
        for ix in range(int((c.x-radius)//80),int((c.x+radius)//80)+1):
            for iy in range(int((c.y-radius)//80),int((c.y+radius)//80)+1):
                yield from grid.get((ix,iy),())

    def peer_count(self,grid,c):
        """Count live conspecifics within the radius, excluding the focal cell."""
        radius2=DILUTION_RADIUS**2
        return sum(1 for o in self.nearby(grid,c,DILUTION_RADIUS)
                   if o is not c and o.predator==c.predator and o.id in self.cells
                   and (o.x-c.x)**2+(o.y-c.y)**2<=radius2)

    def closest(self,grid,c,valid,radius=None):
        best=None; dist=(c.genome.sense if radius is None else radius)**2
        for obj in self.nearby(grid,c,radius):
            if not valid(obj): continue
            d=(c.x-obj.x)**2+(c.y-obj.y)**2
            if d<dist or (best is not None and d==dist and obj.id<best.id): best=obj;dist=d
        return best

    def occluded(self,c,target):
        # Line of sight: a target hidden behind a rock is not sensed.
        ax,ay=c.x,c.y;dx,dy=target.x-ax,target.y-ay
        ll=dx*dx+dy*dy
        if ll<1e-12:return False
        for ox,oy,orad in self.obstacles:
            t=((ox-ax)*dx+(oy-ay)*dy)/ll
            if t<=0. or t>=1.:continue
            px,py=ax+t*dx-ox,ay+t*dy-oy
            if px*px+py*py<orad*orad:return True
        return False

    @staticmethod
    def sense(c,target):
        if target is None: return 0.,0.
        d=hypot(target.x-c.x,target.y-c.y)
        return sin(atan2(target.y-c.y,target.x-c.x)-c.heading),max(0.,1-d/c.genome.sense)

    def sees(self,c,target,periph=False):
        """Directional vision: 1.0 inside the foraging cone, a faint peripheral
        channel (threats only) behind the cone, 0.0 beyond both."""
        rel=(atan2(target.y-c.y,target.x-c.x)-c.heading+pi)%tau-pi
        if abs(rel)<=c.genome.fov:return 1.
        if periph and abs(rel)<=c.genome.fov+PERIPH:return PERIPH_SCALE
        return 0.

    @staticmethod
    def efficiency(c,f):
        return .3+.7/(1+((c.genome.size-(3.7+2.2*f.kind))/1.6)**4)

    def step(self):
        order=list(self.cells); self.rng.shuffle(order)
        animal_grid=self.grid(self.cells.values()); food_grid=self.grid(self.food.values())
        for oid in order:
            c=self.cells.get(oid)
            if c is None: continue
            c.age+=DT;c.cooldown=max(0,c.cooldown-DT)
            # Sociality: conspecifics within DILUTION_RADIUS count as extra eyes;
            # grouped prey detect threats over a wider radius. The nearest
            # conspecific inside the foraging cone feeds the sa/sp inputs.
            neighbors=0 if c.predator else min(self.peer_count(animal_grid,c),MAX_NEIGHBORS)
            eyes=1.+MANY_EYES*neighbors
            food=None if c.predator else self.closest(food_grid,c,lambda f:f.id in self.food and self.efficiency(c,f)>.46 and self.sees(c,f)>0)
            enemy=self.closest(animal_grid,c,lambda o:o.id in self.cells and o.predator!=c.predator and (not c.predator or c.genome.size>=.82*o.genome.size) and self.sees(c,o,True)>0,radius=c.genome.sense*eyes)
            buddy=self.closest(animal_grid,c,lambda o:o.id in self.cells and o.predator==c.predator and o is not c and self.sees(c,o)>0)
            if food is not None and self.occluded(c,food): food=None
            if enemy is not None and self.occluded(c,enemy): enemy=None
            fa,fp=self.sense(c,food); ea,ep=self.sense(c,enemy); sa,sp=self.sense(c,buddy)
            if enemy is not None: ep*=self.sees(c,enemy,True)
            wall=min(c.x,WIDTH-c.x,c.y,HEIGHT-c.y)
            wa=sin(atan2(HEIGHT/2-c.y,WIDTH/2-c.x)-c.heading)*max(0,1-wall/75)
            nearest=None;nd=OBSTACLE_RANGE
            for ox,oy,orad in self.obstacles:
                edge=hypot(c.x-ox,c.y-oy)-orad
                if edge<nd:nd=edge;nearest=(ox,oy)
            if nearest is None:oa=op=0.
            else:
                oa=sin(atan2(nearest[1]-c.y,nearest[0]-c.x)-c.heading)
                op=1.-nd/OBSTACLE_RANGE
            inputs=(fa,fp,ea,ep,wa,oa,op,c.energy/170,c.previous_speed/75,c.memory,
                    sin(c.age*.8+c.id),1. if c.predator else -1.,sa,sp)
            c.hidden,c.output=c.genome.activate(inputs)
            turn,effort,memory=c.output
            c.memory=memory
            c.heading=(c.heading+turn*4.2*DT+pi)%tau-pi
            speed=c.genome.speed*(.20+.80*(effort+1)/2)
            c.previous_speed=speed
            r=c.genome.size
            c.x=clamp(c.x+cos(c.heading)*speed*DT,r,WIDTH-r)
            c.y=clamp(c.y+sin(c.heading)*speed*DT,r,HEIGHT-r)
            for ox,oy,orad in self.obstacles:
                dx,dy=c.x-ox,c.y-oy;dd=hypot(dx,dy);lim=orad+r
                if dd<lim:
                    if dd<1e-9:dx,dy,dd=1.,0.,1e-9
                    nx,ny=dx/dd,dy/dd
                    c.x,c.y=ox+nx*lim,oy+ny*lim
                    vx,vy=cos(c.heading),sin(c.heading);dot=vx*nx+vy*ny
                    if dot<0:
                        self.collisions+=1
                        c.heading=atan2(vy-2*dot*ny,vx-2*dot*nx)
            lifespan=(165. if c.predator else 115.)*c.genome.longevity
            # Senescence: past mid-life, upkeep climbs linearly toward 1.4x.
            # Longevity genes buy time only by paying rising late-life costs,
            # so selection must trade lifespan against early reproduction.
            sen=1.+0.4*max(0.,(c.age/lifespan-.55)/.45)
            cost=(.46+.20*(r/5)**2+.22*(c.genome.sense/100)**2+.85*(speed/45)**2+.08*(c.genome.fov/2.)**2)*sen
            c.energy-=cost*(1.55 if c.predator else 1)*self.recipe.pressure*DT
            if c.energy<=0 or c.age>lifespan:
                self.kill(c,"starved" if c.energy<=0 else "age");continue
            if food is not None and food.id in self.food and hypot(c.x-food.x,c.y-food.y)<=r+4:
                c.energy=min(170,c.energy+(22+8*food.kind)*self.efficiency(c,food))
                del self.food[food.id];c.meals+=1
            if c.predator and enemy is not None and enemy.id in self.cells and c.cooldown<=0 and c.energy<145 and hypot(c.x-enemy.x,c.y-enemy.y)<=r+enemy.genome.size:
                # Selfish-herd dilution: a prey surrounded by conspecifics is less
                # profitable to catch, so dense herds support fewer predators.
                herd=self.peer_count(animal_grid,enemy)
                # Interference from competing hunters reduces the usable meal.
                rivals=self.peer_count(animal_grid,c)
                gain=(1.-DILUTION*min(herd,4)/4)/(1.+HUNTER_INTERFERENCE*rivals)
                c.energy=min(170,c.energy+(max(0,enemy.energy)*.5+5)*gain)
                c.cooldown=5.
                c.meals+=1;self.catches+=1;self.kill(enemy,"caught")
            # Keep 68 energy after funding the child (64) and overhead (6).
            # Local competition adds rearing costs and recovery time for prey.
            birth_cost=70+REARING_ENERGY_PER_NEIGHBOR*neighbors
            if c.energy>=68+birth_cost and c.cooldown<=0 and c.age>=9 and len(self.cells)<CAP:
                c.energy-=birth_cost
                c.cooldown=30. if c.predator else 14.+RECOVERY_SECONDS_PER_NEIGHBOR*neighbors
                self.add(c.predator,c);self.births+=1
        self.credit+=self.recipe.food_rate*DT
        while self.credit>=1:
            self.spawn_food(); self.credit-=1
        self.tick+=1
        if self.tick%20==0:self.sample()

    def kill(self,c,cause):
        self.deaths[cause]+=1
        self.cells.pop(c.id,None)
        self.events.append((self.tick,c.id,cause))
        self.events=self.events[-200:]

    def sample(self):
        result=self.metrics()
        self.samples.append(result)
        self.samples=self.samples[-3600:]

    def metrics(self):
        cells=list(self.cells.values()); n=len(cells); p=sum(c.predator for c in cells)
        return {"tick":self.tick,"seconds":round(self.seconds,2),"prey":n-p,"predators":p,"food":len(self.food),
                "births":self.births,"deaths":sum(self.deaths.values()),"catches":self.catches,
                "collisions":self.collisions,
                "generation":max((c.generation for c in cells),default=0),
                "mean_energy":round(sum(c.energy for c in cells)/n,2) if n else 0,
                "mean_speed":round(sum(c.genome.speed for c in cells)/n,2) if n else 0,
                "mean_sense":round(sum(c.genome.sense for c in cells)/n,2) if n else 0,
                "mean_size":round(sum(c.genome.size for c in cells)/n,2) if n else 0,
                "mean_fov":round(sum(c.genome.fov for c in cells)/n,2) if n else 0,
                "mean_longevity":round(sum(c.genome.longevity for c in cells)/n,3) if n else 0,
                "mean_grouping":self._grouping(cells),
                "distinct_brains":len({c.genome.weights for c in cells}),
                "death_causes":dict(self.deaths)}

    def _grouping(self,cells):
        # Mean nearest-prey distance (any direction), censored at 150px; lower
        # values mean prey are more tightly herded. Read-only observer metric.
        preys=[c for c in cells if not c.predator]
        if not preys: return 0.
        pg=self.grid(preys)
        total=0.
        for c in preys:
            best=150.**2
            for o in self.nearby(pg,c,150.):
                if o is not c:
                    d=(o.x-c.x)**2+(o.y-c.y)**2
                    if d<best:best=d
            total+=best**.5
        return round(total/len(preys),2)

    def evidence(self):
        # Bounded observations only, no local paths, keys or private data.
        return {"recipe":asdict(self.recipe),"current":self.metrics(),
                "history":self.samples[-60::5],
                "brain_samples":[{"id":c.id,"generation":c.generation,"species":"predator" if c.predator else "prey",
                                  "genome":c.genome.fingerprint,"meals":c.meals} for c in list(self.cells.values())[:8]]}

    def digest(self):
        state={"recipe":asdict(self.recipe),"metrics":self.metrics(),"cells":[asdict(c) for c in self.cells.values()],
               "food":[asdict(f) for f in self.food.values()],"rng":self.rng.getstate(),"credit":self.credit,
               "obstacles":self.obstacles,"collisions":self.collisions}
        return hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()

import unittest
import random
import json
from dataclasses import asdict
from genesis.neural import (
    Genome, World, Recipe, WEIGHTS, CAP, FOOD_CAP, WIDTH, HEIGHT, N_INPUT,
    N_OBSTACLES, PERIPH_SCALE, DILUTION_RADIUS,
)
from genesis.research_ai import Client,parse_reply

class NeuralTests(unittest.TestCase):
    def test_real_inheritance_and_activation(self):
        rng=random.Random(8)
        parent=Genome.founder(rng,False,"balanced")
        child=parent.child(rng,.12)
        self.assertEqual(len(parent.weights),WEIGHTS)
        self.assertNotEqual(parent.weights,child.weights)
        self.assertTrue(any(a==b for a,b in zip(parent.weights,child.weights)))
        hidden,action=parent.activate((0,)*N_INPUT)
        self.assertEqual((len(hidden),len(action)),(6,3))
        self.assertNotEqual(action,parent.activate((1,)*N_INPUT)[1])

    def test_seed_exact_replay(self):
        a,b=World(),World()
        for _ in range(200):a.step();b.step()
        self.assertEqual(a.digest(),b.digest())
        c=World(Recipe(seed=43))
        for _ in range(200):c.step()
        self.assertNotEqual(a.digest(),c.digest())

    def test_population_energy_and_resource_invariants(self):
        w=World()
        for _ in range(1200):w.step()
        m=w.metrics()
        self.assertEqual(len(w.cells),w.recipe.prey+w.recipe.predators+w.births-sum(w.deaths.values()))
        self.assertLessEqual(len(w.cells),CAP)
        self.assertLessEqual(len(w.food),FOOD_CAP)
        self.assertGreater(w.births,0)
        self.assertGreater(m["generation"],0)
        self.assertTrue(all(0<c.energy<=170 and 0<=c.x<=WIDTH and 0<=c.y<=HEIGHT for c in w.cells.values()))
        self.assertTrue(any(c.parent>0 for c in w.cells.values()))
        self.assertEqual(m["distinct_brains"],len({c.genome.weights for c in w.cells.values()}))

    def test_no_observer_mutation_or_cloud(self):
        w=World();before=w.digest()
        json.dumps(w.evidence())
        self.assertEqual(before,w.digest())
        with self.assertRaises(ValueError):Client(url="https://example.com/v1",key="test")

    def test_recipe_validation(self):
        data=asdict(Recipe())
        for key,value in (("seed",-1),("prey",999),("pressure",float("nan")),("mutation",.7),("strategy","script")):
            with self.assertRaises(ValueError):Recipe.parse(dict(data,**{key:value}))
        with self.assertRaises(ValueError):Recipe.parse(dict(data,unapproved=True))

    def test_response_schema(self):
        data={"observation":"Births rose.","hypothesis":"Vary food rate.","recipe":asdict(Recipe())}
        strict=parse_reply(json.dumps(data))
        self.assertEqual(strict.recipe,Recipe())
        with self.assertRaises(ValueError):parse_reply(json.dumps(dict(data,command="shell")))
        data["recipe"]["prey"]=999
        with self.assertRaises(ValueError):parse_reply(json.dumps(data))

    def test_obstacle_field_and_line_of_sight(self):
        w=World(Recipe(seed=7))
        self.assertEqual(len(w.obstacles),N_OBSTACLES)
        ox,oy,orad=w.obstacles[0]
        c=next(iter(w.cells.values()))
        c.x,c.y=ox-orad-40.,oy
        class Target:pass
        t=Target();t.x,t.y=ox+orad+40.,oy
        self.assertTrue(w.occluded(c,t))
        t.x,t.y=ox,oy-orad-40.
        self.assertFalse(w.occluded(c,t))

    def test_obstacle_collision_rate_bounded(self):
        w=World(Recipe(seed=7))
        for _ in range(1200):w.step()
        rate=w.collisions/max(1,len(w.cells))/60.
        self.assertLess(rate,1.0)

    def test_fov_cone_and_inheritance(self):
        rng=random.Random(9)
        prey=Genome.founder(rng,False,"balanced")
        predator=Genome.founder(rng,True,"balanced")
        self.assertTrue(2.5<=prey.fov<=2.9 and 1.6<=predator.fov<=2.0)
        g=prey
        for _ in range(60):g=g.child(rng,.30)
        self.assertTrue(.8<=g.fov<=2.9)
        w=World(Recipe(seed=7))
        c=next(iter(w.cells.values()))
        c.x,c.y,c.heading=500.,340.,0.
        class T:pass
        front=T();front.x,front.y=560.,340.
        behind=T();behind.x,behind.y=440.,340.
        self.assertEqual(w.sees(c,front),1.)
        self.assertEqual(w.sees(c,behind),0.)
        self.assertEqual(w.sees(c,behind,True),PERIPH_SCALE)
        p=next(o for o in w.cells.values() if o.predator)
        p.x,p.y,p.heading=500.,340.,0.
        self.assertEqual(w.sees(p,behind,True),0.)

    def test_closest_radius_parameter(self):
        # closest()/nearby() honour an explicit search radius (many-eyes support).
        w=World(Recipe(seed=7))
        c=next(iter(w.cells.values()))
        class T:pass
        t=T();t.id=10**9;t.x,t.y=c.x+100.,c.y
        g=w.grid([t])
        self.assertIsNone(w.closest(g,c,lambda o:True,radius=50.))
        self.assertIsNotNone(w.closest(g,c,lambda o:True,radius=150.))

    def test_local_herd_excludes_distant_and_removed_prey(self):
        w=World()
        focal,near,far,gone=list(w.cells.values())[:4]
        predator=next(c for c in w.cells.values() if c.predator)
        for c in (focal,near,far,gone,predator):
            c.x,c.y=400.,320.
        near.x+=DILUTION_RADIUS
        far.x+=DILUTION_RADIUS+1  # Still in the same grid bucket as near.
        grid=w.grid([focal,near,far,gone,predator])
        w.kill(gone,"caught")
        self.assertEqual(w.peer_count(grid,focal),1)

    def test_crowding_delays_prey_birth_without_charging_for_a_blocked_birth(self):
        w=World(Recipe(prey=20,predators=0))
        w.obstacles=[]
        w.food.clear()
        parent,*others=w.cells.values()
        parent.x,parent.y,parent.age,parent.energy=400.,320.,10.,145.
        for other in others:
            other.x,other.y=410.,320.
        w.step()
        self.assertEqual(w.births,0)
        self.assertGreater(parent.energy,144.)
        self.assertEqual(parent.cooldown,0.)
        for other in others:
            other.x=700.
        w.step()
        self.assertEqual(w.births,1)
        self.assertTrue(74.<parent.energy<75.)
        self.assertEqual(parent.cooldown,14.)

    def test_crowding_cost_and_recovery_are_bounded_and_parent_funded(self):
        for count,cost,recovery in ((1,76,17),(5,100,29),(19,100,29)):
            with self.subTest(neighbors=count):
                w=World(Recipe(prey=20,predators=0))
                w.obstacles=[]
                w.food.clear()
                parent,*others=w.cells.values()
                parent.x,parent.y,parent.age,parent.energy=400.,320.,10.,170.
                for i,other in enumerate(others):
                    other.x,other.y=(410. if i<count else 700.),320.
                w.step()
                self.assertEqual(w.births,1)
                child=w.cells[w.next_id]
                self.assertEqual((child.parent,child.energy),(parent.id,64.))
                # Normal movement and upkeep are also paid on this tick.
                self.assertTrue(169.-cost<parent.energy<170.-cost)
                self.assertEqual(parent.cooldown,recovery)

    def test_nearby_rival_reduces_yield_of_a_single_catch(self):
        def meal(distance):
            w=World(Recipe(prey=20,predators=2))
            w.food.clear()
            w.obstacles=[]
            prey,*others,hunter,rival=w.cells.values()
            for c in others:
                c.x,c.y=800.,550.
            hunter.x,hunter.y,hunter.heading=400.,320.,0.
            prey.x,prey.y,prey.heading=405.,320.,0.
            rival.x,rival.y=400.,320.+distance
            w.step()
            self.assertEqual((w.catches,hunter.meals,rival.meals),(1,1,0))
            self.assertNotIn(prey.id,w.cells)
            self.assertEqual(hunter.cooldown,5.)
            return hunter.energy

        self.assertGreater(meal(DILUTION_RADIUS+10)-meal(DILUTION_RADIUS-10),10.)

    def test_social_channel_and_grouping_metric(self):
        # The conspecific channel keeps activation valid at N_INPUT=14, and the
        # read-only grouping metric is computed without perturbing the world.
        w=World(Recipe(seed=7))
        for _ in range(400):w.step()
        before=w.digest()
        m=w.metrics()
        self.assertIn("mean_grouping",m)
        self.assertGreaterEqual(m["mean_grouping"],0.)
        self.assertEqual(w.digest(),before)  # observer metric does not mutate state
        c=next(iter(w.cells.values()))
        hidden,action=c.genome.activate(tuple([0.]*N_INPUT))
        self.assertEqual((len(hidden),len(action)),(6,3))

    def test_heritable_lifespan(self):
        # Longevity is a heritable genome trait bounded like the others, and
        # surfaces as a read-only population metric.
        rng=random.Random(3)
        g=Genome.founder(rng,False,"balanced")
        self.assertGreaterEqual(g.longevity,.8); self.assertLessEqual(g.longevity,1.2)
        for _ in range(50):
            k=g.child(rng,.12)
            self.assertGreaterEqual(k.longevity,.55); self.assertLessEqual(k.longevity,1.6)
        w=World(Recipe(seed=7))
        for _ in range(200):w.step()
        m=w.metrics()
        self.assertIn("mean_longevity",m)
        self.assertGreaterEqual(m["mean_longevity"],.55)
        self.assertLessEqual(m["mean_longevity"],1.6)

if __name__=="__main__":unittest.main()

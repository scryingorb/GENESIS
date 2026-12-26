import unittest
import random
import json
from dataclasses import asdict
from genesis.neural import Genome,World,Recipe,WEIGHTS,CAP,FOOD_CAP,WIDTH,HEIGHT
from genesis.research_ai import Client,parse_reply

class NeuralTests(unittest.TestCase):
    def test_real_inheritance_and_activation(self):
        rng=random.Random(8)
        parent=Genome.founder(rng,False,"balanced")
        child=parent.child(rng,.12)
        self.assertEqual(len(parent.weights),WEIGHTS)
        self.assertNotEqual(parent.weights,child.weights)
        self.assertTrue(any(a==b for a,b in zip(parent.weights,child.weights)))
        hidden,action=parent.activate((0,)*10)
        self.assertEqual((len(hidden),len(action)),(6,3))
        self.assertNotEqual(action,parent.activate((1,)*10)[1])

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

if __name__=="__main__":unittest.main()

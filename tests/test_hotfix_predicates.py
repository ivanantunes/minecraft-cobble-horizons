import unittest
from scripts.validate_pack import dependency_gate

PARENT="cobblehorizons:questz/evolve_first"
PRED={"type_specific":{"type":"minecraft:player","advancements":{PARENT:True}}}

class HotfixPredicates(unittest.TestCase):
    def quest(self,player,trigger="cobblemon:pokemon_evolved"):
        return {"criteria":{"complete":{"trigger":trigger,"conditions":{"player":player,"count":5}}},"requirements":[["complete"]]}
    def test_strict_cobblemon_object_rejected(self):
        self.assertFalse(dependency_gate(self.quest(PRED),PARENT))
    def test_loot_array_preserves_gate(self):
        self.assertTrue(dependency_gate(self.quest([{"condition":"minecraft:entity_properties","entity":"this","predicate":PRED}]),PARENT))
    def test_other_entity_not_player(self):
        self.assertFalse(dependency_gate(self.quest([{"condition":"minecraft:entity_properties","entity":"killer","predicate":PRED}]),PARENT))
    def test_vanilla_legacy_predicate(self):
        self.assertTrue(dependency_gate(self.quest(PRED,"minecraft:tick"),PARENT))

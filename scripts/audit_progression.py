#!/usr/bin/env python3
"""Audit the actual packed campaign; structural checks, not Minecraft simulation."""
import argparse
import collections
import json
import re
import zipfile
from pathlib import Path

TRIGGERS = {
    "minecraft:tick": set(), "minecraft:impossible": set(), "minecraft:location": set(),
    "minecraft:inventory_changed": {"items", "slots"},
    "cobblemon:pick_starter": {"species", "properties"},
    "cobblemon:catch_pokemon": {"count", "type"},
    "cobblemon:party": {"party"},
    "cobblemon:catch_shiny_pokemon": {"count"},
    "cobblemon:catch_alpha_pokemon": {"count"},
    "cobblemon:battles_won": {"count", "battle_types"},
    "cobblemon:pokemon_defeated": {"count"},
    "cobblemon:pokemon_evolved": {"count", "species", "evolution"},
    "cobblemon:level_up": {"level", "has_evolved"},
    "cobblemon:reel_in_pokemon": {"species", "baitId"},
    "rctmod:defeat_count": {"count", "trainer_ids", "trainer_id", "trainer_type"},
}
Q = "overrides/datapacks/CobbleHorizons-QuestZ/data/cobblehorizons/"

def items_for(criterion):
    for item in criterion.get("conditions", {}).get("items", []):
        values = item.get("items", [])
        if isinstance(values, str):
            values = [values]
        for value in values:
            yield value

def audit(file):
    errors, notes = [], []
    with zipfile.ZipFile(file) as z:
        quests = {n[len(Q+"advancement/"): -5]: json.loads(z.read(n))
                  for n in z.namelist() if n.startswith(Q+"advancement/questz/") and n.endswith(".json")}
        triggers = collections.Counter()
        for name, doc in quests.items():
            for key, c in doc["criteria"].items():
                trigger = c["trigger"]
                triggers[trigger] += 1
                cond = c.get("conditions", {})
                if trigger not in TRIGGERS:
                    errors.append(f"{name}/{key}: unknown trigger {trigger}")
                elif set(cond) - TRIGGERS[trigger] - {"player"}:
                    errors.append(f"{name}/{key}: unknown condition keys {set(cond) - TRIGGERS[trigger] - {'player'}}")
                if trigger in {"cobblemon:battles_won", "cobblemon:pokemon_evolved"}:
                    player = cond.get("player")
                    if not isinstance(player, list) or not any(
                        isinstance(x, dict) and x.get("condition") == "minecraft:entity_properties"
                        and x.get("entity") == "this"
                        and x.get("predicate", {}).get("type_specific", {}).get("advancements", {}).get(doc.get("parent")) is True
                        for x in player):
                        errors.append(f"{name}/{key}: strict Cobblemon player predicate must be a loot-condition array with parent gate")
                if name.startswith("questz/species_"):
                    expected = "cobblemon:" + name.split("species_", 1)[1]
                    if trigger != "cobblemon:party" or cond.get("party") != [expected]:
                        errors.append(f"{name}: species record must match exact active-party species {expected}")
                if trigger == "rctmod:defeat_count":
                    # Defeats are cumulative historical milestones. Require
                    # separate mandatory defeat and parent criteria, never OR.
                    groups = doc["requirements"]
                    if [key] not in groups or ["prerequisite"] not in groups:
                        errors.append(f"{name}: RCT defeat and prerequisite must both be mandatory")
                    ids = cond.get("trainer_ids", [])
                    for tid in ids:
                        matches = [n for n in z.namelist() if n.startswith("overrides/datapacks/CobbleHorizons-Progression/") and n.endswith("/"+tid+".json")]
                        if not matches:
                            errors.append(f"{name}: trainer override missing {tid}")
            reward = doc.get("rewards", {}).get("function")
            if not reward:
                continue
            path = Q+"function/"+reward.split(":",1)[1]+".mcfunction"
            if path not in z.namelist():
                errors.append(f"{name}: reward missing {path}")
                continue
            grants = collections.Counter()
            for item, quantity in re.findall(r"(?m)^give @s ([a-z0-9_.:/-]+)(?: (\d+))?$", z.read(path).decode()):
                grants[item] += int(quantity or 1)
            for child, target in quests.items():
                if child == name:
                    continue
                direct = target.get("parent") == "cobblehorizons:"+name
                for c in target["criteria"].values():
                    if c["trigger"] != "minecraft:inventory_changed":
                        continue
                    for predicate in c.get("conditions", {}).get("items", []):
                        values = predicate.get("items", [])
                        if isinstance(values, str):
                            values = [values]
                        count = predicate.get("count", 1)
                        minimum = count.get("min", 1) if isinstance(count, dict) else count
                        for item in values:
                            quantity = grants[item]
                            if quantity and (direct or quantity >= minimum):
                                errors.append(f"{name} -> {child}: direct or full-threshold reward overlap {item} ({quantity}/{minimum})")
        if len(quests) != 151:
            errors.append(f"Expected current campaign of 151 definitions, got {len(quests)}")
        manifest = json.loads(z.read("modrinth.index.json"))
        if manifest["dependencies"] != {"minecraft":"1.21.1","fabric-loader":"0.20.1"}:
            errors.append("Unexpected base dependencies")
        paths = [f["path"] for f in manifest["files"]]
        if "mods/questz-1.0.1.jar" not in paths or any("nestsdens" in p.lower() for p in paths):
            errors.append("QuestZ or Nests & Dens compatibility regression")
        if "overrides/config/questz.json" not in z.namelist():
            errors.append("Missing legacy QuestZ config")
        for f in manifest["files"]:
            if not re.fullmatch(r"[0-9a-f]{128}", f.get("hashes", {}).get("sha512", "")) or not re.fullmatch(r"[0-9a-f]{40}", f.get("hashes", {}).get("sha1", "")):
                errors.append(f"Invalid manifest hashes: {f['path']}")
            if not isinstance(f.get("fileSize"), int) or f["fileSize"] <= 0:
                errors.append(f"Invalid file size: {f['path']}")
        notes.extend(["RCT defeat milestones are cumulative; existing saved criteria are not reset.",
                      "Inventory audit rejects direct-child overlaps and full-threshold cross-tree grants from literal give commands. Smaller cross-tree contributions are intentional acquisition; cumulative combinations and existing inventory are not simulated.",
                      "Trigger keys checked against documentation; exact registry, reward execution and event timing require Minecraft tests."])
    return {"quests":len(quests),"triggers":dict(triggers),"errors":errors,"notes":notes}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("pack",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    result=audit(a.pack)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    raise SystemExit(bool(result["errors"]))
